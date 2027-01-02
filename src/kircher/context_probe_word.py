"""Test whether previous-word-final glyph predicts onset on internal words.

Uses nested whole-page CV and a within-page permutation null that breaks the
alignment between each internal word and its preceding-word context.
"""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import random
from typing import Sequence

from kircher.context_probe_cv import (
    DEFAULT_ALPHAS, Event, OnsetModel, _five_fold_assignment,
    _inner_validation_pages, _score, _tune_alpha, extract_events,
)
from voynich.ivtff import Locus


def _internal(events: Sequence[Event]) -> list[Event]:
    return [e for e in events if e.index > 0]


def _permute_previous_word(events: Sequence[Event], seed: int) -> list[Event]:
    """Shuffle previous-word labels among internal word positions within page."""
    by_page: dict[str, list[int]] = defaultdict(list)
    for i, event in enumerate(events):
        by_page[event.page].append(i)
    result = list(events)
    for page, indices in by_page.items():
        values = [events[i].previous_word_final for i in indices]
        page_seed = int(sha256(f"{seed}|{page}".encode()).hexdigest()[:16], 16)
        rng = random.Random(page_seed)
        shuffled = values[:]
        rng.shuffle(shuffled)
        # Ensure a non-identity reassignment when possible.
        if len(shuffled) > 1 and shuffled == values:
            shuffled = values[1:] + values[:1]
        for i, value in zip(indices, shuffled):
            e = events[i]
            result[i] = Event(e.page, e.line, e.index, e.target, value,
                              e.previous_line_final, e.illustration, e.currier)
    return result


def _losses_by_page(model: OnsetModel, events: Sequence[Event], mode: str) -> dict[str, list[float]]:
    scored = _score(model, events, mode)["event_losses"]
    result: dict[str, list[float]] = defaultdict(list)
    for event, loss in zip(events, scored):
        result[event.page].append(loss)
    return result


def _bootstrap_gain(page_losses: dict[str, dict[str, list[float]]],
                    iterations: int = 2000, seed: int = 1701) -> dict:
    pages = sorted(page_losses)
    if not pages:
        return {"iterations": 0, "ci95_bits": [None, None]}
    rng = random.Random(seed)
    gains = []
    for _ in range(iterations):
        sampled = [rng.choice(pages) for _ in pages]
        total_uni = total_markov = count = 0
        for page in sampled:
            uni = page_losses[page]["unigram"]
            markov = page_losses[page]["markov"]
            total_uni += sum(uni)
            total_markov += sum(markov)
            count += len(uni)
        if count:
            gains.append((total_uni - total_markov) / count)
    gains.sort()
    return {
        "iterations": iterations,
        "ci95_bits": [gains[int(.025 * (len(gains)-1))],
                      gains[int(.975 * (len(gains)-1))]],
    }


