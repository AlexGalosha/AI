# H72 — Section distribution audit of the EVA lch-initial token family

**Status:** exploratory corpus audit; no semantic gloss assigned.  
**Corpus:** `data/ZL3b-n.txt`, IVTFF Eva 2.0 M 5, branch `experiment/blind-reader-v1`.  
**Purpose:** test whether the `lch-` family is confined to the biological section or appears in independent manuscript sections, and whether the same common forms recur across them.

## Method

- Read folio headers and extract the literal `$L` (Currier language) and `$H` (hand) fields.
- On text lines, split the EVA stream at word separators and count tokens beginning literally with `lch`.
- Assign sections using the established folio grouping in Stolfi's Voynich statistical report (Table 1), with text-only and rosette/cosmological pages kept distinct where possible:
  - Herbal: f1–57, f65–66, f87, f90, f93–96
  - Biological: f75–84
  - Pharmaceutical: f88–89, f99–102
  - Recipes/starred items: f58, f103–116
  - Astronomical/cosmological material: f67–73 and f85–86
- The section labels are conventional illustration-based classifications, not claims about the text's actual subject matter.
- This is a literal-prefix inventory, not a lemmatizer. It does not establish that all `lch-` forms are one morpheme or one lexeme.

## Results

The present parser finds **316 lch-initial tokens on 285 text lines**.

| Section | lch-initial tokens |
|---|---:|
| Biological (f75–84) | 128 |
| Recipes/starred items (f58, f103–116) | 157 |
| Herbal | 16 |
| Astronomical/cosmological/rosettes | 7 |
| Pharmaceutical | 5 |
| Text-only/uncertain (f66r) | 3 |
| **Total** | **316** |

### Language and hand concentration

- Biological cluster: all **128/128** tokens are tagged Currier **B**, hand **2**.
- Recipes cluster: **156/157** are Currier **B**; 151 are hand **3**, six have no `$H` value in the parsed header, and the remaining one is the f58v occurrence tagged Currier A / hand 3.
- Herbal and pharmaceutical occurrences are sparse and mixed across A/B and hands.
- The largest biological folio counts include f82r (20), f76r (13), f83r (13), f76v (10), and f78v (10).
- The largest recipe folio counts include f111r (16), f103v (14), f108v (14), f111v (14), f106r (12), f115v (12), and f116r (11).

### Frequent literal forms

| Form | Biological | Recipes |
|---|---:|---:|
| lchedy | 59 | 52 |
| lchey | 23 | 17 |
| lchy | 7 | — |
| lchdy | 5 | 9 |
| lcheey | 4 | 9 |
| lcheedy | 2 | 7 |

The common forms `lchedy` and `lchey` occur prominently in both the biological and recipe sections. This argues against treating the whole family as a biological-only label. It does **not** show that the same meaning is used in both sections.

### Immediate-neighbour probe (descriptive only)

For the four frequent forms `lchedy/lchey/lcheey/lchdy`, the most frequent immediately preceding token prefixes were:

- Biological: `che-` (18), `qok-` (15), `oke-` (5).
- Recipes: `qok-` (11), `che-` (10), `ote-` (7), `she-` (5).

Most frequent following prefixes:

- Biological: `qok-` (21), `che-` (7), `she-` (5).
- Recipes: `qok-` (19), `lch-` (4), `lka-` (3), `lsh-` (3).

These counts are not a grammar test. Tokenization around editorial marks and line boundaries is deliberately conservative, and adjacency can reflect formulaic writing or section-specific layout. The repeated qok adjacency is a lead for a later semantic comparison, not evidence that `lch` means a particular operation.

## Important count discrepancy

The earlier H69 exploratory extraction reported 309 normalized `lch-` occurrences (with 76 distinct normalized forms). This audit's literal-prefix parser reports 316. The seven-token difference has **not** yet been reconciled. Therefore 316 is a provisional count tied to the exact parser described above; do not merge it with H69's counts or quote either as a definitive corpus total until a shared tokenizer is fixed.

## Interpretation

1. The strongest concentration is not in one section alone: the biological section (128) and starred-recipe section (157) together account for 285/316 tokens.
2. Both clusters are Currier B, but are assigned to different hands (biological H2, recipes mostly H3). This makes a simple explanation based only on one scribe's personal spelling less likely, while not ruling out shared conventions or copying.
3. The same two dominant forms, `lchedy` and `lchey`, recur in both clusters. This is compatible with a shared lexical/morphological family, but also with a frequent structural token or a transcriptional pattern.
4. The scattered herbal and pharmaceutical tokens mean that a recipe-only gloss such as “strain/filter” cannot yet be applied globally.
5. The distribution does not establish `lch = colare`, `exprimere`, `solvere`, or any other proposed gloss.

## Next discriminating step

Use one verified tokenizer for the whole corpus, reconcile H69's 309 versus this audit's 316, then compare the **full local syntactic environments** of `lchedy` and `lchey` in biological versus recipe text. In parallel, mine dated 15th-century medical recipe witnesses for verbs whose semantic roles can be distinguished (filter/strain, press/squeeze, dissolve/melt, pour). Only promote a gloss if it predicts held-out contexts better than competing meanings and survives non-recipe sections.

## References

- Stolfi, *A Statistical Report on the Voynich Manuscript*, section classification / Table 1: https://ic.unicamp.br/~stolfi/EXPORT/00-EXPORT/00-06-07-word-grammar/Notes/104/work/projects/voynich/pendrive/stolfi-2012-05-11/more/stats/techrep/stat-report.pdf
- Voynich.nu, manuscript illustrations and section descriptions: https://www.voynich.nu/illustr.html
- Voynich.nu, writing system and hand discussion: https://www.voynich.nu/writing.html
- Corpus source in this repository: `data/ZL3b-n.txt`
