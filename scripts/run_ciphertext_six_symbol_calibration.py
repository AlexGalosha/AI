"""Larger-alphabet ciphertext-only recovery benchmark.

Six plaintext symbols and three context states (previous final symbol grouped
into three pairs). The full key space is (6!)^3; use multi-start coordinate
search over each context permutation, not exhaustive enumeration. Synthetic
calibration only; no Voynich data is used.
"""
from __future__ import annotations

import itertools
import json
import math
import random
from pathlib import Path
from collections import Counter

ALPHABET = "abcdef"
GROUPS = {"a": 0, "b": 0, "c": 1, "d": 1, "e": 2, "f": 2}
CONTEXTS = (0, 1, 2)
PERMS = tuple(itertools.permutations(ALPHABET))


def language_matrix(seed):
    rng = random.Random(seed)
    out = {}
    for a in ALPHABET:
        weights = [rng.uniform(.08, 1.0) for _ in ALPHABET]
        out[a] = dict(zip(ALPHABET, weights))
    return out


def sample_words(rng, n, matrix):
    words = []
    for _ in range(n):
        length = rng.randint(2, 5)
        ch = rng.choice(ALPHABET)
        word = [ch]
        for _ in range(length - 1):
            ch = rng.choices(list(ALPHABET), [matrix[word[-1]][x] for x in ALPHABET], k=1)[0]
            word.append(ch)
        words.append("".join(word))
    return words


def fit_bigram(words, smoothing=.25):
    symbols = ALPHABET + "|"
    counts = {a: Counter() for a in symbols}
    for word in words:
        for a, b in zip(word + "|", (word + "|")[1:]):
            counts[a][b] += 1
    model = {}
    for a in symbols:
        total = sum(counts[a].values()) + smoothing * len(symbols)
        model[a] = {b: (counts[a][b] + smoothing) / total for b in symbols}
    return model


def score(words, model):
    total = 0.0
    for word in words:
        seq = word + "|"
        for a, b in zip(seq, seq[1:]):
            total += math.log(model[a][b])
    return total


def encrypt(words, key):
    result, previous = [], ""
    for word in words:
        state = GROUPS[previous[-1]] if previous else 0
        result.append("".join(key[state][ch] for ch in word))
        previous = word
    return result


def decrypt(ciphertext, key):
    result, previous = [], ""
    for word in ciphertext:
        state = GROUPS[previous[-1]] if previous else 0
        inv = {v: k for k, v in key[state].items()}
        plain = "".join(inv[ch] for ch in word)
        result.append(plain)
        previous = plain
    return result


def random_key(rng):
    return [{c: p[i] for i, c in enumerate(ALPHABET)}
            for p in (rng.sample(list(ALPHABET), len(ALPHABET)) for _ in CONTEXTS)]


def recover(ciphertext, model, seed, restarts=24, sweeps=8):
    rng = random.Random(seed)
    best_score, best_plain, best_key = float("-inf"), None, None
    for restart in range(restarts):
        key = random_key(rng)
        current = score(decrypt(ciphertext, key), model)
        for _ in range(sweeps):
            changed = False
            for state in CONTEXTS:
                local_score, local_perm = current, tuple(key[state][c] for c in ALPHABET)
                for perm in PERMS:
                    key[state] = dict(zip(ALPHABET, perm))
                    candidate_score = score(decrypt(ciphertext, key), model)
                    if candidate_score > local_score + 1e-12:
                        local_score, local_perm = candidate_score, perm
                key[state] = dict(zip(ALPHABET, local_perm))
                changed |= local_score > current + 1e-12
                current = local_score
            if not changed:
                break
        plain = decrypt(ciphertext, key)
        final_score = score(plain, model)
        if final_score > best_score:
            best_score, best_plain, best_key = final_score, plain, key
    return best_plain, best_score, best_key


def run_trial(seed, prior_seed, wrong=False):
    source = language_matrix(seed + 810_000)
    prior_source = source if not wrong else language_matrix(prior_seed + 830_000)
    train = sample_words(random.Random(seed + 820_000), 6000, prior_source)
    holdout = sample_words(random.Random(seed + 840_000), 80, source)
    key = random_key(random.Random(seed + 850_000))
    ciphertext = encrypt(holdout, key)
    model = fit_bigram(train)
    recovered, best_score, _ = recover(ciphertext, model, seed + prior_seed + 860_000)
    exact = sum(a == b for a, b in zip(holdout, recovered)) / len(holdout)
    chars = sum(a == b for x, y in zip(holdout, recovered) for a, b in zip(x, y))
    total = sum(map(len, holdout))
    return {
        "seed": seed, "prior_seed": prior_seed, "matched_prior": not wrong,
        "exact_word_accuracy": exact, "character_accuracy": chars / total,
        "true_plaintext_score": score(holdout, model),
        "recovered_score": best_score,
        "best_minus_true_score": best_score - score(holdout, model),
        "recovered_is_exact": recovered == holdout,
    }


def main():
    # 8 matched and 8 mismatched independent trials; distinct source/key seeds.
    positive = [run_trial(s, s + 100, False) for s in range(8)]
    negative = [run_trial(s + 100, s + 900, True) for s in range(8)]
    report = {
        "experiment": "six_symbol_three_context_coordinate_recovery",
        "status": "synthetic_calibration_only",
        "alphabet": ALPHABET,
        "context_states": 3,
        "permutations_per_context": math.factorial(len(ALPHABET)),
        "full_key_space": math.factorial(len(ALPHABET)) ** len(CONTEXTS),
        "search": "multi-start coordinate ascent; 24 random restarts; up to 8 sweeps; 720 permutations per state per sweep",
        "training_words": 6000, "holdout_words": 80,
        "positive_trials": positive, "negative_trials": negative,
        "positive_mean_exact_word_accuracy": sum(x["exact_word_accuracy"] for x in positive) / len(positive),
        "positive_mean_character_accuracy": sum(x["character_accuracy"] for x in positive) / len(positive),
        "negative_mean_exact_word_accuracy": sum(x["exact_word_accuracy"] for x in negative) / len(negative),
        "negative_mean_character_accuracy": sum(x["character_accuracy"] for x in negative) / len(negative),
        "positive_exact_trial_rate": sum(x["recovered_is_exact"] for x in positive) / len(positive),
        "negative_exact_trial_rate": sum(x["recovered_is_exact"] for x in negative) / len(negative),
        "known_plaintext_used_in_search": False, "voynich_tested": False,
        "interpretation": "A larger synthetic calibration with a heuristic key search. Success is not evidence that Voynich uses this cipher; failure may reflect search difficulty as well as model mismatch."
    }
    out = Path("results/ciphertext-six-symbol-calibration")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
