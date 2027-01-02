"""Five-fold, folio-blocked evaluation of contextual glyph-onset models.

Hyperparameters are selected on an inner, folio-blocked validation split.
Uncertainty is estimated by paired cluster bootstrap over held-out folios.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import math
import random
from typing import Sequence

from voynich.ivtff import Locus, glyphs_of, words_of

EXCLUDED_FOLIOS = frozenset({"f83v", "f84v"})
DEFAULT_ALPHAS = (0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0)


@dataclass(frozen=True)
class Event:
    page: str
    line: str
    index: int
    target: str
    previous_word_final: str
    previous_line_final: str
    illustration: str = "?"
    currier: str = "?"


def extract_events(loci: Sequence[Locus]) -> list[Event]:
    """Extract first-glyph events in source order; reset both contexts per folio."""
    pages: dict[str, list[Locus]] = defaultdict(list)
    for locus in loci:
        if locus.page not in EXCLUDED_FOLIOS:
            pages[locus.page].append(locus)

    events: list[Event] = []
    bos = "<BOS>"
    for page, page_loci in pages.items():
        lines: dict[str, list[Locus]] = {}
        for locus in page_loci:
            lines.setdefault(locus.line or locus.locus, []).append(locus)

        previous_word_final = bos
        previous_line_final = bos
        for line_key, line_loci in lines.items():
            line_events: list[tuple[str, str]] = []
            for locus in line_loci:
                for word in words_of(locus.text, "split"):
                    glyphs = glyphs_of(word)
                    if glyphs:
                        line_events.append((glyphs[0], glyphs[-1]))

            illustration = next((x.illustration for x in line_loci if x.illustration), "?")
            currier = next((x.currier for x in line_loci if x.currier), "?")
            for index, (first_glyph, final_glyph) in enumerate(line_events):
                events.append(Event(
                    page=page,
                    line=line_key,
                    index=index,
                    target=first_glyph,
                    previous_word_final=previous_word_final,
                    previous_line_final=previous_line_final,
                    illustration=illustration or "?",
                    currier=currier or "?",
                ))
                previous_word_final = final_glyph

            if line_events:
                previous_line_final = line_events[-1][1]
    return events


def _page_strata(loci: Sequence[Locus]) -> dict[str, tuple[str, str]]:
    result: dict[str, tuple[str, str]] = {}
    for locus in loci:
        if locus.page and locus.page not in EXCLUDED_FOLIOS:
            result.setdefault(locus.page, (locus.illustration or "?", locus.currier or "?"))
    return result


def _five_fold_assignment(loci: Sequence[Locus], n_folds: int, salt: str) -> dict[str, int]:
    if n_folds < 2:
        raise ValueError("n_folds must be at least 2")
    strata: dict[tuple[str, str], list[str]] = defaultdict(list)
    for page, stratum in _page_strata(loci).items():
        strata[stratum].append(page)

    assignment: dict[str, int] = {}
    for stratum, pages in sorted(strata.items()):
        ordered = sorted(pages, key=lambda page: sha256(
            f"{salt}|{stratum[0]}|{stratum[1]}|{page}".encode()
        ).hexdigest())
        # Rotate fold starts across strata so small strata do not all land in fold 0.
        offset = int(sha256(f"{salt}|{stratum}".encode()).hexdigest()[:8], 16) % n_folds
        for index, page in enumerate(ordered):
            assignment[page] = (index + offset) % n_folds
    return assignment


def _inner_validation_pages(train_events: Sequence[Event], share: float, salt: str) -> tuple[set[str], set[str]]:
    by_stratum: dict[tuple[str, str], set[str]] = defaultdict(set)
    for event in train_events:
        by_stratum[(event.illustration, event.currier)].add(event.page)

    fit_pages: set[str] = set()
    val_pages: set[str] = set()
    for stratum, pages_set in sorted(by_stratum.items()):
        pages = sorted(pages_set, key=lambda page: sha256(
            f"{salt}|{stratum[0]}|{stratum[1]}|{page}".encode()
        ).hexdigest())
        n_val = min(len(pages) - 1, max(1, int(round(len(pages) * share)))) if len(pages) > 1 else 0
        val_pages.update(pages[:n_val])
        fit_pages.update(pages[n_val:])
    if not val_pages:
        # Very small training corpora: deterministic page-level fallback.
        pages = sorted({e.page for e in train_events})
        if len(pages) > 1:
            val_pages.add(pages[0])
            fit_pages = set(pages[1:])
        else:
            fit_pages = set(pages)
    return fit_pages, val_pages


def _shuffle_line_context(events: Sequence[Event]) -> list[Event]:
    """Rotate previous-line contexts between lines within each folio.

    All words on a line receive the same reassigned context. Per-folio context
    frequencies are preserved; the true line-to-context alignment is broken.
    """
    by_page: dict[str, list[str]] = defaultdict(list)
    contexts: dict[tuple[str, str], str] = {}
    for event in events:
        key = (event.page, event.line)
        if key not in contexts:
            contexts[key] = event.previous_line_final
            by_page[event.page].append(event.line)

    replacement = dict(contexts)
    for page, lines in by_page.items():
        if len(lines) < 2:
            continue
        values = [contexts[(page, line)] for line in lines]
        rotated = values[1:] + values[:1]
        for line, value in zip(lines, rotated):
            replacement[(page, line)] = value

    return [Event(e.page, e.line, e.index, e.target, e.previous_word_final,
                  replacement[(e.page, e.line)], e.illustration, e.currier)
            for e in events]


class OnsetModel:
    def __init__(self, alpha: float):
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        self.alpha = alpha
        self.vocab: set[str] = set()
        self.uni: Counter[str] = Counter()
        self.markov: Counter[tuple[str, str]] = Counter()
        self.markov_totals: Counter[str] = Counter()
        self.joint: Counter[tuple[str, str, str]] = Counter()
        self.joint_totals: Counter[tuple[str, str]] = Counter()

    def fit(self, events: Sequence[Event]) -> "OnsetModel":
        self.vocab = {e.target for e in events}
        self.vocab.add("<UNK>")
        for event in events:
            y = event.target if event.target in self.vocab else "<UNK>"
            self.uni[y] += 1
            self.markov[(event.previous_word_final, y)] += 1
            self.markov_totals[event.previous_word_final] += 1
            key = (event.previous_word_final, event.previous_line_final)
            self.joint[(key[0], key[1], y)] += 1
            self.joint_totals[key] += 1
        return self

    def _y(self, target: str) -> str:
        return target if target in self.vocab else "<UNK>"

    def p_uni(self, target: str) -> float:
        y = self._y(target)
        return (self.uni[y] + self.alpha) / (sum(self.uni.values()) + self.alpha * len(self.vocab))

    def p_markov(self, prev_word: str, target: str) -> float:
        y = self._y(target)
        total = self.markov_totals[prev_word]
        return (self.markov[(prev_word, y)] + self.alpha * self.p_uni(y)) / (total + self.alpha)

    def p_joint(self, prev_word: str, prev_line: str, target: str) -> float:
        y = self._y(target)
        key = (prev_word, prev_line)
        total = self.joint_totals[key]
        return (self.joint[(prev_word, prev_line, y)] + self.alpha * self.p_markov(prev_word, y)) / (total + self.alpha)


def _prob(model: OnsetModel, event: Event, mode: str) -> float:
    if mode == "unigram":
        return model.p_uni(event.target)
    if mode == "markov":
        return model.p_markov(event.previous_word_final, event.target)
    if mode == "joint":
        return model.p_joint(event.previous_word_final, event.previous_line_final, event.target)
    raise ValueError(f"unknown mode {mode}")


def _score(model: OnsetModel, events: Sequence[Event], mode: str) -> dict:
    losses = [-math.log2(max(_prob(model, event, mode), 1e-15)) for event in events]
    return {
        "events": len(events),
        "mean_log_loss_bits": sum(losses) / len(losses) if losses else 0.0,
        "perplexity": 2 ** (sum(losses) / len(losses)) if losses else 0.0,
        "event_losses": losses,
    }


def _tune_alpha(fit_events: Sequence[Event], val_events: Sequence[Event],
                mode: str, alphas: Sequence[float]) -> tuple[float, float]:
    if not val_events:
        return float(alphas[0]), 0.0
    best_alpha, best_loss = float(alphas[0]), float("inf")
    for alpha in alphas:
        model = OnsetModel(float(alpha)).fit(fit_events)
        loss = _score(model, val_events, mode)["mean_log_loss_bits"]
        if loss < best_loss:
            best_alpha, best_loss = float(alpha), loss
    return best_alpha, best_loss


def _aggregate(losses_by_page: dict[str, list[float]]) -> float:
    count = sum(len(values) for values in losses_by_page.values())
    return sum(sum(values) for values in losses_by_page.values()) / count if count else 0.0


def _cluster_bootstrap_gains(page_losses: dict[str, dict[str, list[float]]],
                             iterations: int = 2000, seed: int = 1701) -> dict:
    pages = sorted(page_losses)
    if not pages:
        return {"iterations": 0, "gain_joint_vs_markov_95ci_bits": [0.0, 0.0],
                "gain_joint_vs_shuffled_95ci_bits": [0.0, 0.0]}
    rng = random.Random(seed)
    gains_markov: list[float] = []
    gains_null: list[float] = []
    for _ in range(iterations):
        sampled = [rng.choice(pages) for _ in pages]
        sums = {"markov": 0.0, "joint": 0.0, "shuffled": 0.0}
        n = 0
        for page in sampled:
            arrays = page_losses[page]
            size = len(arrays["joint"])
            n += size
            for key in sums:
                sums[key] += sum(arrays[key])
        if n:
            gains_markov.append((sums["markov"] - sums["joint"]) / n)
            gains_null.append((sums["shuffled"] - sums["joint"]) / n)
    def interval(values: list[float]) -> list[float]:
        values.sort()
        return [values[int(0.025 * (len(values)-1))],
                values[int(0.975 * (len(values)-1))]]
    return {
        "iterations": iterations,
        "gain_joint_vs_markov_95ci_bits": interval(gains_markov),
        "gain_joint_vs_shuffled_95ci_bits": interval(gains_null),
    }


def run_five_fold_probe(loci: Sequence[Locus], n_folds: int = 5,
                        alphas: Sequence[float] = DEFAULT_ALPHAS,
                        bootstrap_iterations: int = 2000) -> dict:
    """Nested folio-blocked CV; all tuning uses only each outer training fold."""
    eligible_loci = [x for x in loci if x.page not in EXCLUDED_FOLIOS]
    events = extract_events(eligible_loci)
    assignment = _five_fold_assignment(eligible_loci, n_folds, "voynich-context-cv-v2")
    fold_reports: list[dict] = []
    page_losses: dict[str, dict[str, list[float]]] = {}

    for fold in range(n_folds):
        train_pages = {page for page, assigned in assignment.items() if assigned != fold}
        test_pages = {page for page, assigned in assignment.items() if assigned == fold}
        train = [e for e in events if e.page in train_pages]
        test = [e for e in events if e.page in test_pages]
        fit_pages, val_pages = _inner_validation_pages(train, 0.20, f"inner-v2-{fold}")
        fit = [e for e in train if e.page in fit_pages]
        val = [e for e in train if e.page in val_pages]
        if not fit or not test:
            fold_reports.append({"fold": fold, "skipped": "empty fit or test partition"})
            continue

        shuffled_fit, shuffled_val, shuffled_test = (
            _shuffle_line_context(fit), _shuffle_line_context(val), _shuffle_line_context(test)
        )
        chosen = {}
        validation_losses = {}
        for mode, fit_data, val_data in (
            ("unigram", fit, val), ("markov", fit, val), ("joint", fit, val),
            ("shuffled_joint", shuffled_fit, shuffled_val),
        ):
            actual_mode = "joint" if mode == "shuffled_joint" else mode
            alpha, val_loss = _tune_alpha(fit_data, val_data, actual_mode, alphas)
            chosen[mode] = alpha
            validation_losses[mode] = val_loss

        models = {
            "unigram": OnsetModel(chosen["unigram"]).fit(train),
            "markov": OnsetModel(chosen["markov"]).fit(train),
            "joint": OnsetModel(chosen["joint"]).fit(train),
            "shuffled": OnsetModel(chosen["shuffled_joint"]).fit(
                _shuffle_line_context(train)
            ),
        }
        scores = {
            "unigram": _score(models["unigram"], test, "unigram"),
            "markov": _score(models["markov"], test, "markov"),
            "joint": _score(models["joint"], test, "joint"),
            "shuffled_line_control": _score(
                models["shuffled"], shuffled_test, "joint"
            ),
        }

        for event_index, event in enumerate(test):
            page = event.page
            bucket = page_losses.setdefault(page, {
                "markov": [], "joint": [], "shuffled": []
            })
            bucket["markov"].append(scores["markov"]["event_losses"][event_index])
            bucket["joint"].append(scores["joint"]["event_losses"][event_index])
            bucket["shuffled"].append(scores["shuffled_line_control"]["event_losses"][event_index])

        fold_reports.append({
            "fold": fold,
            "train_pages": len(train_pages),
            "test_pages": len(test_pages),
            "train_events": len(train),
            "validation_pages": len(val_pages),
            "validation_events": len(val),
            "test_events": len(test),
            "selected_alpha": chosen,
            "validation_log_loss_bits": validation_losses,
            "test_log_loss_bits": {
                key: value["mean_log_loss_bits"] for key, value in scores.items()
            },
        })

    pooled = {}
    for key in ("markov", "joint", "shuffled"):
        pooled[key] = _aggregate({p: vals[key] for p, vals in page_losses.items()})
    gains = {
        "joint_gain_vs_markov_bits": pooled["markov"] - pooled["joint"],
        "joint_gain_vs_shuffled_line_bits": pooled["shuffled"] - pooled["joint"],
    }
    return {
        "method": "5-fold outer folio-blocked CV; inner folio-blocked alpha tuning",
        "excluded_folios": sorted(EXCLUDED_FOLIOS),
        "n_folds": n_folds,
        "alpha_grid": list(alphas),
        "counts": {
            "eligible_folios": len(assignment),
            "events": len(events),
            "out_of_fold_folios_scored": len(page_losses),
            "out_of_fold_events_scored": sum(len(v["joint"]) for v in page_losses.values()),
        },
        "pooled_out_of_fold_log_loss_bits": pooled,
        "gains_bits": gains,
        "cluster_bootstrap_95ci": _cluster_bootstrap_gains(
            page_losses, iterations=bootstrap_iterations
        ),
        "folds": fold_reports,
        "interpretation_guardrail": (
            "The target is the first glyph of each word. Positive out-of-fold gain "
            "with a cluster-bootstrap interval above zero supports contextual "
            "predictability, but does not establish a shared inventory, a "
            "permutation cipher, or a decipherment."
        ),
    }
