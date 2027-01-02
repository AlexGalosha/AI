"""Test whether previous-word glyph context adds signal beyond word position."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import math
import random
from typing import Sequence

from kircher.context_probe_cv import (
    DEFAULT_ALPHAS, Event, _five_fold_assignment, _inner_validation_pages,
    extract_events,
)
from voynich.ivtff import Locus


def _internal(events: Sequence[Event]) -> list[Event]:
    return [e for e in events if e.index > 0]


def _position(event: Event) -> int:
    # Internal positions 1, 2, 3, and 4+.
    return min(event.index, 4)


class PositionOnsetModel:
    """Hierarchical onset model: position-only, or previous-glyph + position."""
    def __init__(self, alpha: float):
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        self.alpha = alpha
        self.vocab: set[str] = set()
        self.uni: Counter[str] = Counter()
        self.pos: Counter[tuple[int, str]] = Counter()
        self.pos_totals: Counter[int] = Counter()
        self.context_pos: Counter[tuple[str, int, str]] = Counter()
        self.context_pos_totals: Counter[tuple[str, int]] = Counter()

    def fit(self, events: Sequence[Event]) -> "PositionOnsetModel":
        self.vocab = {e.target for e in events}
        self.vocab.add("<UNK>")
        for e in events:
            y = e.target if e.target in self.vocab else "<UNK>"
            p = _position(e)
            self.uni[y] += 1
            self.pos[(p, y)] += 1
            self.pos_totals[p] += 1
            key = (e.previous_word_final, p)
            self.context_pos[(key[0], key[1], y)] += 1
            self.context_pos_totals[key] += 1
        return self

    def _y(self, target: str) -> str:
        return target if target in self.vocab else "<UNK>"

    def p_uni(self, target: str) -> float:
        y = self._y(target)
        return (self.uni[y] + self.alpha) / (
            sum(self.uni.values()) + self.alpha * len(self.vocab)
        )

    def p_position(self, position: int, target: str) -> float:
        y = self._y(target)
        total = self.pos_totals[position]
        return (self.pos[(position, y)] + self.alpha * self.p_uni(y)) / (
            total + self.alpha
        )

    def p_context_position(self, context: str, position: int, target: str) -> float:
        y = self._y(target)
        key = (context, position)
        total = self.context_pos_totals[key]
        return (self.context_pos[(context, position, y)] +
                self.alpha * self.p_position(position, y)) / (total + self.alpha)


def _losses(model: PositionOnsetModel, events: Sequence[Event],
            use_context: bool) -> list[float]:
    result = []
    for e in events:
        if use_context:
            p = model.p_context_position(e.previous_word_final, _position(e), e.target)
        else:
            p = model.p_position(_position(e), e.target)
        result.append(-math.log2(max(p, 1e-15)))
    return result


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _tune(fit: Sequence[Event], val: Sequence[Event], use_context: bool,
          alphas: Sequence[float]) -> tuple[float, float]:
    if not val:
        return float(alphas[0]), 0.0
    best_alpha, best_loss = float(alphas[0]), float("inf")
    for alpha in alphas:
        model = PositionOnsetModel(float(alpha)).fit(fit)
        loss = _mean(_losses(model, val, use_context))
        if loss < best_loss:
            best_alpha, best_loss = float(alpha), loss
    return best_alpha, best_loss


def _permute_within_line(events: Sequence[Event], seed: int,
                         preserve_position: bool = False) -> list[Event]:
    groups: dict[tuple, list[int]] = defaultdict(list)
    for i, e in enumerate(events):
        position_bucket = _position(e) if preserve_position else None
        groups[(e.page, e.line, position_bucket)].append(i)
    result = list(events)
    for group_key, indices in groups.items():
        page, line = group_key[0], group_key[1]
        values = [events[i].previous_word_final for i in indices]
        local_seed = int(sha256(
            f"{seed}|{page}|{line}".encode()
        ).hexdigest()[:16], 16)
        shuffled = values[:]
        random.Random(local_seed).shuffle(shuffled)
        if len(shuffled) > 1 and len(set(shuffled)) > 1 and shuffled == values:
            shuffled = values[1:] + values[:1]
        for i, value in zip(indices, shuffled):
            e = events[i]
            result[i] = Event(e.page, e.line, e.index, e.target, value,
                              e.previous_line_final, e.illustration, e.currier)
    return result


def _bootstrap_ci(page_losses: dict[str, dict[str, list[float]]],
                  iterations: int = 2000, seed: int = 1701) -> list[float]:
    pages = sorted(page_losses)
    if not pages:
        return [None, None]
    rng = random.Random(seed)
    gains = []
    for _ in range(iterations):
        sampled = [rng.choice(pages) for _ in pages]
        numerator = count = 0
        for page in sampled:
            pos = page_losses[page]["position"]
            ctx = page_losses[page]["context_position"]
            numerator += sum(pos) - sum(ctx)
            count += len(pos)
        if count:
            gains.append(numerator / count)
    gains.sort()
    return [gains[int(.025 * (len(gains)-1))],
            gains[int(.975 * (len(gains)-1))]]


def run_position_control(loci: Sequence[Locus], n_folds: int = 5,
                         permutations: int = 500,
                         alphas: Sequence[float] = DEFAULT_ALPHAS,
                         bootstrap_iterations: int = 2000,
                         preserve_position_in_permutation: bool = False) -> dict:
    if permutations < 20:
        raise ValueError("Use at least 20 permutations")
    eligible = [x for x in loci if x.page not in {"f83v", "f84v"}]
    events = _internal(extract_events(eligible))
    assignment = _five_fold_assignment(eligible, n_folds, "voynich-word-context-v1")
    total_position_loss = total_context_loss = total_events = 0
    null_numerators = [0.0] * permutations
    null_denominators = [0] * permutations
    page_losses: dict[str, dict[str, list[float]]] = {}
    fold_reports = []
    out_pages: set[str] = set()
    out_events = 0

    for fold in range(n_folds):
        train_pages = {p for p, f in assignment.items() if f != fold}
        test_pages = {p for p, f in assignment.items() if f == fold}
        train = [e for e in events if e.page in train_pages]
        test = [e for e in events if e.page in test_pages]
        fit_pages, val_pages = _inner_validation_pages(
            train, .20, f"position-inner-{fold}"
        )
        fit = [e for e in train if e.page in fit_pages]
        val = [e for e in train if e.page in val_pages]
        if not fit or not test:
            fold_reports.append({"fold": fold, "skipped": "empty fit or test"})
            continue

        pos_alpha, pos_val = _tune(fit, val, False, alphas)
        ctx_alpha, ctx_val = _tune(fit, val, True, alphas)
        pos_model = PositionOnsetModel(pos_alpha).fit(train)
        ctx_model = PositionOnsetModel(ctx_alpha).fit(train)
        pos_losses = _losses(pos_model, test, False)
        ctx_losses = _losses(ctx_model, test, True)
        fold_gain = sum(pos_losses) - sum(ctx_losses)
        total_position_loss += sum(pos_losses)
        total_context_loss += sum(ctx_losses)
        total_events += len(test)
        out_pages.update(e.page for e in test)
        out_events += len(test)

        for e, lp, lc in zip(test, pos_losses, ctx_losses):
            bucket = page_losses.setdefault(e.page, {
                "position": [], "context_position": []
            })
            bucket["position"].append(lp)
            bucket["context_position"].append(lc)

        combined = train + test
        fold_null = []
        for rep in range(permutations):
            shuffled = _permute_within_line(
                combined, 910000 + fold * 10000 + rep,
                preserve_position=preserve_position_in_permutation,
            )
            p_train = [e for e in shuffled if e.page in train_pages]
            p_test = [e for e in shuffled if e.page in test_pages]
            p_fit = [e for e in p_train if e.page in fit_pages]
            p_val = [e for e in p_train if e.page in val_pages]
            p_alpha, _ = _tune(p_fit, p_val, True, alphas)
            p_model = PositionOnsetModel(p_alpha).fit(p_train)
            p_losses = _losses(p_model, p_test, True)
            null_gain_sum = sum(pos_losses) - sum(p_losses)
            null_numerators[rep] += null_gain_sum
            null_denominators[rep] += len(p_test)
            fold_null.append(null_gain_sum / len(p_test))
        fold_reports.append({
            "fold": fold, "train_pages": len(train_pages),
            "test_pages": len(test_pages), "train_events": len(train),
            "validation_events": len(val), "test_events": len(test),
            "selected_alpha": {"position": pos_alpha, "context_plus_position": ctx_alpha},
            "validation_log_loss_bits": {"position": pos_val, "context_plus_position": ctx_val},
            "test_log_loss_bits": {
                "position": _mean(pos_losses), "context_plus_position": _mean(ctx_losses)
            },
            "observed_gain_bits": fold_gain / len(test),
            "permutation_null_mean_gain_bits": _mean(fold_null),
        })

    observed = ((total_position_loss - total_context_loss) / total_events
                if total_events else 0.0)
    null_stats = [
        null_numerators[i] / null_denominators[i]
        for i in range(permutations) if null_denominators[i]
    ]
    sorted_null = sorted(null_stats)
    null_mean = _mean(null_stats)
    p_value = ((sum(x >= observed for x in null_stats) + 1) / (len(null_stats) + 1)
               if null_stats else None)
    all_groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for e in events:
        all_groups[(e.page, e.line)].append(e.previous_word_final)
    active = [v for v in all_groups.values() if len(v) > 1 and len(set(v)) > 1]
    return {
        "experiment": ("previous-word-plus-position-stratified-permutation-v1"
                       if preserve_position_in_permutation else "previous-word-plus-position-v1"),
        "method": ("nested 5-fold whole-page CV; internal words only; position-only baseline vs previous-word-final plus current within-line word-position; permutation within each line AND position bucket"
                   if preserve_position_in_permutation else "nested 5-fold whole-page CV; internal words only; position-only baseline vs previous-word-final plus current within-line word-position; permutation within each line"),
        "permutations": permutations,
        "position_buckets": {"1": "first internal word", "2": "second", "3": "third", "4": "fourth and later"},
        "counts": {
            "eligible_pages": len(assignment), "internal_word_events": len(events),
            "permutable_line_groups": len(active),
            "permutable_events": sum(len(v) for v in active),
            "out_of_fold_pages": len(out_pages), "out_of_fold_events": out_events,
        },
        "observed_gain_bits_position_vs_context_plus_position": observed,
        "page_cluster_bootstrap_95ci_bits": {
            "iterations": bootstrap_iterations,
            "ci95_bits": _bootstrap_ci(page_losses, bootstrap_iterations),
        },
        "permutation_null": {
            "replicate_statistics": len(null_stats), "mean_bits": null_mean,
            "sd_bits": (sum((x-null_mean)**2 for x in null_stats) /
                        (len(null_stats)-1))**0.5 if len(null_stats)>1 else 0.0,
            "q025_bits": sorted_null[int(.025*(len(sorted_null)-1))] if sorted_null else None,
            "median_bits": sorted_null[len(sorted_null)//2] if sorted_null else None,
            "q975_bits": sorted_null[int(.975*(len(sorted_null)-1))] if sorted_null else None,
            "empirical_one_sided_p": p_value,
        },
        "folds": fold_reports,
        "guardrails": [
            "The primary analysis excludes the first word on every line.",
            "Both models condition on the current word's within-line position.",
            "The context model additionally conditions on the previous word's final glyph.",
            ("Permutation labels are shuffled only within the same line and same coarse word-position bucket."
             if preserve_position_in_permutation else "Permutation labels are shuffled only within the same line."),
            "This tests predictive information beyond coarse word position, not decipherment."
        ],
    }
