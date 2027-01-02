"""Training-size scaling test for ciphertext-only recovery on synthetic data."""
from __future__ import annotations

import json
import random
from pathlib import Path

from kircher.hypotheses.toy_ciphertext_recovery import (
    ALPHABET, CONTEXTS, encrypt, fit_bigram, language_matrix,
    rank_true_plaintext, recover, sample_words,
)


def run_case(seed: int, n_train: int, replicate: int) -> dict:
    source = language_matrix(seed + 700_000)
    holdout = sample_words(random.Random(seed + 800_000), 120, source)
    key_rng = random.Random(seed + 900_000)
    key = {
        context: dict(zip(ALPHABET, key_rng.sample(list(ALPHABET), len(ALPHABET))))
        for context in CONTEXTS
    }
    ciphertext = encrypt(holdout, key)
    train = sample_words(
        random.Random(seed * 100_000 + n_train * 10 + replicate + 1_000_000),
        n_train,
        source,
    )
    model = fit_bigram(train)
    decoded, _, _, tested = recover(ciphertext, model)
    diag = rank_true_plaintext(ciphertext, model, holdout)
    exact = sum(a == b for a, b in zip(holdout, decoded)) / len(holdout)
    char_ok = sum(a == b for x, y in zip(holdout, decoded) for a, b in zip(x, y))
    char_total = sum(map(len, holdout))
    return {
        "seed": seed,
        "training_words": n_train,
        "replicate": replicate,
        "exact_word_accuracy": exact,
        "character_accuracy": char_ok / char_total,
        "true_plaintext_rank": diag["true_plaintext_rank"],
        "best_minus_true_log_score": diag["best_minus_true_log_score"],
        "keys_tested": tested,
    }


def main() -> None:
    sizes = (1000, 6000, 30000)
    rows = [
        run_case(seed, size, rep)
        for size in sizes
        for seed in range(12)
        for rep in range(2)
    ]
    summaries = []
    for size in sizes:
        group = [r for r in rows if r["training_words"] == size]
        ranks = sorted(r["true_plaintext_rank"] for r in group)
        summaries.append({
            "training_words": size,
            "trials": len(group),
            "top1_rate": sum(r["true_plaintext_rank"] == 1 for r in group) / len(group),
            "median_true_rank": ranks[len(ranks) // 2],
            "mean_exact_word_accuracy": sum(r["exact_word_accuracy"] for r in group) / len(group),
            "mean_character_accuracy": sum(r["character_accuracy"] for r in group) / len(group),
            "mean_best_minus_true_log_score": sum(r["best_minus_true_log_score"] for r in group) / len(group),
        })
    report = {
        "experiment": "ciphertext_only_training_size_scaling",
        "status": "synthetic_calibration_only",
        "source_seeds": 12,
        "replicates_per_source_and_size": 2,
        "holdout_words": 120,
        "training_sizes": list(sizes),
        "keys_per_search": 1296,
        "summaries": summaries,
        "trials": rows,
        "known_plaintext_used_in_search": False,
        "voynich_tested": False,
        "interpretation": (
            "Tests whether increasing independent plaintext training data improves true-text "
            "ranking and recovery under the same correctly specified toy bigram prior. "
            "It cannot establish that the Voynich manuscript uses this mechanism."
        ),
    }
    out = Path("results/ciphertext-only-training-size-scaling")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
