# Ciphertext-only toy recovery with a language prior

This experiment addresses the identifiability problem exposed by
`test_ciphertext_only_identifiability.py`.

## Question

Can a plaintext language prior, learned from independent plaintext material,
select the correct context-specific permutation key from ciphertext alone?

## Controlled setup

- Three-symbol plaintext and ciphertext alphabets.
- Four contexts: start-of-sequence and previous plaintext final symbol.
- One bijective substitution per context, applied to every character in a word.
- Exhaustive search over all `(3!)^4 = 1,296` possible keys.
- Character bigram prior trained on 6,000 independent synthetic plaintext words.
- 80 held-out plaintext words are encrypted; their plaintext is not supplied to key search.
- Ten independent seeds; a mismatched-language prior is a negative control.

## Interpretation limits

This is intentionally a small identifiability/calibration benchmark. It tests
whether an independent language prior can break a key/plaintext ambiguity in
this toy family. It does not show that the Voynich manuscript uses this cipher,
does not recover a Voynich key, and does not establish that the real plaintext
is English, Latin, or any other language.

A positive result only licenses scaling the method to more realistic synthetic
languages and larger alphabets. A negative result means the current search or
prior is insufficient; it must not be rescued by tuning on Voynich holdout.
