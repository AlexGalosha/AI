"""Synthetic known-plaintext calibration for context-dependent word transposition."""
from __future__ import annotations

import json
import random
from pathlib import Path

from kircher.hypotheses.word_transposition import (
    ContextWordPermutationCipher,
    LearnedContextWordPermutation,
)


def main() -> None:
    alphabet = ("a", "b", "c", "d", "e")
    train_words = [
        ("a", "b", "c", "d", "e"),
        ("b", "c", "d", "e", "a"),
        ("c", "d", "e", "a", "b"),
        ("d", "e", "a", "b", "c"),
        ("e", "a", "b", "c", "d"),
    ]
    rng = random.Random(20270102)
    holdout_words = [tuple(rng.sample(alphabet, len(alphabet))) for _ in range(500)]

    # Alternating the same preceding word creates repeated identical contexts.
    train_line = []
    for word in train_words:
        train_line.extend([("prev",), word])
    holdout_line = []
    for word in holdout_words:
        holdout_line.extend([("prev",), word])

    cipher = ContextWordPermutationCipher("synthetic-transposition-key")
    encrypted_train = cipher.encrypt([train_line])
    encrypted_holdout = cipher.encrypt([holdout_line])

    learner = LearnedContextWordPermutation().fit([train_line], encrypted_train)
    recovered = learner.decrypt(encrypted_holdout)[0]
    recovered_targets = recovered[1::2]
    exact = sum(a == b for a, b in zip(recovered_targets, holdout_words))

    # Context-negative control: use a different preceding word before each
    # target. No matching learned context should exist.
    wrong_context_line = []
    for i, word in enumerate(holdout_words[:5]):
        wrong_context_line.extend([(f"other{i}",), word])
    wrong_context_ciphertext = cipher.encrypt([wrong_context_line])
    try:
        learner.decrypt(wrong_context_ciphertext)
        wrong_context_refused = False
    except ValueError:
        wrong_context_refused = True

    report = {
        "experiment": "synthetic_context_word_transposition_known_plaintext",
        "status": "calibration_only",
        "training_target_words": len(train_words),
        "holdout_target_words": len(holdout_words),
        "holdout_exact_word_accuracy": exact / len(holdout_words),
        "holdout_exact_words": exact,
        "context_negative_control_refused": wrong_context_refused,
        "learned": learner.manifest(),
        "per_word_glyph_multiset_preserved": all(
            sorted(p) == sorted(c)
            for p, c in zip(holdout_words, encrypted_holdout[0][1::2])
        ),
        "ciphertext_only_key_recovery": False,
        "voynich_tested": False,
        "interpretation": (
            "Validates within-word position-permutation learning from aligned known plaintext. "
            "Does not recover a key from ciphertext alone or establish the Voynich mechanism."
        ),
    }
    out = Path("results/word-transposition-calibration")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
