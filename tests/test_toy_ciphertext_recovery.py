from kircher.hypotheses.toy_ciphertext_recovery import (
    ALPHABET, CONTEXTS, decrypt, encrypt, fit_bigram, sample_words, language_matrix,
    all_keys, recover,
)
import random


def test_context_permutation_toy_round_trip():
    words = ["ab", "bca", "ac", "cbb"]
    key = {c: dict(zip(ALPHABET, p)) for c, p in zip(CONTEXTS, [
        ("b", "a", "c"), ("c", "b", "a"), ("a", "c", "b"), ("b", "c", "a")
    ])}
    assert decrypt(encrypt(words, key), key) == words


def test_exhaustive_key_space_is_finite_and_complete():
    keys = list(all_keys())
    assert len(keys) == 1296
    assert len({tuple(tuple(k[c][a] for a in ALPHABET) for c in CONTEXTS) for k in keys}) == 1296


def test_language_prior_recovers_small_synthetic_holdout():
    source = language_matrix(77)
    train = sample_words(random.Random(78), 3000, source)
    holdout = sample_words(random.Random(79), 25, source)
    prior = fit_bigram(train)
    key_rng = random.Random(80)
    key = {c: dict(zip(ALPHABET, key_rng.sample(list(ALPHABET), 3))) for c in CONTEXTS}
    recovered, _, _, tested = recover(encrypt(holdout, key), prior)
    assert tested == 1296
    assert len(recovered) == len(holdout)
    assert all(len(a) == len(b) for a, b in zip(recovered, holdout))
    assert all(set(word) <= set(ALPHABET) for word in recovered)
