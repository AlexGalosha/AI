"""Ciphertext-only toy recovery with an independent plaintext language prior.

This is a calibration benchmark, NOT a Voynich attack. A tiny alphabet makes
exhaustive key search possible: 3! permutations for each of 4 contexts.
The plaintext prior is trained on independent plaintext documents; ciphertext
is never aligned with plaintext during key search.
"""
from __future__ import annotations

import itertools
import json
import random
from collections import Counter
from pathlib import Path

ALPHABET = "abc"
CONTEXTS = ("^", "a", "b", "c")
PERMS = tuple(itertools.permutations(ALPHABET))


def sample_words(rng: random.Random, n: int, matrix: dict[str, dict[str, float]]) -> list[str]:
    words = []
    for _ in range(n):
        length = rng.randint(2, 5)
        ch = rng.choice(ALPHABET)
        word = [ch]
        for _ in range(length - 1):
            weights = [matrix[ch][x] for x in ALPHABET]
            ch = rng.choices(list(ALPHABET), weights=weights, k=1)[0]
            word.append(ch)
        words.append("".join(word))
    return words


def language_matrix(seed: int) -> dict[str, dict[str, float]]:
    rng = random.Random(seed)
    raw = {}
    for a in ALPHABET:
        vals = [rng.uniform(0.1, 1.0) for _ in ALPHABET]
        raw[a] = dict(zip(ALPHABET, vals))
    return raw


def fit_bigram(words: list[str], smoothing: float = 0.25) -> dict[str, dict[str, float]]:
    symbols = ALPHABET + "|"
    counts = {a: Counter() for a in symbols}
    for word in words:
        seq = word + "|"
        for a, b in zip(seq, seq[1:]):
            counts[a][b] += 1
    model = {}
    for a in symbols:
        total = sum(counts[a].values()) + smoothing * len(symbols)
        model[a] = {b: (counts[a][b] + smoothing) / total for b in symbols}
    return model


def score_words(words: list[str], model: dict[str, dict[str, float]]) -> float:
    score = 0.0
    for word in words:
        seq = word + "|"
        for a, b in zip(seq, seq[1:]):
            score += __import__("math").log(model[a][b])
    return score


def encrypt(words: list[str], key: dict[str, dict[str, str]]) -> list[str]:
    out = []
    previous = ""
    for word in words:
        context = previous[-1] if previous else "^"
        out.append("".join(key[context][ch] for ch in word))
        previous = word
    return out


def decrypt(ciphertext: list[str], key: dict[str, dict[str, str]]) -> list[str]:
    out = []
    previous = ""
    for word in ciphertext:
        context = previous[-1] if previous else "^"
        inverse = {v: k for k, v in key[context].items()}
        out.append("".join(inverse[ch] for ch in word))
        previous = out[-1]
    return out


def all_keys():
    for choices in itertools.product(PERMS, repeat=len(CONTEXTS)):
        yield {
            context: dict(zip(ALPHABET, permutation))
            for context, permutation in zip(CONTEXTS, choices)
        }


def recover(ciphertext: list[str], model: dict[str, dict[str, float]]):
    best_score = float("-inf")
    best_plain = None
    best_key = None
    tested = 0
    for key in all_keys():
        plain = decrypt(ciphertext, key)
        score = score_words(plain, model)
        tested += 1
        if score > best_score:
            best_score, best_plain, best_key = score, plain, key
    return best_plain, best_score, best_key, tested


def rank_true_plaintext(ciphertext: list[str], model: dict[str, dict[str, float]], true_plain: list[str]) -> dict:
    """Diagnostic only: compare the hidden truth with every candidate score."""
    true_score = score_words(true_plain, model)
    scores = [score_words(decrypt(ciphertext, key), model) for key in all_keys()]
    better = sum(score > true_score + 1e-12 for score in scores)
    tied = sum(abs(score - true_score) <= 1e-12 for score in scores)
    return {
        "true_plaintext_rank": better + 1,
        "candidate_scores_tied_with_truth": tied,
        "true_plaintext_log_score": true_score,
        "best_minus_true_log_score": max(scores) - true_score,
    }

def run_seed(seed: int) -> dict:
    source = language_matrix(seed + 1000)
    train_rng = random.Random(seed + 2000)
    test_rng = random.Random(seed + 3000)
    train = sample_words(train_rng, 6000, source)
    holdout = sample_words(test_rng, 80, source)
    prior = fit_bigram(train)

    key_rng = random.Random(seed + 4000)
    key = {
        context: dict(zip(ALPHABET, key_rng.sample(list(ALPHABET), len(ALPHABET))))
        for context in CONTEXTS
    }
    ciphertext = encrypt(holdout, key)
    recovered, best_score, _, tested = recover(ciphertext, prior)
    truth_diagnostic = rank_true_plaintext(ciphertext, prior, holdout)

    wrong_prior = fit_bigram(sample_words(random.Random(seed + 9000), 6000, language_matrix(seed + 9000)))
    wrong_recovered, _, _, _ = recover(ciphertext, wrong_prior)
    return {
        "seed": seed,
        "key_search_candidates": tested,
        "holdout_words": len(holdout),
        "positive_prior_exact_word_accuracy": sum(a == b for a, b in zip(holdout, recovered)) / len(holdout),
        "positive_prior_character_accuracy": sum(a == b for x, y in zip(holdout, recovered) for a, b in zip(x, y)) / sum(map(len, holdout)),
        **truth_diagnostic,
        "wrong_prior_exact_word_accuracy": sum(a == b for a, b in zip(holdout, wrong_recovered)) / len(holdout),
        "plaintext_sample": holdout[:5],
        "recovered_sample": recovered[:5],
        "ciphertext_sample": ciphertext[:5],
        "best_log_score": best_score,
    }


def main():
    rows = [run_seed(seed) for seed in range(10)]
    report = {
        "experiment": "ciphertext_only_toy_recovery_with_independent_language_prior",
        "status": "synthetic_calibration_only",
        "alphabet": ALPHABET,
        "contexts": list(CONTEXTS),
        "permutations_per_context": len(PERMS),
        "total_keys_exhaustively_tested_per_seed": len(PERMS) ** len(CONTEXTS),
        "training_plaintext_words_per_seed": 6000,
        "holdout_ciphertext_words_per_seed": 80,
        "seeds": rows,
        "mean_positive_prior_exact_word_accuracy": sum(r["positive_prior_exact_word_accuracy"] for r in rows) / len(rows),
        "mean_positive_prior_character_accuracy": sum(r["positive_prior_character_accuracy"] for r in rows) / len(rows),
        "mean_wrong_prior_exact_word_accuracy": sum(r["wrong_prior_exact_word_accuracy"] for r in rows) / len(rows),
        "known_plaintext_used_in_key_search": False,
        "voynich_tested": False,
        "interpretation": (
            "Tests whether an independent language prior can identify a context-permutation key "
            "in a deliberately small synthetic setting. Success is necessary calibration, not "
            "evidence that Voynich uses this cipher. Failure means this search/prior is inadequate."
        ),
    }
    out = Path("results/ciphertext-only-toy-recovery")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