def run_word_context_probe(loci: Sequence[Locus], n_folds: int = 5,
                           permutations: int = 100,
                           alphas: Sequence[float] = DEFAULT_ALPHAS,
                           bootstrap_iterations: int = 2000) -> dict:
    if permutations < 20:
        raise ValueError("Use at least 20 permutations")
    eligible = [x for x in loci if x.page not in {"f83v", "f84v"}]
    all_events = _internal(extract_events(eligible))
    assignment = _five_fold_assignment(eligible, n_folds, "voynich-word-context-v1")
    fold_reports = []
    observed_gains = []
    null_by_rep = [[] for _ in range(permutations)]
    page_losses: dict[str, dict[str, list[float]]] = {}
    out_pages: set[str] = set()
    out_events = 0

    for fold in range(n_folds):
        train_pages = {p for p, f in assignment.items() if f != fold}
        test_pages = {p for p, f in assignment.items() if f == fold}
        train = [e for e in all_events if e.page in train_pages]
        test = [e for e in all_events if e.page in test_pages]
        fit_pages, val_pages = _inner_validation_pages(train, .20, f"word-inner-{fold}")
        fit = [e for e in train if e.page in fit_pages]
        val = [e for e in train if e.page in val_pages]
        if not fit or not test:
            fold_reports.append({"fold": fold, "skipped": "empty fit or test"})
            continue

        uni_alpha, uni_val = _tune_alpha(fit, val, "unigram", alphas)
        markov_alpha, markov_val = _tune_alpha(fit, val, "markov", alphas)
        uni_model = OnsetModel(uni_alpha).fit(train)
        markov_model = OnsetModel(markov_alpha).fit(train)
        uni_loss = _score(uni_model, test, "unigram")["mean_log_loss_bits"]
        markov_loss = _score(markov_model, test, "markov")["mean_log_loss_bits"]
        gain = uni_loss - markov_loss
        observed_gains.append(gain)
        out_pages.update(e.page for e in test)
        out_events += len(test)
        uni_page = _losses_by_page(uni_model, test, "unigram")
        markov_page = _losses_by_page(markov_model, test, "markov")
        for page in test_pages:
            if page in uni_page:
                page_losses[page] = {
                    "unigram": uni_page[page], "markov": markov_page[page]
                }

        fold_null = []
        fold_events = fit + val + test
        for rep in range(permutations):
            shuffled = _permute_previous_word(
                fold_events, seed=720000 + fold * 10000 + rep
            )
            p_fit, p_val, p_train, p_test = (
                shuffled[:len(fit)],
                shuffled[len(fit):len(fit)+len(val)],
                shuffled[len(fit)+len(val):len(fit)+len(val)+len(train)],
                shuffled[len(fit)+len(val)+len(train):],
            )
            # Above concatenation order must match the actual partitions.
            # Rebuild explicitly to avoid relying on fold_events ordering.
            combined = fit + val + train + test
            shuffled_combined = _permute_previous_word(
                combined, seed=720000 + fold * 10000 + rep
            )
            nfit, nval, ntrain = len(fit), len(val), len(train)
            p_fit = shuffled_combined[:nfit]
            p_val = shuffled_combined[nfit:nfit+nval]
            p_train = shuffled_combined[nfit+nval:nfit+nval+ntrain]
            p_test = shuffled_combined[nfit+nval+ntrain:]
            p_alpha, _ = _tune_alpha(p_fit, p_val, "markov", alphas)
            p_model = OnsetModel(p_alpha).fit(p_train)
            p_loss = _score(p_model, p_test, "markov")["mean_log_loss_bits"]
            fold_null.append(uni_loss - p_loss)
            null_by_rep[rep].append(uni_loss - p_loss)
        fold_reports.append({
            "fold": fold, "train_pages": len(train_pages), "test_pages": len(test_pages),
            "train_internal_events": len(train), "validation_internal_events": len(val),
            "test_internal_events": len(test),
            "selected_alpha": {"unigram": uni_alpha, "markov": markov_alpha},
            "validation_log_loss_bits": {"unigram": uni_val, "markov": markov_val},
            "test_log_loss_bits": {"unigram": uni_loss, "markov": markov_loss},
            "observed_markov_gain_bits": gain,
            "permutation_null_mean_gain_bits": sum(fold_null)/len(fold_null),
        })

    # Equal-weight fold statistic; each null replicate uses the same fold weighting.
    observed = sum(observed_gains)/len(observed_gains) if observed_gains else 0.0
    replicate_stats = [sum(xs)/len(xs) for xs in null_by_rep if xs]
    null_sorted = sorted(replicate_stats)
    null_mean = sum(null_sorted)/len(null_sorted) if null_sorted else 0.0
    p_value = ((sum(x >= observed for x in replicate_stats)+1)/(len(replicate_stats)+1)
               if replicate_stats else None)
    return {
        "experiment": "previous-word-context-v1",
        "method": "nested 5-fold whole-page CV; internal words only; within-page permutation of previous-word labels",
        "permutations": permutations,
        "counts": {
            "eligible_pages": len(assignment), "internal_word_events": len(all_events),
            "out_of_fold_pages": len(out_pages), "out_of_fold_events": out_events,
        },
        "observed_markov_gain_vs_unigram_bits": observed,
        "page_cluster_bootstrap_95ci_bits": _bootstrap_gain(
            page_losses, bootstrap_iterations
        ),
        "permutation_null": {
            "replicate_statistics": len(replicate_stats),
            "mean_bits": null_mean,
            "sd_bits": (sum((x-null_mean)**2 for x in replicate_stats) /
                        (len(replicate_stats)-1))**0.5 if len(replicate_stats)>1 else 0.0,
            "q025_bits": null_sorted[int(.025*(len(null_sorted)-1))] if null_sorted else None,
            "median_bits": null_sorted[len(null_sorted)//2] if null_sorted else None,
            "q975_bits": null_sorted[int(.975*(len(null_sorted)-1))] if null_sorted else None,
            "empirical_one_sided_p": p_value,
        },
        "folds": fold_reports,
        "guardrails": [
            "The primary analysis excludes the first word on every line.",
            "Previous-word context labels are permuted within each page, preserving page-level context frequencies.",
            "Alpha is tuned only on inner training pages; outer test pages are never used for tuning.",
            "A positive result supports predictive dependence only, not a decipherment or a specific permutation cipher."
        ],
    }            combined = train + test
            shuffled_combined = _permute_previous_word(
                combined, seed=720000 + fold * 10000 + rep
            )
            p_train = [e for e in shuffled_combined if e.page in train_pages]
            p_test = [e for e in shuffled_combined if e.page in test_pages]
            p_fit = [e for e in p_train if e.page in fit_pages]
            p_val = [e for e in p_train if e.page in val_pages]
            p_alpha, _ = _tune_alpha(p_fit, p_val, "markov", alphas)
            p_model = OnsetModel(p_alpha).fit(p_train)
            p_loss = _score(p_model, p_test, "markov")["mean_log_loss_bits"]
            fold_null.append(uni_loss - p_loss)
            null_by_rep[rep].append(uni_loss - p_loss)
        fold_reports.append({
            "fold": fold, "train_pages": len(train_pages), "test_pages": len(test_pages),
            "train_internal_events": len(train), "validation_internal_events": len(val),
            "test_internal_events": len(test),
            "selected_alpha": {"unigram": uni_alpha, "markov": markov_alpha},
            "validation_log_loss_bits": {"unigram": uni_val, "markov": markov_val},
            "test_log_loss_bits": {"unigram": uni_loss, "markov": markov_loss},
            "observed_markov_gain_bits": gain,
            "permutation_null_mean_gain_bits": sum(fold_null)/len(fold_null),
        })

    # Equal-weight fold statistic; each null replicate uses the same fold weighting.
    observed = sum(observed_gains)/len(observed_gains) if observed_gains else 0.0
    replicate_stats = [sum(xs)/len(xs) for xs in null_by_rep if xs]
    null_sorted = sorted(replicate_stats)
    null_mean = sum(null_sorted)/len(null_sorted) if null_sorted else 0.0
    p_value = ((sum(x >= observed for x in replicate_stats)+1)/(len(replicate_stats)+1)
               if replicate_stats else None)
    return {
        "experiment": "previous-word-context-v1",
        "method": "nested 5-fold whole-page CV; internal words only; within-page permutation of previous-word labels",
        "permutations": permutations,
        "counts": {
            "eligible_pages": len(assignment), "internal_word_events": len(all_events),
            "out_of_fold_pages": len(out_pages), "out_of_fold_events": out_events,
        },
        "observed_markov_gain_vs_unigram_bits": observed,
        "page_cluster_bootstrap_95ci_bits": _bootstrap_gain(
            page_losses, bootstrap_iterations
        ),
        "permutation_null": {
            "replicate_statistics": len(replicate_stats),
            "mean_bits": null_mean,
            "sd_bits": (sum((x-null_mean)**2 for x in replicate_stats) /
                        (len(replicate_stats)-1))**0.5 if len(replicate_stats)>1 else 0.0,
            "q025_bits": null_sorted[int(.025*(len(null_sorted)-1))] if null_sorted else None,
            "median_bits": null_sorted[len(null_sorted)//2] if null_sorted else None,
            "q975_bits": null_sorted[int(.975*(len(null_sorted)-1))] if null_sorted else None,
            "empirical_one_sided_p": p_value,
        },
        "folds": fold_reports,
        "guardrails": [
            "The primary analysis excludes the first word on every line.",
            "Previous-word context labels are permuted within each page, preserving page-level context frequencies.",
            "Alpha is tuned only on inner training pages; outer test pages are never used for tuning.",
            "A positive result supports predictive dependence only, not a decipherment or a specific permutation cipher."
        ],
    }
