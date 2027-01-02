"""Demonstrate non-identifiability of unconstrained context permutations.

The test constructs two different plaintexts and two valid families of
context-specific bijections that produce the same ciphertext.
"""
from __future__ import annotations


def apply_context_maps(words: list[str], maps: dict[str, dict[str, str]]) -> list[str]:
    out = []
    previous_word = ""
    for word in words:
        context = previous_word[-1] if previous_word else "^"
        mapping = maps[context]
        out.append("".join(mapping[ch] for ch in word))
        previous_word = word
    return out


def complete_bijection(partial: dict[str, str]) -> dict[str, str]:
    source = ("a", "b", "c", "d")
    target = ("w", "x", "y", "z")
    remaining_source = [s for s in source if s not in partial]
    remaining_target = [t for t in target if t not in partial.values()]
    return {**partial, **dict(zip(remaining_source, remaining_target))}


def test_distinct_plaintexts_can_produce_identical_ciphertext():
    plaintext_a = ["aba", "aba"]
    plaintext_b = ["cdc", "cdc"]

    map_a = complete_bijection({"a": "x", "b": "y"})
    map_b = complete_bijection({"c": "x", "d": "y"})

    ciphertext_a = apply_context_maps(
        plaintext_a,
        {"^": map_a, "a": map_a},
    )
    ciphertext_b = apply_context_maps(
        plaintext_b,
        {"^": map_b, "c": map_b},
    )

    assert plaintext_a != plaintext_b
    assert ciphertext_a == ["xyx", "xyx"]
    assert ciphertext_b == ciphertext_a
    for mapping in (map_a, map_b):
        assert len(mapping) == 4
        assert len(set(mapping.values())) == 4


def test_counterexample_uses_one_shared_alphabet_and_repetition():
    # Both plaintexts use the same declared four-symbol alphabet; repeated
    # symbols are retained, and each context map is a full bijection.
    alphabet = set("abcd")
    for words in (["aba", "aba"], ["cdc", "cdc"]):
        assert set("".join(words)) <= alphabet
        assert len("".join(words)) > len(set("".join(words)))
