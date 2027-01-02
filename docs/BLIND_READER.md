# Blind Reader v1

Exploratory morphology probe; not a decipherment.

- Uses the repository IVTFF parser and EVA glyph segmentation.
- Learns recurring final glyph n-grams from training folios only.
- Requires minimum occurrence and distinct-stem support.
- Abstains when no supported suffix is present.
- Assigns no semantic meanings or etymologies.

The deterministic split groups whole folios by joint $I (section) and $L
(Currier) labels, orders each stratum by SHA-256, and holds out approximately
20%. Singleton strata stay in training. f83v and f84v are excluded from holdout.

Run tests with: pytest -q

A corpus-level run requires data/raw/ZL3b-n.txt. Coverage is not accuracy.
A semantic blind test requires an independently fixed lexicon and external
scoring; this module does not claim that.
