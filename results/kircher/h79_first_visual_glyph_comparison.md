# H79 — First visual comparison of Voynich glyph classes with dated manuscript hands and cipher alphabets

**Branch:** `experiment/blind-reader-v1`  
**Status:** preliminary visual/source audit; no glyph values assigned.

## Scope

This is the first concrete comparison phase after H78. EVA is used only as a locator label. The objects being compared are the visible shapes in manuscript images, including ordinary letterforms, ligatures, abbreviations, numerals, and cipher signs.

## 1. Baseline: what the published palaeography says about the visible Voynich forms

Bowern & Lindemann (2021) distinguish several visually different classes:
- forms resembling ordinary Latin minuscule letters: a, c, undotted i, m, n, o;
- numeral-like forms: 2, 4, 8, 9;
- forms with parallels among medieval Latin abbreviations and ligatures;
- the four tall gallows forms (EVA f/k/p/t), for which they report no ordinary manuscript-letter parallel, except a possible ornamental comparison in Cappelli's plate IV;
- bench-like forms (e.g. EVA ch/sh).

Crucially, they state that EVA is a conventionalized transliteration, not a phonetic transcription. Therefore every comparison below is visual, not sound-based.

Source: https://www.annualreviews.org/doi/10.1146/annurev-linguistics-011920-010428 (accessible excerpt: https://www.info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf)

## 2. First target class: gallows / tall looped forms

### Direct result

The 15th-century comparison set currently available does **not** justify assigning a normal Latin letter to the gallows forms. Davis's palaeographic study uses the gallows as distinctive forms for identifying scribal hands, not as already identified Latin letters.

Davis's feature list for the one-loop/two-leg form (EVA k as locator):
- feet at the bottom of the verticals;
- vertical or angled ascenders;
- one or two pen strokes;
- bowed or straight crossbar;
- large/small and round/oval loop.

Her analysis found systematic variation between scribal hands. This means we must compare ductus and construction, not merely silhouette.

Source: https://ceur-ws.org/Vol-3313/keynote2.pdf, especially lines 47–55.

### Earlier visual analogue — not a 15th-century witness

Cappelli's plate IV, discussed in the Voynich literature, contains a 1172 Carolingian charter with ornamental/ligature-like forms that resemble the gallows family at a broad visual level. This is an important resemblance to inspect, but it is a 12th-century witness and cannot by itself establish a 15th-century letterform or a Voynich reading.

Bowern & Lindemann explicitly caution that although Cappelli's ornaments are ligatures formed by joining digraphs, we cannot assume the Voynich gallows are built the same way.

Source: https://www.voynich.nu/writing.html (sections “The so-called gallows characters” and references to Cappelli, plate IV).

**Decision:** keep gallows in the “unresolved compound / ornamental / cipher-like sign” class. Do not assign f/k/p/t as phonetic letters.

## 3. Second target class: ordinary minuscule-like glyphs

The highest-priority direct letter candidates are the visible forms resembling:
- a
- c
- i
- m
- n
- o

These have direct visual analogues in medieval and humanist scripts, but a resemblance alone is weak because these shapes are widespread. The test must compare detailed ductus:
- entry stroke and exit stroke;
- open vs closed counter;
- number and angle of minims;
- whether the pen lifts;
- connection to the next glyph;
- word-initial, medial, or final allograph.

A useful dated Italian comparator is Huntington Library HM 58316, an Italian portolano, after 1445. Davis identifies it as a useful contextual analogue for some Voynich letterforms, while explicitly saying the relationship is suggestive, not determinative.

Sources:
- Davis: https://ceur-ws.org/Vol-3313/keynote2.pdf, lines 30–36.
- Manuscript catalogue: https://www.manuscripts.org.uk/PDFs/Huntington.pdf, entry HM 58316, lines 151–152.

A useful script-history comparator is the University of Zurich Ad fontes material on 14th–15th-century humanist minuscule and cursive. It notes the humanist revival of Carolingian forms and the coexistence of humanist and Gothic cursive habits.

Source: https://www.adfontes.uzh.ch/en/tutorium/schriften-lesen/schriftgeschichte/humanistische-minuskel-und-kursive

**Decision:** ordinary letter-like shapes are plausible alphabetic candidates, but no specific letter value is assigned in this audit.

## 4. Third target class: cipher alphabets contemporary with the Voynich

A significant new lead is that the 14th–15th centuries preserve actual diplomatic cipher alphabets:
- Parma cipher, 1379;
- Venetian cipher, 1411;
- Urbino cipher, 1440;
- Tranchedino/Sforza cipher collections, 1450s–1490s.

The published comparison in D'Imperio reproduces the first three systems and shows that these ciphers use hand-drawn signs, alternative signs for letters, signs for doubled letters, syllables, nulls, and nomenclator entries. The forms are not simply ordinary letterforms.

Tranchedino research confirms a nomenclator system with signs for letters, double letters, nulls, syllables, and words; the inventory can change over time.

Sources:
- D'Imperio, Fig. 39: https://www.info-quest.org/documents/PDF/NSA_voynich_manuscript.pdf#page=119
- Tranchedini diplomatic cipher study: https://ep.liu.se/ecp/149/007/ecp18149007.pdf
- Tranchedino facsimile description (1475): https://www.facsimilefinder.com/facsimiles/francesco-tranchedino-secret-diplomatic-documents-facsimile

**Why this matters:** if a Voynich shape is not a normal Latin letter, a contemporary cipher sign or a ligature may be a more appropriate comparator than a standard alphabet.

**Caution:** these cipher alphabets are comparators, not evidence that the Voynich is a diplomatic cipher. No exact glyph-by-glyph match has yet been established.

## 5. Comparator priority

| Priority | Voynich visual class | First comparators | Current status |
|---|---|---|---|
| 1 | tall looped / gallows | Cappelli plate IV (1172, out-of-period control); 15th-c cipher alphabets | no normal Latin letter match established |
| 2 | ordinary minuscule-like forms | HM 58316; 15th-c humanist and Gothic cursive | plausible visual alphabetic candidates; ductus comparison pending |
| 3 | bench-like compounds | medieval abbreviations/ligatures in Cappelli; cipher digraph signs | unresolved; must test component strokes |
| 4 | numeral-like forms | 15th-c numeral hands and cipher alphabets | possible numeral or code-sign class; unassigned |

## 6. Next concrete experiment

Create an image-by-image comparison sheet with:
1. Voynich f1r and f116v examples of the same selected glyph classes;
2. HM 58316 fol. 1r and a second leaf with running text;
3. a dated 1438 St Gallen cursive alphabet;
4. one 15th-century medical/alchemical manuscript (priority: Yale Mellon MS 9, c.1440);
5. one contemporary cipher key (Urbino 1440 or Tranchedino 1450s).

For each candidate, record shape resemblance, stroke/ductus resemblance, and whether the same proposed mapping works in different positions and different scribal hands. Include rejected near-matches. Only after a stable visual correspondence exists should we ask which letter or grapheme it represents.

## Preliminary conclusion

The first pass does not reveal a complete 15th-century alphabet hidden in the gallows forms. The ordinary minuscule-like glyphs are the strongest place to search for direct letter matches; the gallows and some compounds may instead belong to a ligature, ornamental, or cipher-sign layer. The contemporary cipher alphabets are now a high-priority comparison set, not a conclusion about the manuscript's nature.
