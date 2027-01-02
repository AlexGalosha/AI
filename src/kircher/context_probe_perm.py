"""Permutation-null test for line-context contribution, with internal-word primary analysis."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import math
import random
from typing import Sequence

from kircher.context_probe_cv import (
    DEFAULT_ALPHAS, Event, OnsetModel, _five_fold_assignment,
    _inner_validation_pages, _score, _tune_alpha, extract_events,
)
from voynich.ivtff import Locus

def _internal(events: Sequence[Event]) -> list[Event]:
    return [e for e in events if e.index > 0]

def _line_mapping(events: Sequence[Event], seed: int) -> dict[tuple[str, str], str]:
    contexts: dict[tuple[str, str], str] = {}
    by_page: dict[str, list[str]] = defaultdict(list)
    for e in events:
        key = (e.page, e.line)
        if key not in contexts:
            contexts[key] = e.previous_line_final
            by_page[e.page].append(e.line)
    mapping = dict(contexts)
    for page, lines in by_page.items():
        if len(lines) < 2:
            continue
        # Keep the first line's BOS boundary fixed; permute only genuine
        # previous-line contexts among subsequent lines.
        movable_lines = lines[1:]
        if len(movable_lines) < 2:
            continue
        values = [contexts[(page, line)] for line in movable_lines]
        indices = list(range(len(movable_lines)))
        rng = random.Random(int(sha256(f"{seed}|{page}".encode()).hexdigest()[:16], 16))
        for _ in range(20):
            shuffled = indices[:]
            rng.shuffle(shuffled)
            if shuffled != indices:
                break
        else:
            shuffled = indices[1:] + indices[:1]
        for target_index, source_index in enumerate(shuffled):
            mapping[(page, movable_lines[target_index])] = values[source_index]
    return mapping

def _apply_mapping(events: Sequence[Event], mapping: dict[tuple[str, str], str]) -> list[Event]:
    return [Event(e.page, e.line, e.index, e.target, e.previous_word_final,
                  mapping[(e.page, e.line)], e.illustration, e.currier) for e in events]

def _mean(losses: Sequence[float]) -> float:
    return sum(losses) / len(losses) if losses else 0.0

def _gain(markov_model: OnsetModel, joint_model: OnsetModel,
          events: Sequence[Event], shuffled: bool = False) -> float:
    markov = _score(markov_model, events, "markov")["mean_log_loss_bits"]
    joint = _score(joint_model, events, "joint")["mean_log_loss_bits"]
    return markov - joint

def run_permutation_probe(loci: Sequence[Locus], n_folds: int = 5,
                          permutations: int = 100,
                          alphas: Sequence[float] = DEFAULT_ALPHAS) -> dict:
    if permutations < 20:
        raise ValueError("Use at least 20 permutations for a meaningful null distribution")
    events_all = extract_events([x for x in loci if x.page not in {"f83v", "f84v"}])
    internal_all = _internal(events_all)
    first_word_events = [e for e in events_all if e.index == 0]
    assignment = _five_fold_assignment(loci, n_folds, "voynich-context-cv-v3")
    actual_gains: list[float] = []
    null_gains: list[float] = []
    fold_reports = []
    scored_pages: set[str] = set()
    for fold in range(n_folds):
        train_pages = {p for p, f in assignment.items() if f != fold}
        test_pages = {p for p, f in assignment.items() if f == fold}
        train = [e for e in internal_all if e.page in train_pages]
        test = [e for e in internal_all if e.page in test_pages]
        fit_pages, val_pages = _inner_validation_pages(train, 0.20, f"inner-v3-{fold}")
        fit = [e for e in train if e.page in fit_pages]
        val = [e for e in train if e.page in val_pages]
        if not fit or not test:
            fold_reports.append({"fold": fold, "skipped": "empty internal-word partition"})
            continue

        markov_alpha, markov_val = _tune_alpha(fit, val, "markov", alphas)
        joint_alpha, joint_val = _tune_alpha(fit, val, "joint", alphas)
        markov_model = OnsetModel(markov_alpha).fit(train)
        joint_model = OnsetModel(joint_alpha).fit(train)
        markov_test = _score(markov_model, test, "markov")["mean_log_loss_bits"]
        joint_test = _score(joint_model, test, "joint")["mean_log_loss_bits"]
        observed = markov_test - joint_test
        actual_gains.append(observed)
        scored_pages.update(e.page for e in test)

        fold_null = []
        # The same page-specific mapping is applied to inner-fit, validation,
        # outer-train and outer-test for each replicate; no test outcomes tune alpha.
        fold_events = [e for e in events_all if e.page in train_pages | test_pages]
        for rep in range(permutations):
            mapping = _line_mapping(fold_events, seed=910000 + fold * 10000 + rep)
            p_fit, p_val, p_train, p_test = (
                _apply_mapping(part, mapping) for part in (fit, val, train, test)
            )
            p_alpha, _ = _tune_alpha(p_fit, p_val, "joint", alphas)
            p_model = OnsetModel(p_alpha).fit(p_train)
            p_loss = _score(p_model, p_test, "joint")["mean_log_loss_bits"]
            # Markov is invariant to line-context reassignment. Compare with
            # the same independently tuned previous-word baseline.
            fold_null.append(markov_test - p_loss)
        null_gains.extend(fold_null)
        fold_reports.append({
            "fold": fold, "train_pages": len(train_pages), "test_pages": len(test_pages),
            "train_internal_events": len(train), "validation_internal_events": len(val),
            "test_internal_events": len(test), "selected_alpha": {
                "markov": markov_alpha, "joint": joint_alpha
            }, "validation_log_loss_bits": {"markov": markov_val, "joint": joint_val},
            "observed_joint_gain_bits": observed,
            "permutation_null_mean_gain_bits": _mean(fold_null),
        })

    null_sorted = sorted(null_gains)
    observed_mean = _mean(actual_gains)
    null_mean = _mean(null_gains)
    # Pooled fold means are the observed statistic; permutation rank is
    # calculated against pooled replicate statistics with fold pairing.
    replicate_stats = []
    if fold_reports and all("skipped" not in f for f in fold_reports):
        valid_folds = [f for f in fold_reports]
        for rep in range(permutations):
            replicate_stats.append(_mean([
                # recover fold-local entries from the append order
                null_gains[i * permutations + rep]
                for i in range(len(valid_folds))
            ]))
    p_value = ((sum(x >= observed_mean for x in replicate_stats) + 1) /
               (len(replicate_stats) + 1)) if replicate_stats else None
    def quantile(values: list[float], q: float) -> float:
        if not values:
            return 0.0
        return values[min(len(values)-1, int(q * (len(values)-1)))]
    # Exact structural check: previous-word and previous-line contexts coincide
    # for the first word of each line, but not generally for internal words.
    first_equal = sum(e.previous_word_final == e.previous_line_final for e in first_word_events)
    internal_equal = sum(e.previous_word_final == e.previous_line_final for e in internal_all)
    return {
        "experiment": "context-probe-v3-permutation-null",
        "method": "nested 5-fold whole-folio CV; inner-fold alpha tuning; within-folio line-context permutations",
        "permutations": permutations,
        "counts": {
            "eligible_folios": len(assignment), "all_word_events": len(events_all),
            "first_word_events": len(first_word_events), "internal_word_events": len(internal_all),
            "out_of_fold_internal_folios": len(scored_pages),
            "out_of_fold_internal_events": sum(f.get("test_internal_events", 0) for f in fold_reports),
            "first_word_context_equal_count": first_equal,
            "first_word_context_equal_rate": first_equal / len(first_word_events) if first_word_events else 0.0,
            "internal_context_equal_count": internal_equal,
            "internal_context_equal_rate": internal_equal / len(internal_all) if internal_all else 0.0,
        },
        "observed_joint_gain_vs_markov_bits": observed_mean,
        "permutation_null": {
            "replicate_statistics": len(replicate_stats), "mean_bits": null_mean,
            "sd_bits": (sum((x-null_mean)**2 for x in replicate_stats) / (len(replicate_stats)-1))**0.5 if len(replicate_stats)>1 else 0.0,
            "q025_bits": quantile(sorted(replicate_stats), 0.025) if replicate_stats else None,
            "median_bits": quantile(sorted(replicate_stats), 0.5) if replicate_stats else None,
            "q975_bits": quantile(sorted(replicate_stats), 0.975) if replicate_stats else None,
            "empirical_one_sided_p": p_value,
            "rank_observed_among_null": (sum(x < observed_mean for x in replicate_stats) + 1) if replicate_stats else None,
        },
        "folds": fold_reports,
        "guardrails": [
            "Primary analysis includes only words after the first word on each line.",
            "The first word's previous-word and previous-line contexts are identical by construction.",
            "The empirical p-value tests incremental line-context predictive gain, not decipherment.",
            "Line contexts are reassigned among lines within the same folio; source-context glyph frequencies are preserved per folio."
        ],
    }
