# Conservative reader v0

The first reader is deliberately narrower than the project's translation draft.
It is a structural parser for the current root/ending proposal, not a translator.

## Run

From the repository root:

```bash
python -m pytest tests/test_reader.py -q
```

## Output contract

For every input token the reader returns:
- `parsed` with every licensed segmentation, if at least one exists;
- `unresolved` with an empty analysis list otherwise.

It does not assign lexical meanings, infer botanical identities, or force an
analysis. Tokens with multiple licensed segmentations remain ambiguous.
Corpus evaluation reports coverage and ambiguity, not translation accuracy.

## Inventory provenance and limitations

The root and ending inventories are copied from the current project protocol.
They are therefore hypotheses under test, not independently discovered facts.
This first version intentionally does not import the generator's learned
non-morphological vocabulary, genre-specific distributions, or page-level
word pools. In particular, it does not treat `daiin` or `dal` as measures.

The current ending inventory is permissive and partly overlapping. That is
intentional for diagnostic enumeration, but means raw coverage is not a score
of decipherment. A later evaluation must freeze an inventory on training
folios, score held-out folios without modification, and compare against
frequency and character-sequence baselines. Semantic claims require a separate,
blinded annotation protocol.

## Not yet validated

The code has been committed to a feature branch, but tests have not been
executed in this environment. No corpus-level score or held-out result is
claimed.
