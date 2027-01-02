from kircher.hypotheses.context_permutation import (
    CipherConfig,
    ContextPermutationCipher,
)


def sample():
    return [
        ["the", "herb", "is", "green"],
        ["water", "and", "heat"],
        ["the", "mixture", "is", "ready"],
    ]


def test_round_trip_previous_word_context():
    cipher = ContextPermutationCipher("synthetic-test-key")
    plain = sample()
    assert cipher.decrypt(cipher.encrypt(plain)) == plain


def test_round_trip_with_previous_line_context():
    config = CipherConfig(include_previous_line=True)
    cipher = ContextPermutationCipher("another-test-key", config)
    plain = sample()
    assert cipher.decrypt(cipher.encrypt(plain)) == plain


def test_repeated_symbols_are_preserved():
    cipher = ContextPermutationCipher("repeat-key")
    plain = [["letter", "coffee", "bookkeeper"]]
    encrypted = cipher.encrypt(plain)
    assert cipher.decrypt(encrypted) == plain


def test_same_inventory_used_in_all_contexts():
    cipher = ContextPermutationCipher("inventory-key")
    encrypted = cipher.encrypt(sample())
    used = {glyph for line in encrypted for word in line for glyph in word}
    assert used <= set(cipher.config.cipher_alphabet)
    assert len(cipher.config.cipher_alphabet) == len(cipher.config.plaintext_alphabet)


def test_unknown_plaintext_symbol_rejected():
    cipher = ContextPermutationCipher("bad-symbol-key")
    try:
        cipher.encrypt([["hello!"]])
    except ValueError as exc:
        assert "вне исходного алфавита" in str(exc)
    else:
        raise AssertionError("Ожидалась ошибка для символа вне алфавита")


def test_manifest_does_not_claim_voynich_decryption():
    manifest = ContextPermutationCipher("manifest-key").manifest()
    assert manifest["voynich_key_recovered"] is False
    assert manifest["semantic_decipherment"] is False
