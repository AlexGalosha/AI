"""Robustness benchmark: independent positive priors vs many mismatched priors.

Runs the same ciphertext-only exhaustive key search against several independently
sampled training corpora from the true synthetic source and many unrelated source
languages. Synthetic calibration only; never runs on Voynich data.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from kircher.hypotheses.toy_ciphertext_recovery import (
    ALPHABET,
    CONTEXTS,
    encrypt,
    fit_bigram,
    language_matrix,
    rank_true_plaintext,
    recover,
    sample_words,
)


def accuracy(reference: list[str], candidate: list[str]) -> tuple[float, float]:
    exact = sum(a == b for a, b in zip(reference, candidate)) / len(reference)
    chars = sum(a == b for x, y in zip(reference, candidate) for a, b in zip(x, y))
    total = sum(map(len, reference))
    return exact, chars / total


def run_trial(seed: int, positive_replicates: int = 3, wrong_replicates: int = 10) -> dict:
    source = language_matrix(seed + 100_000)
    holdout = sample_words(random.Random(seed + 200_000), 80, source)
    key_rng = random.Random(seed + 300_000)
    key = {
        context: dict(zip(ALPHABET, key_rng.sample(list(ALPHABET), len(ALPHABET))))
        for context in CONTEXTS
    }
    ciphertext = encrypt(holdout, key)

    positive = []
    for rep in range(positive_replicates):
        train = sample_words(
            random.Random(seed * 1000 + rep + 400_000), 6000, source
        )
        model = fit_bigram(train)
        decoded, score, _, tested = recover(ciphertext, model)
        rank = rank_true_plaintext(ciphertext, model, holdout)
        exact, char = accuracy(holdout, decoded)
        positive.append({
            "replicate": rep,
            "exact_word_accuracy": exact,
            "character_accuracy": char,
            "true_plaintext_rank": rank["true_plaintext_rank"],
            "tied_keys_with_truth": rank["candidate_scores_tied_with_truth"],
            "best_minus_true_log_score": rank["best_minus_true_log_score"],
            "keys_tested": tested,
        })

    wrong = []
    for rep in range(wrong_replicates):
        wrong_seed = seed * 10_000 + rep + 500_000
        wrong_source = language_matrix(wrong_seed)
        wrong_train = sample_words(
            random.Random(wrong_seed + 1_000_000), 6000, wrong_source
        )
        model = fit_bigram(wrong_train)
        decoded, score, _, tested = recover(ciphertext, model)
        rank = rank_true_plaintext(ciphertext, model, holdout)
        exact, char = accuracy(holdout, decoded)
        wrong.append({
            "replicate": rep,
            "exact_word_accuracy": exact,
            "character_accuracy": char,
            "true_plaintext_rank": rank["true_plaintext_rank"],
            "tied_keys_with_truth": rank["candidate_scores_tied_with_truth"],
            "best_minus_true_log_score": rank["best_minus_true_log_score"],
            "keys_tested": tested,
        })

    return {
        "seed": seed,
        "positive_prior_trials": positive,
        "wrong_prior_trials": wrong,
        "positive_top1_rate": sum(x["true_plaintext_rank"] == 1 for x in positive) / len(positive),
        "wrong_top1_rate": sum(x["true_plaintext_rank"] == 1 for x in wrong) / len(wrong),
        "positive_mean_exact_accuracy": sum(x["exact_word_accuracy"] for x in positive) / len(positive),
        "wrong_mean_exact_accuracy": sum(x["exact_word_accuracy"] for x in wrong) / len(wrong),
    }


def main() -> None:
    trials = [run_trial(seed) for seed in range(12)]
    positive = [x for trial in trials for x in trial["positive_prior_trials"]]
    wrong = [x for trial in trials for x in trial["wrong_prior_trials"]]
    report = {
        "experiment": "ciphertext_only_recovery_prior_robustness",
        "status": "synthetic_calibration_only",
        "source_seeds": len(trials),
        "positive_prior_replicates_per_seed": 3,
        "wrong_prior_replicates_per_seed": 10,
        "total_positive_prior_trials": len(positive),
        "total_wrong_prior_trials": len(wrong),
        "keys_per_search": 1296,
        "training_words_per_prior": 6000,
        "holdout_words_per_seed": 80,
        "positive_true_plaintext_top1_rate": sum(x["true_plaintext_rank"] == 1 for x in positive) / len(positive),
        "wrong_true_plaintext_top1_rate": sum(x["true_plaintext_rank"] == 1 for x in wrong) / len(wrong),
        "positive_mean_exact_word_accuracy": sum(x["exact_word_accuracy"] for x in positive) / len(positive),
        "wrong_mean_exact_word_accuracy": sum(x["exact_word_accuracy"] for x in wrong) / len(wrong),
        "positive_true_rank_median": sorted(x["true_plaintext_rank"] for x in positive)[len(positive) // 2],
        "wrong_true_rank_median": sorted(x["true_plaintext_rank"] for x in wrong)[len(wrong) // 2],
        "positive_tie_rate": sum(x["tied_keys_with_truth"] > 1 for x in positive) / len(positive),
        "wrong_tie_rate": sum(x["tied_keys_with_truth"] > 1 for x in wrong) / len(wrong),
        "trials": trials,
        "known_plaintext_used_in_search": False,
        "voynich_tested": False,
        "interpretation": (
            "Compares multiple independently trained priors from the true synthetic source "
            "against many independently generated mismatched-language priors. A high wrong-prior "
            "top-1 or exact-recovery rate means language scoring is not discriminative enough. "
            "This is calibration of a toy model, not evidence about the Voynich manuscript."
        ),
    }
    out = Path("results/ciphertext-only-prior-robustness")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
