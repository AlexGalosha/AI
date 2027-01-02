# Ciphertext-only identifiability: mandatory checkpoint

## Why the existing calibration is not key recovery

`ContextPermutationCipher` can decrypt when its key is supplied. `LearnedContextPermutation` learns context maps from aligned plaintext/ciphertext pairs. Both are useful implementation checks, but neither solves ciphertext-only cryptanalysis.

For an arbitrary family of context-specific bijections, the ciphertext alone does not determine the plaintext. A simple counterexample is enough:

- plaintext A: `aba aba`
- plaintext B: `cdc cdc`
- ciphertext for both: `xyx xyx`

For A, choose a bijection in the start context and the `a` context that maps `a -> x`, `b -> y`. For B, choose bijections in the start context and the `c` context that map `c -> x`, `d -> y`. Complete each partial map to a bijection over the same four-symbol alphabets. Both plaintexts obey a shared alphabet, allow repetition, and use context-dependent bijections. The observed ciphertext is identical.

This is not a weakness in a particular implementation. It is an identifiability problem: without constraints on the key family, a language prior, known plaintext, or other independent evidence, there is no unique inverse.

## What must be fixed before attempting Voynich recovery

A ciphertext-only solver must state, before seeing its Voynich result:

1. **Transformation family:** e.g. one global bijection, per-context arbitrary bijections, context-dependent Caesar shifts, or a compact keyed permutation family. These are different hypotheses.
2. **State definition:** exact previous-word and previous-line state, including line starts, page starts, and reset behavior.
3. **Language prior:** a frozen source-language model or a deliberately synthetic language model. It must not be fitted to holdout plaintext.
4. **Search objective:** a reproducible score, optimization algorithm, stopping rule, and multiple-restart policy.
5. **Controls:** wrong keys, shuffled contexts, no-context substitution, random text, and unrelated synthetic languages.
6. **Document holdout:** learn parameters on complete training documents and report exact character/word recovery on untouched documents.

## Required benchmark sequence

Before using the Voynich corpus:

- Generate multiple synthetic plaintext corpora from a declared grammar.
- Encrypt with several independently sampled keys from the proposed compact family.
- Give the solver ciphertext only; do not pass the plaintext or key into its fitting interface.
- Split by whole synthetic documents.
- Require the solver to recover the held-out plaintext, not merely achieve a high language-model score.
- Verify that negative controls do not recover it.
- Repeat over multiple seeds and report failures as well as successes.

A solver that cannot recover known synthetic holdouts is **uninformative** on Voynich. A solver that succeeds only on a compact toy family establishes recovery for that family, not that Voynich uses it.

## Current status

- Round-trip with a supplied key: implemented.
- Learning mappings from aligned known plaintext: implemented.
- Ciphertext-only key recovery: **not implemented**.
- Voynich decryption under this family: **not attempted**.

Do not describe the current calibration as a decipherment or as evidence that the manuscript uses context permutations.
