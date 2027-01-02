# Voynich Writer — scaffold v0

This is a research instrument, not a decipherment claim.

## Two deliberately separate modes

### Structural mode — `VoynichWriter`

- Fits on caller-supplied training loci; the caller must keep holdout folios out.
- Samples complete, attested EVA word forms.
- Samples line length from the training distribution.
- Optionally conditions internal words on the previous word's final glyph.
- Uses a seeded RNG for reproducibility.
- Does not invent new words, translations, or semantic labels.

The previous-word context is exploratory. Its predictive value does not establish
a language, cipher, or the user's full permutation hypothesis. In particular,
the position-stratified permutation experiment is still pending.

### Hypothesis mode — `HypothesisWriter`

- Accepts explicit root-label and ending-label to EVA-glyph mappings.
- Renders supplied gloss sequences into EVA strings.
- Has no built-in dictionary and never silently fills missing meanings.
- Unknown labels raise an error.

## Minimal use

```python
from voynich.ivtff import load_ivtff
from kircher.writer import VoynichWriter

loci = load_ivtff("data/ZL3b-n.txt")
# IMPORTANT: pass training folios only, never the holdout folios.
writer = VoynichWriter().fit(train_loci)
print(writer.generate_page(n_lines=8, seed=42))
print(writer.manifest())
```

## Next milestones

1. Validate Writer output against held-out structural statistics.
2. Add controls: unigram, previous-word context, and position-aware sampling.
3. Add a glyph-level novel-form model only after calibrated held-out evaluation.
4. Connect the hypothesis lexicon only after mappings are frozen and independently
   tested on unseen folios.

Generated text is synthetic EVA-like material, not a translation of the manuscript.


## Glyph-sequence mode — `GlyphSequenceWriter`

The next experimental layer generates word forms from glyph transitions rather
than selecting complete attested words:

- initial glyph is conditioned on the previous word's final glyph;
- internal glyphs follow a first-order transition model;
- word length is sampled from the training distribution;
- all parameters are fitted on training folios only;
- generated words may be novel combinations of attested glyphs.

This is still a simple statistical baseline. It does not implement the proposed
global permutation mechanism, and it does not assign meanings.

## Held-out diagnostic

Run `python scripts/run_writer_glyph_experiment.py` to fit Writer and Reader
on the training folios, generate a synthetic corpus matching the number of
held-out lines, and compare:
- Reader coverage on real holdout vs synthetic Writer output;
- glyph and word-length distributions (total variation distance);
- generated token novelty relative to the training vocabulary.

Because Writer and Reader share training data, this is a pipeline and
surface-statistics diagnostic only. It is not independent semantic validation.
