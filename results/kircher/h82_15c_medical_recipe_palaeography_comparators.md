# H82 — New 15th-century manuscript comparators: recipe hands, abbreviation signs, and visual targets

**Branch:** `experiment/blind-reader-v1`  
**Status:** source discovery and palaeographic feature extraction; no Voynich glyph-to-letter mapping asserted.

## 1. Strongest new comparator: Berlin Ms. germ. qu. 15 (15th c.)

The CoReMA project exposes a transcription and image-synopsis workflow for Berlin, Staatsbibliothek, Ms. germ. qu. 15, fols. 94r–96v. The manuscript is 15th-century Swabian, from the Öttingen area. The project gives a direct palaeographic description for the hand on fol. 94r and first half of 95r:
- cursive ductus;
- single-storey `a`;
- `l` usually without loop, relatively straight shaft, sometimes upper part slants right;
- `g` with closed eye and open lower loop;
- `e` with open eye or formed from two strokes;
- final `m/n` sometimes have a descender on the last shaft;
- tall `b,d,h,k,l` shafts without loops; `h` descends below baseline;
- `s_long` initial/medial and round `s` final;
- straight and round `d`;
- dotted `i`;
- `ß` ligature and standalone grapheme;
- abbreviation marks: Kürzungsstrich (abbreviation bar) and r/er-hook.

Source and direct manuscript viewer/transcription:
https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:msdesc
Facsimile mode:
https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:facs
Manuscript object:
https://gams.uni-graz.at/o:corema.b2

### Why this matters visually

This is much more useful than a generic alphabet plate because it records positional allographs and ductus in a contemporary practical manuscript. Its `a`, `e`, `m/n`, `h`, `l`, and `r/er` forms are concrete comparison targets. The final `m/n` descender and the r/er-hook are especially worth comparing with Voynich's end-of-word and minim-rich forms. This is a research priority, not a match.

The CoReMA transcription also explicitly marks abbreviation expansions. In fol. 94r and 94v, recipe text repeatedly has overbar/r-hook abbreviations for `-en`, `-er`, `-e`, `-n`, etc. The recipe sequence includes forms such as `nym`, `siden`, `streich sy durch ein tuch`, `rür sy wol`, `stosz`, `geuß`. These show the same manuscript hand's practical use of abbreviated morphology in recipe prose.

## 2. A second highly relevant witness: Berlin Ms. germ. qu. 1187 (1437/1475)

CoReMA's B4 manuscript record gives:
- Berlin, Staatsbibliothek, Ms. germ. qu. 1187;
- date 1437/1475;
- Bavarian and Medieval Latin;
- 112 folios;
- two hands (fol. 1r–71r and 71r–112v);
- a clear, regular first hand with decorated initials.

Source:
https://gams.uni-graz.at/o:corema.b4/sdef:TEI/get?mode=view:msdesc
Metadata:
https://gams.uni-graz.at/o:corema.b4/sdef:Object/getDC

This is especially valuable because it sits directly in the target period and contains Latin alongside vernacular medical/cooking material. Image-level glyph comparison still needs to be done.

## 3. A third witness with a particularly good date: Berlin Ms. germ. oct. 477 (1424–1427)

CoReMA's B5 record dates this 168-folio Rhine-Franconian/Latin manuscript to 1424–1427, with origin near Beßlich. It is close to the Voynich parchment dating window and has a detailed codicological description.

Source:
https://gams.uni-graz.at/o:corema.b5/sdef:TEI/get?mode=view:msdesc

This is an important candidate for a regional script comparison. The present audit has not established a specific glyph match.

## 4. A fourth direct visual comparator: Heidelberg Cod. Pal. germ. 226 (1456–1469)

A digitized page (fol. 130r) is available:
https://digi.ub.uni-heidelberg.de/diglit/cpg226/0275
Direct image:
https://digi.ub.uni-heidelberg.de/diglitData/image/cpg226/3/130r.jpg

The manuscript is an Alsatian collection of recipes and astronomical/medical treatises, dated 1456–1469. The displayed page shows running Gothic cursive, red rubrication, and recipe entries. It is a directly inspectable 15th-century practical text, suitable for comparison of letter connections and terminal forms.

