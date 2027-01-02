# H81 — Direct visual control: St Gallen 1438 late-Gothic cursive alphabet

**Branch:** `experiment/blind-reader-v1`  
**Status:** direct inspection of a dated historical alphabet chart; preliminary shape comparison only. No decipherment values assigned.

## 1. Primary historical witness inspected

University of Zurich, Ad fontes, “Musteralphabete”: **Musteralphabet der Spätgotischen Kursive (Mittelhochdeutsch, St. Gallen, 1438)**.

The chart is explicitly identified by the institution as a late-Gothic cursive alphabet from St. Gallen, 1438. It displays handwritten lowercase a–z and separately labelled combinations/ligatures:
- `ck`, `ch`, `sch`, `sp`, `pf`, `tz`, `ng`;
- `ß` and long-s combination;
- terminal abbreviations;
- nasal strokes used for doubling or adding m/n;
- `-er-/-re-` abbreviation, including `ger-/ver-`.

Image source:
https://histadfontes03.uzh.ch/media/files/5_Ressourcen/musteralphabete/_Musteralphabet_GK_1438_sw_text.png

Institutional page:
https://www.adfontes.uzh.ch/en/ressourcen/schriften-lesen/musteralphabete

This is a valuable direct, dated comparator, not a generic modern font chart.

## 2. First shape-level observations

### A. The historical `ch` ligature is not an automatic match for the Voynich bench sign

The St Gallen chart's labelled `ch` is a connected Latin-letter sequence: a c-like entry followed by an h-like ascender. The chart separately shows `sch` and `ck`, demonstrating that the scribe's repertoire includes multi-letter combinations with identifiable components.

The Voynich bench-shaped sign (often indexed as EVA `ch`) has a broad horizontal/bench construction. At the resolution of the chart, the St Gallen `ch` does **not** establish the same construction or ductus. Therefore:
- keep “Latin ch ligature” as a comparator to test;
- do not claim a match;
- specifically test whether the Voynich bench has a c-like entry plus h-like ascender, or instead one continuous bar-and-stem construction.

### B. The chart makes abbreviation marks a serious comparator class

The St Gallen alphabet includes nasal strokes and terminal abbreviation forms, not merely letters. This matters because a Voynich mark that looks like a letter may instead be a conventional abbreviation or a graphemic modifier. In particular, Voynich sequences with repeated minim-like strokes should be compared against actual nasal abbreviation practices, but no such mapping is established here.

### C. Ordinary forms are weak evidence by themselves

The chart provides normal medieval forms of a, c, i, m, n, o and others. These are widespread in many hands. A visual match to one of these alone has low discriminative value. We need positional allographs, stroke order, pen lifts, proportions, and repeated co-occurrence with other proposed letters.

## 3. Comparator cross-check: what the 2022 Yale study actually supports

Painter & Bowern compared five Voynich hands with 52 Yale manuscripts dated c.700–1500, using 110 palaeographic features. Their stated limits are important:
- EVA is a machine-readable transliteration, not a claim about letter values;
- their study deliberately matched visual Voynich forms to nearest Latin glyphs, not EVA letters;
- they excluded the distinctive gallows and bench-plus-gallows combinations from the Latin-letter comparison;
- Voynich hands did not clearly cluster with one script tradition;
- shape features were closest to Beneventan minuscule, but overall the script did not clearly belong to a single tradition;
- Voynich `m` and `n` appeared close to Uncial variants, while `i` was distinct from all scripts in their sample.

Primary source:
https://ceur-ws.org/Vol-3313/paper11.pdf (especially sections 2.1–2.2 and 3.1–4).

This study does not demonstrate that Voynich m/n are Uncial letters. It supplies a reason to compare those visible forms with multiple historical allographs.

## 4. Comparator selection correction

### Strong source but access caveat: Huntington HM 58316

Huntington catalog metadata dates the Italian portolan to 1440–1460 and locates its creation in Venice. Its digitized item record says it was only partially scanned, and the item is restricted/available with curatorial approval. It is therefore not a dependable open image corpus for a repeatable comparison at present.

Catalog/item:
https://hdl.huntington.org/digital/collection/p15150coll7/id/53293/

### Strong content/date comparator: Yale Mellon MS 9

Beinecke's catalogue describes Mellon MS 9 as a medical and alchemical miscellany in Latin, Czech, German, transliterated Arabic and Polish, from Middle Europe (Prague?) about 1440. It is a useful context-matched manuscript, but this audit has not inspected its page images directly. Do not describe it as a completed visual match.

Catalogue:
https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.mell009.htm

### Strong later-period comparator: Yale Beinecke MS 76

Painter & Bowern list Beinecke MS 76 as an Italian humanistic bookhand, 1450–1476, medical/alchemical. It belongs in the comparison set, but no direct image-level matching is claimed in this report.

## 5. Practical scoring protocol for the next image comparison

For each candidate sign and each manuscript witness, record separately:
1. global silhouette;
2. number of pen strokes and likely pen lifts;
3. stroke entry and exit direction;
4. counter/loop closure;
5. stem height and relative proportions;
6. connection to preceding/following glyph;
7. word-initial, medial, and final allographs;
8. occurrence in a known word where the historical letter identity is independently secure.

A match should be promoted only if the detailed construction is repeated across several instances and the proposed reading works for more than one word. Generic resemblance of c/o/i/m/n is not enough.

## 6. Current decision

- **No confirmed Voynich-to-St Gallen letter match.**
- The St Gallen 1438 chart is a verified historical control for ordinary letters, ligatures, and abbreviation marks.
- The apparent Voynich bench `ch` should not be equated with the chart's Latin `ch` ligature on silhouette alone; their construction needs closer image crops.
- Nasal and terminal abbreviation marks are now explicit alternative hypotheses to test.
- The next useful move is image-level sampling of several occurrences of Voynich c-like, i-like, m/n-like, bench and gallows signs against this dated chart and open medical manuscript images. Mellon MS 9 and Beinecke MS 76 remain priority sources, but their direct image inspection is pending.

**Bottom line:** this is a real historical comparator and a useful negative/constraint result, not a discovered alphabet key.
