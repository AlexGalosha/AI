"""Synthetic known-plaintext calibration for context-dependent permutations.

This does not attempt ciphertext-only recovery or decrypt Voynich.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from kircher.hypotheses.context_permutation import (
    CipherConfig,
    ContextPermutationCipher,
    LearnedContextPermutation,
)


def make_words(seed: int, n: int, alphabet: tuple[str, ...]) -> list[str]:
    rng = random.Random(seed)
    return [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(2, 8)))
        for _ in range(n)
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="results/context-permutation-calibration")
    args = parser.parse_args()

    plain_alphabet = ("a", "b", "c", "d")
    cipher_alphabet = ("w", "x", "y", "z")
    config = CipherConfig(plain_alphabet, cipher_alphabet)

    # Cover all four previous-word states plus line-start state, and expose
    # every plaintext symbol under every state so the learned maps are complete.
    train_words = ["bcda", "cdab", "dabc", "abcd", "bcda"]
    train = [train_words]
    holdout = [make_words(20270102, 500, plain_alphabet)]

    true_cipher = ContextPermutationCipher("true-synthetic-key", config)
    train_ciphertext = true_cipher.encrypt(train)
    holdout_ciphertext = true_cipher.encrypt(holdout)

    learner = LearnedContextPermutation(config).fit(train, train_ciphertext)
    recovered = learner.decrypt(holdout_ciphertext)
    correct = sum(
        a == b
        for line_a, line_b in zip(recovered, holdout)
        for a, b in zip(line_a, line_b)
    )
    total = sum(map(len, holdout))

    # Negative control: learn a different context key, then try to decode
    # ciphertext produced with the true key.
    wrong_cipher = ContextPermutationCipher("wrong-synthetic-key", config)
    wrong_learner = LearnedContextPermutation(config).fit(train, wrong_cipher.encrypt(train))
    wrong_recovered = wrong_learner.decrypt(holdout_ciphertext)
    wrong_correct = sum(
        a == b
        for line_a, line_b in zip(wrong_recovered, holdout)
        for a, b in zip(line_a, line_b)
    )

    report = {
        "experiment": "synthetic_known_plaintext_context_permutation",
        "status": "calibration_only",
        "alphabet_size": len(plain_alphabet),
        "training_words": sum(map(len, train)),
        "holdout_words": total,
        "positive_control_exact_word_accuracy": correct / total if total else 0.0,
        "positive_control_exact_words": correct,
        "negative_control_wrong_key_exact_word_accuracy": wrong_correct / total if total else 0.0,
        "negative_control_wrong_key_exact_words": wrong_correct,
        "learned": learner.manifest(),
        "ciphertext_only_key_recovery": False,
        "voynich_tested": False,
        "interpretation": (
            "A positive result validates recovery from aligned known-plaintext pairs only. "
            "It does not establish that the Voynich manuscript uses this mechanism."
        ),
    }
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
