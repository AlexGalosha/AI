from kircher.hypotheses.word_transposition import (
    ContextWordPermutationCipher,
    LearnedContextWordPermutation,
    WordPermutationConfig,
)


def test_round_trip_preserves_repeated_glyphs_and_multiset():
    cipher = ContextWordPermutationCipher("word-order-key")
    plain = [
        [("a", "b", "a", "c"), ("x", "y", "x")],
        [("m", "n", "m", "o"), ("q", "r", "q")],
    ]
    encrypted = cipher.encrypt(plain)
    assert cipher.decrypt(encrypted) == plain
    for p_line, c_line in zip(plain, encrypted):
        for p_word, c_word in zip(p_line, c_line):
            assert sorted(p_word) == sorted(c_word)


def test_previous_line_context_changes_ciphertext():
    with_line = ContextWordPermutationCipher("same-key", WordPermutationConfig(True))
    without_line = ContextWordPermutationCipher("same-key", WordPermutationConfig(False))
    plain = [[("seed",)], [("prev",), ("a", "b", "c", "d", "e")]]
    assert with_line.encrypt(plain)[1][1] != without_line.encrypt(plain)[1][1]


def test_known_plaintext_learns_position_permutation_on_holdout():
    cipher = ContextWordPermutationCipher("learn-this-key")
    words = [
        ("a", "b", "c", "d", "e"),
        ("b", "c", "d", "e", "a"),
        ("c", "d", "e", "a", "b"),
        ("d", "e", "a", "b", "c"),
        ("e", "a", "b", "c", "d"),
    ]
    plaintext = []
    for word in words:
        plaintext.append([("seed",)])
        plaintext.append([("prev",), word])
    ciphertext = cipher.encrypt(plaintext)
    learner = LearnedContextWordPermutation().fit(plaintext, ciphertext)

    holdout = [[("seed",)], [("prev",), ("e", "d", "c", "b", "a")]]
    assert learner.decrypt(cipher.encrypt(holdout)) == holdout
    assert learner.manifest()["ciphertext_only_key_recovery"] is False


def test_ambiguous_training_is_rejected():
    cipher = ContextWordPermutationCipher("ambiguous")
    plaintext = [[("seed",)], [("prev",), ("a", "a", "a")]]
    ciphertext = cipher.encrypt(plaintext)
    try:
        LearnedContextWordPermutation().fit(plaintext, ciphertext)
    except ValueError as exc:
        assert "нужна ровно одна" in str(exc)
    else:
        raise AssertionError("Неоднозначная перестановка должна быть отвергнута")
