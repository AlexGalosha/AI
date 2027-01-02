# H80 — What comparative palaeography actually establishes, and the next glyph-level targets

**Branch:** `experiment/blind-reader-v1`  
**Status:** literature audit plus target selection; no decipherment or glyph values assigned.

## 1. New primary comparative study

Painter & Bowern, “Examining the history of Voynich glyphs using phylogenetic methods” (International Conference on the Voynich Manuscript, 2022), compared five Voynich hands with 52 Latin-script manuscripts dated c.700–1500 from Yale collections.

The authors coded ten Latin-/numeral-like Voynich forms against manuscript hands using 110 palaeographic features. The features include:
- ligatures to preceding/following glyphs;
- head/foot serifs;
- open/closed counters and angularity;
- ascenders/descenders;
- number and slant of minims;
- crossbars, hooks, loops, and terminal flourishes;
- relative compression and size.

The paper explicitly says EVA is a transliteration for machine readability, not a claim about the actual letter values. The study is shape-only and makes no form-sound or plaintext mapping.

Primary source: https://ceur-ws.org/Vol-3313/paper11.pdf (sections 2.1–2.2, 3.1–3.2).

## 2. Results that matter for our search

The authors report:
- Voynich hands do not clearly cluster within one known script tradition.
- In shape features alone, Voynich glyphs are closest to Beneventan minuscule.
- The apparent grouping with Uncial is largely an artefact of shared absences (few serifs and relatively few ligatures), not a direct overall shape match.
- Voynich forms m and n cluster relatively closely with Uncial variants.
- Voynich i is distinct from all other scripts in their sample.
- The study could not investigate the most distinctive gallows forms or bench-plus-gallows combinations because it restricted comparison to Latin-alphabet-like forms.
- The study's own authors caution that their sample and feature set do not establish origin or reading.

These findings are useful constraints, not a decoding key.

## 3. Important complement: Davis's direct glyph morphology

Lisa Fagin Davis's 2022 paleography paper provides a different kind of evidence: close inspection of individual glyph construction across Voynich hands.

For the gallows-like k-form she distinguishes:
- one vs two pen strokes;
- straight vs bowed crossbar;
- loop size and shape;
- angle of the ascending strokes;
- feet at the base of verticals.

For the final n-form, the shape and endpoint of the terminal flourish vary systematically by scribe. This is a strong reminder that a glyph's allograph and ductus matter; a generic silhouette match is insufficient.

Primary source: https://ceur-ws.org/Vol-3313/keynote2.pdf (sections 2–3).

## 4. Corrected search priorities

| Priority | Visible Voynich form/class | Reason | What must be compared |
|---|---|---|---|
| 1 | final n-like form and its variants | Davis finds a highly diagnostic terminal flourish; Painter & Bowern find m/n close to Uncial variants | pen lift, turn direction, endpoint, height, closure, preceding minim |
| 2 | i-like minim | Painter & Bowern find it distinct from every script in their sample | stroke direction, entry/exit, slant, spacing, whether it is a separate minim or part of a ligature |
| 3 | m-like multi-minim form | Painter & Bowern find an Uncial affinity | number of minims, shoulder, final swash, ligature behaviour |
| 4 | gallows and bench-plus-gallows compounds | excluded from Painter & Bowern's Latin-letter comparison; Davis has detailed ductus data | compare against real 15th-c ligatures, ornamental forms, cipher signs; don't assume a Latin letter |
| 5 | c/a/o-like common forms | widespread and therefore weakly diagnostic | only useful when ductus and positional allographs are distinctive |

## 5. Historical comparator set to use

The Painter & Bowern study provides a controlled manuscript sample, including:
- Yale Beinecke MS 936, 1385, German Gothic cursive;
- Yale Mellon MS 9, 1440, German Gothic cursive, medical/alchemical;
- Yale Mellon MS 15, 1475, German Gothic cursive, Latin/MHG medical/alchemical;
- Yale Beinecke MS 76, 1450–1476, Italian humanistic bookhand, medical/alchemical;
- Yale Mellon MS 21, 1490, Italian humanist cursive, Latin/Italian medical/alchemical;
- Yale Takamiya MS 59, c.1450, English Gothic cursive bookhand, medical/alchemical.

The table and catalogue links are in the primary paper, section 2.1. The best next comparisons are the closest dated medical/alchemical witnesses, not generic alphabet charts alone.

## 6. Cipher and ornament comparison remains separate

A separate historical class must be checked for forms that do not behave like ordinary letters:
- BnF NAL 635, Giovanni Fontana, c.1420–1440, an artificial substitution cipher using straight lines and circles; manuscript catalogue and IIIF manifest: https://gallica.bnf.fr/ark:/12148/btv1b100331057 and https://gallica.bnf.fr/iiif/ark:/12148/btv1b100331057/manifest.json.
- Parma 1379, Venice 1411, Urbino 1440 cipher examples, and the later Tranchedino collection (keys dated 1450–1496), as historical comparators.
- Cappelli plate IV's 1172 charter is an out-of-period ornamental/ligature control, not a 15th-century alphabet witness.

No exact Voynich-to-cipher glyph match has been established. The Fontana cipher's straight-line/circle inventory is not to be conflated with alphabetic handwriting.

## 7. Decision and next experiment

The most informative immediate target is not a generic a/c/o. It is the final n-like form and the i-like minim:
1. sample multiple actual Voynich instances from different folios and scribal hands;
2. sample corresponding n/i/m forms from Mellon MS 9 (1440), Beinecke MS 76 (1450–1476), and HM 58316;
3. compare stroke order/ductus only where the image resolution permits;
4. record both positive and negative matches;
5. do not transfer a letter value to EVA strings until the visible sign-to-letter hypothesis is independently stable.

**Current conclusion:** historical palaeography offers constraints and candidate analogues, but no complete alphabetic key. The 2022 study already did a broad 110-feature comparison of simple letter-like forms; our useful new work must go deeper into individual ductus, omitted complex forms, and actual manuscript image witnesses rather than repeat a broad clustering exercise.
