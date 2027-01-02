# H78 — Visual glyph-to-manuscript comparison: first atlas and method

**Branch:** `experiment/blind-reader-v1`  
**Status:** exploratory baseline; no decipherment claims.

## Research question

Which Voynich glyphs have plausible visual counterparts in dated Latin-alphabet manuscripts of the 15th century, when the comparison starts from the actual handwritten shapes rather than EVA strings?

## Method fixed for this phase

1. Treat EVA only as an index to locate occurrences in the transcription. Never infer sounds from EVA letters.
2. Compare the photographed Voynich glyph itself with photographed manuscript letterforms, ligatures, abbreviations, and numerals.
3. Record shape features separately: stroke count/order where visible, loop shape, angle, ascender/descender, crossbar, terminal/foot, ligature to neighbors, and position in word.
4. Require repeated examples from more than one Voynich occurrence and more than one dated manuscript witness before proposing a mapping.
5. Keep competing readings open. A visual resemblance is a candidate, not a reading.
6. Do not privilege common simple forms (round o, open c, short i) without distinctive features; prioritize rare/complex forms and allographs.

## Primary visual comparators identified

### A. St Gallen late Gothic cursive alphabet, 1438

The University of Zurich's palaeography teaching resource reproduces a model alphabet from a Middle High German manuscript written at St Gallen in 1438. It shows a–z, plus ligatures including `ck`, `ch`, `sch`, `sp`, `pf`, `tz`, `ng`, and abbreviation conventions such as nasal strokes and contractions.

Use: dated control for late Gothic cursive letterforms, ligatures, and abbreviations.  
Caution: this is one regional script sample, not a universal alphabet for the Voynich.

Source: https://histadfontes03.uzh.ch/ressourcen/schriften-lesen/musteralphabete  
Image: https://histadfontes03.uzh.ch/media/files/5_Ressourcen/musteralphabete/_Musteralphabet_GK_1438_sw_text.png

### B. Huntington Library HM 58316, Italy, early 15th century / after 1445

Lisa Fagin Davis identifies HM 58316 as a useful contextual analogue because some Voynich letterforms are somewhat analogous to forms in this early-15th-century Italian humanistic manuscript. The comparison is suggestive only; it does not establish origin or decipherment.

A manuscript catalogue description identifies it as an Italian portolano, written in humanistic script, with a date after 1445.

Sources:
- https://ceur-ws.org/Vol-3313/keynote2.pdf
- https://www.manuscripts.org.uk/PDFs/Huntington.pdf#page=57

### C. 15th-century medical/alchemical comparators in Yale/Beinecke study

Painter and Bowern's comparative study includes relevant manuscripts:
- Mellon MS 9, 1440, German Gothic cursive, medical/alchemical, German/Latin/Arabic/Czech/Polish, Central Europe (possibly Prague).
- Mellon MS 15, 1475, German Gothic cursive, medical/alchemical, Latin/Middle High German.
- Beinecke MS 76, 1450–1476, Italian humanistic bookhand, medical/alchemical.
- Beinecke MS 632, 1400–1500, Italian southern Gothic and humanistic cursive, medical/alchemical.
- Beinecke MS 1059, 1355–1365, Italian Gothic cursive currens, astrological.

These are especially valuable because they are close in date and include medical/alchemical material.

Source: https://ceur-ws.org/Vol-3313/paper11.pdf, Table 1.

## What prior palaeography contributes

### Lisa Fagin Davis, “Voynich Paleography” (2022)

The study says the common simple symbols [o], [e], and [i] do not show easily identifiable differences between samples, while rarer glyphs are generally more distinctive. It gives a concrete feature-based analysis of:
- the one-loop/two-leg gallows glyph (EVA [k]): feet, vertical angle, stroke count, crossbar curvature, loop size/shape;
- the final [n] glyph: initial minim angle and final flourish shape/endpoint;
- the one-leg/one-loop gallows glyph (EVA [f]): ascender, loop angle, crossbar formation.

It reports five scribal hands. This is a valuable method and tells us which features to compare, but its main result is scribal attribution, not an alphabetic decipherment.

Source: https://ceur-ws.org/Vol-3313/keynote2.pdf

### Painter & Bowern, “Examining the history of Voynich glyphs using phylogenetic methods” (2022)

They coded ten Voynich shapes against 52 manuscripts and used 110 palaeographic features. Their study explicitly treats EVA as a transcription aid, not a claim about what the glyphs represent. The Voynich glyphs did not clearly cluster within one historical script tradition. Their Latin-only sample also could not test the more distinctive gallows and composite bench-gallows shapes.

This means a single global claim such as “the Voynich is just ordinary Gothic cursive” is not supported. It does not rule out individual glyphs, ligatures, abbreviations, or mixed-source correspondences.

Source: https://ceur-ws.org/Vol-3313/paper11.pdf

## Initial priority list for the atlas

| Priority | Voynich visual class (EVA only as locator) | Why inspect | What must be compared |
|---|---|---|---|
| 1 | gallows forms (f/k/p/t families) | rare, structurally complex, likely high discriminative value | loop, stem, crossbar, pen lifts, feet, ligature with bench |
| 2 | final flourish glyph (often indexed as n) | Davis finds endpoint and angle strongly hand-specific | minim angle, loop path, endpoint, connection to preceding minims |
| 3 | bench forms and bench-gallows compounds (ch/sh/ckh etc.) | may encode ligatures or abbreviations rather than single letters | number of strokes, upper arc, joins, possible digraph analogues |
| 4 | numeral-like forms (2/4/8/9 families) | may correspond to numerals, letter allographs, or conventional signs | stroke sequence, open/closed counters, orientation, medieval numeral variants |
| 5 | a/c/o/i/m/n-like simple forms | possible direct Latin-like matches, but low distinctiveness | exact ductus and joining behavior, not outline alone |

## First-pass conclusions

1. The visual-comparison route is methodologically legitimate and has already been used by trained palaeographers; it should be done from images, not EVA phonetic assumptions.
2. A 1438 St Gallen alphabet gives a dated German cursive comparator with explicit ligature and abbreviation examples.
3. HM 58316 provides an early-15th-century Italian humanistic comparator.
4. Medical/alchemical manuscripts Mellon MS 9 (1440) and Mellon MS 15 (1475) are high-priority witnesses because of their subject matter and script.
5. No letter-value mapping is established yet. The first output is a comparator set and feature protocol, not a decipherment.

## Next experiment

Build a glyph-by-glyph visual sheet for the highest-information Voynich forms (first gallows k/f, final n-flourish, and bench-gallows compounds), each with:
- 8–20 Voynich examples across multiple folios/hands;
- 8–20 dated manuscript comparators from at least two script traditions;
- feature annotations and explicit negative matches;
- separate confidence scores for shape resemblance, ductus resemblance, and contextual plausibility.

Do not turn any resemblance into a phonetic value until independent word-level evidence exists.
