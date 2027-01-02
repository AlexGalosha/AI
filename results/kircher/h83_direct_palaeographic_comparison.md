# H83 — Direct palaeographic comparison: Voynich glyph families and 15th-century recipe hands

Date: 2027-01-02  
Branch: experiment/blind-reader-v1

## Question

Do recurrent Voynich glyph shapes have identifiable counterparts in dated 15th-century German/Latin medical and recipe manuscripts, when compared by construction and ductus rather than by EVA letter names?

## Method and controls

- EVA is used only as an index for naming Voynich glyph families. It is not treated as phonetic transcription.
- Comparator evidence is restricted to manuscript descriptions, digitized folios, and actual abbreviation exemplars.
- Similarity of silhouette is not sufficient. A candidate needs comparable construction: position relative to the baseline, attachment to a base letter, stroke direction, loop closure, pen lifts, and distribution across word positions.
- No mapping is accepted from a single resemblance.

## Primary comparators examined

1. **Berlin, Staatsbibliothek, Ms. germ. qu. 15 (CoReMA B2)**, 15th c., Swabian, Öttingen area. The description of fols. 94r/95r records a cursive hand with single-storey *a*; mostly loopless straight *l*; closed upper eye/open lower loop in *g*; open-eye or two-stroke *e*; final *m/n* sometimes with a descending final shaft; loopless ascenders *b/d/h/k/l*; long *s* initially/medially and round *s* finally; dotted *i*; *ß* ligature; abbreviation bar and *r/er* hook. The facsimile transcription for fol. 94r includes actual recipe lines and the marked expansions of nasal endings and *-er* hooks.
   - Description: https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:msdesc
   - Facsimile transcription: https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:facs

2. **Bodleian Library MS. Germ. e. 5**, late 14th c. (boundary control, not a 15th-century witness). Its palaeographic analysis documents a bar above a letter for omitted letters, a raised nine-shaped sign for *-us*, and a raised lightning-shaped sign for *-er*. It also documents positional long/short *s* and variation between scribal hands.
   - https://historyofthebook.mml.ox.ac.uk/hands-ink-and-abbreviations/

3. **Heidelberg, Universitätsbibliothek, Cod. Pal. germ. 226**, 1456–1469, Alsatian medical/recipe miscellany. A digitized folio was visually inspected as a contextual comparator. It shows a continuous Gothic cursive hand with ordinary connected letter forms and rubricated headings, but this folio alone does not provide a one-to-one Voynich glyph match.
   - https://digi.ub.uni-heidelberg.de/diglit/cpg226

4. **Princeton MS. 240**, Augsburg, 1452–1455, German and Latin medical miscellany with pharmacology, prescriptions, and multiple scribes. The digitization page and metadata were inspected; the viewer's page image was not retrievable in this pass because the PDF endpoint triggered bot verification. It remains a high-priority next comparator, but is not counted as visually inspected.
   - https://digital-collections.princeton.edu/i/german-medical-miscellany/item/ebecee5f-e988-43cc-9717-a802d0184b5a

## Results by Voynich glyph family

### 1. Small rounded / circle-like forms

The Voynich inventory includes small oval/circle-like forms conventionally indexed in EVA by *o* and related shapes. B2's single-storey *a*, open/two-stroke *e*, and ordinary *o*-like Latin forms are plausible broad visual comparators. These are common shapes across many scripts and therefore low-specificity matches. No unique ductus or stroke-order match was established.

**Status:** generic resemblance only; no letter assignment.

### 2. Short strokes, minims, and i-like series

B2 provides useful controls for dotted *i*, minim sequences, and final *m/n* with occasional descenders. The Voynich i-shaped family, however, includes several recurrent forms with systematic terminal flourishes. The B2 description does not establish that these Voynich forms are simply *i*, *m*, or *n* allographs. The shared use of minims is widespread and non-diagnostic.

**Status:** open research lead; no mapping.

