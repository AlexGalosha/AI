# H84 — Image-level comparison: Voynich f1r vs. Berlin Ms. germ. qu. 15 (B2)

Date: 2027-01-02  
Branch: experiment/blind-reader-v1

## Scope

This pass makes a direct image-level comparison between the opening Voynich folio and a dated 15th-century German recipe/medical hand. It does not infer sounds from EVA and does not assign letters from silhouette alone.

## Images inspected

- Voynich, Beinecke MS 408, f1r: Yale scan served through VoynichAtlas / Lazarus Project colour composite. The image is the original folio, not a modern font rendering.
  - https://voynichatlas.com/en/multispectral.html
  - Image: https://voynichatlas.com/assets/img/msi/voynich-f1r-rgb.jpg
- Berlin, Staatsbibliothek, Ms. germ. qu. 15 (CoReMA B2), 15th c., fol. 94r/95r hand. The CoReMA page supplies a manuscript-specific palaeographic description and a facsimile/text synopsis; the accessible image cutout is a genuine manuscript crop.
  - Description: https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:msdesc
  - Transcription/facsimile synopsis: https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:facs
  - Cutout: https://gams.uni-graz.at/corema/img/cutouts/b2.jpg

## Direct observations

### A. Overall ductus and word construction

B2 is a rapid connected cursive hand. Many Latin/German letterforms are joined within words; entry and exit strokes form continuous ligatures. The hand uses recognizable positional variants (for example long s initially/medially and round s finally) and multiple forms of r and d.

Voynich f1r also has repeated connected-looking sequences, but its character inventory is much more modular: highly recurrent discrete oval/open forms, repeated minim-like strokes, and distinctive tall gallows structures. The Voynich line rhythm and spacing cannot be reduced to the B2 cursive alphabet by visual inspection.

**Result:** same broad medieval pen-and-ink environment, but no demonstrated shared ductus system.

### B. Small ovals and open curves

B2 contains ordinary rounded bowls and open-eye e forms. Voynich f1r has recurrent oval and open curved glyphs. Their generic outline resemblance is real but low-specificity. The B2 manuscript description explicitly calls its e either open-eyed or composed of two strokes; this is a useful control, not a unique match.

**Result:** do not map Voynich oval/open forms to B2 a/e/o without stroke-order and positional evidence.

### C. Minims and final descenders

B2's documented final m/n may have a descending final shaft; it also has dotted i. These are useful comparators for Voynich's short-stroke families and terminal flourishes. But the Voynich repeated minim groups are not shown to be ordinary m/n sequences: their distribution and spacing require a separate structural account.

**Result:** candidate family for closer stroke-level comparison; no letter identification.

### D. Abbreviation marks

The CoReMA B2 transcription exposes actual abbreviation expansions in recipe lines on fol. 94r. It marks nasal abbreviation bars for endings such as -en/-n and r/er hooks for endings such as -er. The manuscript-specific script description also records Kürzungsstrich and r/er-Haken.

The B2 character declaration catalog lists medieval allographs and brevigraphs including r rotunda, long-s variants, p with stroke/flourish/macron, con, t with curl, abbreviation signs, overlines, a combining c, and prescription sign Rx. This is a useful inventory of the kinds of graphic operations a 15th-century medical/recipe scribe could employ. It does not establish that any one of these signs is a Voynich glyph.

A key constructional distinction remains: the B2 nasal bar and r/er hook function as attached abbreviation devices in a readable base-letter sequence. Voynich gallows appear as autonomous, repeated composite glyphs in the running script. Therefore, a simple equation of gallows with ordinary nasal bars or abbreviation hooks is not supported.

**Result:** historical abbreviation practice is a serious comparator; direct identity with Voynich gallows is not established.

### E. Gallows

No B2 form in the inspected image has the same demonstrated construction as the Voynich tall gallows: upper loop/crossbar arrangement, characteristic proportions, and repeated use as a complete unit. The B2 ascenders are ordinary cursive letter shafts and do not provide a convincing direct counterpart.

**Result:** no match; ordinary ascender comparison remains rejected as a direct assignment.

## Negative controls and limitations

- The accessible B2 cutout is not a full-resolution, side-by-side folio image. It supports a broad ductus comparison and identification of the manuscript's hand, not forensic stroke-order reconstruction.
- The CoReMA transcription is slightly normalized and uses editorial expansions. The expansion marks are evidence for the manuscript's abbreviation system, but the normalized letters must not be mistaken for the original glyph shapes.
- Princeton MS. 240's PDF endpoint still presents bot verification; it is not counted as visually inspected.
- No exact Voynich-to-B2 glyph match is established.

## Current conclusion

B2 is a strong genre- and period-matched comparator, but it does not yield a reading key. It demonstrates that ordinary 15th-century recipe hands use:
1. positional allographs (long/round s, variant r/d);
2. connected cursive ligatures;
3. nasal abbreviation bars;
4. r/er hooks and other brevigraphs;
5. specialized medical/recipe symbols.

The next discriminating step is to compare the same Voynich glyph instances across several folios and hands, and to compare each candidate with the actual B2 abbreviation image rather than its normalized expansion. In particular, isolate (i) Voynich oval/open forms, (ii) terminal minim groups, (iii) gallows, and (iv) any short marks above or attached to a base glyph. A candidate is retained only if construction and positional behaviour both match.

## Sources

- CoReMA B2 codicology: https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:msdesc
- CoReMA B2 facsimile/transcription: https://gams.uni-graz.at/o:corema.b2/sdef:TEI/get?mode=view:facs
- CoReMA character declaration: https://gams.uni-graz.at/o:corema.chardec
- Voynich f1r multispectral project: https://voynichatlas.com/en/multispectral.html
- Yale Beinecke MS 408 description: https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript
- Heidelberg Cod. Pal. germ. 226, fol. 130r (additional 15th-century recipe-hand control): https://digi.ub.uni-heidelberg.de/diglit/cpg226/0275