The image shows no established exact match to a Voynich sign in this audit; it is a useful control for the range of ordinary 15th-century cursive forms.

## 5. Fifth direct visual comparator: St. Gallen Cod. Sang. 755 (second half 15th c.)

e-codices provides a full digitized manuscript:
https://www.e-codices.ch/en/list/one/csg/0755
IIIF manifest:
https://www.e-codices.ch/metadata/iiif/csg-0755/manifest.json

The manuscript is a German/Latin medical collection, 188 pages, with medical recipes on pp. 1–148, later recipes on pp. 158–168, bloodletting instructions, and incantations. This is a particularly good genre match for Voynich's herbal/pharmaceutical/recipe sections. It is now a priority visual comparator.

## 6. Sixth direct visual comparator: Aarau MsMurQ 12 (third quarter 15th c.)

e-codices record:
https://www.e-codices.ch/en/searchresult/list/one/kba/MurQ0012
IIIF manifest:
https://www.e-codices.unifr.ch/metadata/iiif/kba-MurQ0012/manifest.json

This German pharmacopoeia is a collection of prescriptions, cooking recipes, and short medical treatises, written by multiple scribes in the third quarter of the 15th century. It is a strong genre and period comparator. The manuscript is fully viewable through e-codices.

## 7. Control source: Bodleian MS. Germ. e. 5 (c.1395)

The Oxford palaeographic analysis documents:
- nasal bar over a letter, often representing missing m/n;
- elevated nine-like mark for `-us`;
- elevated lightning-like sign for `-er`;
- several distinct hands, including a much more cursive hand on fols. 100r–104v;
- positional distinction between long and short s;
- key letterforms `a,g,h,r`.

Source:
https://historyofthebook.mml.ox.ac.uk/hands-ink-and-abbreviations/
Digitized manuscript:
https://digital.bodleian.ox.ac.uk/objects/249d1154-1966-4103-9ff6-3ba737911fec/

This is late 14th-century rather than strictly 15th-century, so it is a boundary control only. It demonstrates that abbreviation marks can look like independent signs but are context-dependent.

## 8. Interim visual conclusions and falsifiable targets

1. **Do not assume every repeated stroke is a separate letter.** In practical German hands, minim sequences, nasal bars, and r/er hooks are common abbreviation mechanisms. Each Voynich minim-like or overbar-like form needs positional and contextual comparison.
2. **Single-storey `a` is a useful but non-unique comparator.** Its value comes from its entry/exit strokes and connections, not the one-storey silhouette alone.
3. **Final `m/n` allographs deserve priority.** CoReMA B2 explicitly notes that the final shaft may descend below the baseline. Compare this with multiple Voynich final forms, but do not assume the same letter identity.
4. **The `r/er` hook is a new concrete comparison target.** Compare its shape and attachment to the preceding letter with Voynich terminal loops/curves.
5. **The Voynich bench sign is not yet matched to `ch`.** No cited witness establishes an identical c+h construction. Keep separate hypotheses: ligature, abbreviation, independent grapheme, or cipher sign.
6. **Genre-matched comparators now exist in abundance:** Cod. Sang. 755, MsMurQ 12, Heidelberg Cpg 226, and the CoReMA Berlin recipe manuscripts.

## 9. Next required experiment

Build a true side-by-side plate, with crops from:
- Voynich f1r/f116v (and other pages for repeated allographs);
- CoReMA B2 fol. 94r/94v and B4;
- Heidelberg Cpg 226 fol. 130r;
- St. Gallen Cod. Sang. 755;
- Aarau MsMurQ 12.

For each glyph family record the entry stroke, number of strokes, pen lifts, loop closure, minim count, descender/ascender, terminal flourish, and positional allograph. Include negative examples. Only then promote a grapheme hypothesis.

**Bottom line:** this search found substantially better and more relevant 15th-century comparison material, including detailed letterform descriptions and several fully digitized medical/recipe manuscripts. It has not yet found a proven one-to-one Voynich glyph match.