### 3. c-shaped and open-eye forms

B2's open-eye or two-stroke *e* and ordinary cursive letter components are reasonable controls for curved/open Voynich forms. Yet no same construction has been demonstrated across multiple positions and multiple B2 folios. The Voynich c-shaped series also has a systematic internal pattern of flourishes that cannot be explained by a single ordinary *c/e* comparison.

**Status:** broad shape analogy only.

### 4. Gallows and tall forms

B2's *b/d/h/k/l* are described as tall, mostly loopless shafts; *h* has a descender. Voynich gallows have distinctive upper loops/crossbars and are not matched by these ordinary ascenders. Bowern & Lindemann likewise distinguish the four gallows from ordinary Latin letters and caution against assuming that they are alphabetic letters. No exact gallows counterpart was found in the inspected recipe witnesses.

**Status:** ordinary ascender analogy rejected as a direct match; gallows remain unresolved.

### 5. Crossbars and abbreviation marks

B2 uses an abbreviation bar and an *r/er* hook. Bodleian Germ. e. 5 shows a supralinear bar and raised abbreviation signs. Their function and placement are tied to an underlying written letter sequence. A Voynich gallows crossbar, by contrast, is structurally integrated into the tall glyph body rather than appearing as a detachable supralinear mark above a normal base letter. This makes the simple hypothesis “gallows = ordinary abbreviation bar” a poor fit.

**Status:** abbreviation system is a real historical comparator, but no direct equivalence to gallows has been established.

### 6. Bench forms and ligatures

B2 documents a *ß* ligature, both as a ligature and as a standalone grapheme. This confirms that compound-looking forms and standalone special graphemes coexisted in a contemporary German hand. It does not show that Voynich bench forms are *ß*, *ch*, or any particular digraph. The St Gallen 1438 chart remains a useful separate comparator for actual *ch/sch* ligatures, but no construction match to Voynich bench forms has been established.

**Status:** ligature hypothesis remains possible in principle, not demonstrated for bench forms.

## Negative findings

- No exact glyph-to-glyph match was established in this pass.
- The single-storey *a*, open *e*, and minim forms are too common to identify a specific alphabet.
- No evidence supports treating the Voynich gallows as ordinary *b/d/h/k/l* ascenders or as detached abbreviation bars.
- No evidence supports identifying the Voynich bench forms with the B2 *ß* ligature.
- Princeton MS. 240 is not counted as visually inspected because image access was blocked.

## What this changes

The comparison strengthens the need to distinguish three classes before attempting lexical mapping:
1. ordinary letter-like forms (small rounded, open, and minim forms);
2. composite or ligature-like forms (bench forms and other joined shapes);
3. special signs (gallows, numeral-like forms, and possible abbreviation/cipher signs).

The next useful experiment is not another frequency test. It is a controlled multi-witness visual comparison of the same Voynich glyph instances against folio-level examples from B2, B4/B5, Heidelberg Cpg 226, St Gallen Cod. Sang. 755, and Princeton MS. 240, recording stroke construction and positional allographs. Only repeated, construction-level matches should become letter candidates.

## Sources

- Bowern, C. & Lindemann, L. (2021), *The Linguistics of the Voynich Manuscript*: https://www.info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf
- Voynich.nu, *Word model — overview of the character/glyph set*: https://www.voynich.nu/wmod/m1_dev.html
- CoReMA B2 description and facsimile transcription (links above).
- Schilling, M., *Hands, ink and abbreviations*, Bodleian MS. Germ. e. 5: https://historyofthebook.mml.ox.ac.uk/hands-ink-and-abbreviations/
- Heidelberg Cpg 226: https://digi.ub.uni-heidelberg.de/diglit/cpg226
- Princeton MS. 240: https://digital-collections.princeton.edu/i/german-medical-miscellany/item/ebecee5f-e988-43cc-9717-a802d0184b5a
