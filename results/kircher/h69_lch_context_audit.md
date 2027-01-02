# H69 — Direct context audit of the lch- candidate against recipe-operation sequences

Date: 2027-01-02  
Branch: experiment/blind-reader-v1

## Question

Does Voynich `lch-`, provisionally compared with Latin `colare/colatur`, occur in contexts compatible with a recipe sequence such as:

`terere` (grind) → `temperare` (mix with liquid) → `colare` (strain) → `bullire/coquere` (boil) → add the filtrate?

The historical control is the *Liber de coquina (A)*, manuscript Paris, BnF lat. 7131, dated 1308–1314. Recipe 11, *De sumac*, has the sequence `tere fortiter`, `distempera cum aqua frigida`, `cola cum stamina vel seta`, `primam colaturam reserva`, `fac bullire`, then `pone ibi colaturam sumac`. The manuscript metadata and transcription are available at https://corpus.atliteg.org/opera/liber-de-coquina-a/93 and https://corpus.atliteg.org/testi/liber-de-coquina-a/93.

## Corpus and extraction

Source: repository file `data/ZL3b-n.txt`, EVA ZL transliteration, branch `experiment/blind-reader-v1`.

I scanned line-level EVA records and split on spaces and dots, stripping common punctuation and editorial brackets for this exploratory pass. A token was counted as an `lch-` candidate if its normalized form began with `lch`. This is a deliberately transparent lexical/context extraction, not a fresh validation of the previous morphological classifier.

Results:
- 309 normalized `lch-` token occurrences;
- 275 lines containing at least one such token;
- 76 distinct normalized forms;
- most frequent suffix strings: `-edy` 109 (35.3%), `-ey` 42 (13.6%), `-dy` 16, `-eey` 13, `-y` 8, `-eedy` 8.
- Most frequent folios in this extraction: f82r (20), f111r (18), f108v (14), f83r (13), f103v (13), f111v (13), f104v (12), f76r (11), f106r (11), f115v (11), f116r (11), f76v (10).

The raw suffix counts must not be equated directly with the earlier H29 87% passive classification: H29 used a morphological feature classifier, while this pass reports literal EVA string endings. Their definitions are not interchangeable. The H29 classifier and its exact mapping should be audited before interpreting this difference.

## Context findings

At line level, `lch-` co-occurs with:
- a `qok-` token in 168/275 `lch-` lines;
- a `ch-` token in 190/275 lines (this includes possible overlap in the broad prefix family and is not an independent semantic fact);
- a `sh-` token in 135/275;
- an `ot-` token in 85/275;
- an `ok-` token in 98/275;
- a `qot-` token in 63/275.

Immediate neighbours of `lch-`:
- previous token begins `qok-` in 44 occurrences;
- next token begins `qok-` in 51 occurrences;
- previous token begins `ch-` in 56 occurrences;
- next token begins `ch-` in 33 occurrences.

There are 32 lines in which all four candidate families `ch-`, `ot-`, `lch-`, and `qok-` appear. In this simple line-level scan, **none** of those lines has the first occurrences in the expected historical order `ch → ot → lch → qok`, nor in the alternative `ch → ot → qok → lch`.

Examples:
- f58v.7: `y.daiin.qokeey.qokar.lchedy.qokalor.sheols.oteor.aiin.cheky` — `qok-` appears before `lch-`, with `ot-` and `ch-` later.
- f75r.10: `dshor.qotar.chdy ... qokain.chckhy.dy.otey.tedy.lchedy` — `ch-` and `qok-` precede `ot-` and `lch-`.
- f76r.20: `dshedy.qo.chedy.lchedy.qokey.qolchey.qotain.chckhy.shckhy.lchar.okar.alchdy` — `ch-` immediately precedes `lch-`, then `qok-`.
- f76r.41: `sain.ar.okedy.lcheey.qokey.shckhy.otedy.qokal.shey,qoky.dain.chedy...` — `lch-` precedes `qok-`, but `ot-` follows.

These are line-level examples only; punctuation, uncertain readings, compounds, and line breaks may affect tokenization. They are sufficient to reject a claim that the historical operation order has already been demonstrated in the Voynich text.

## Interpretation

1. **Historical lexical parallel is real:** `colare/colatur/colatura` is a genuine medieval recipe word family and appears in a procedural sequence after grinding and tempering.
2. **Voynich mapping remains unproven:** the Voynich `lch-` contexts do not yet reproduce that operation sequence. The expected `ch → ot → lch → qok` ordering was not found in the 32 lines containing all four candidate families.
3. **A weaker compatibility remains:** `lch-` frequently occurs near `qok-` and `ch-`; that could fit multiple kinds of recipe syntax, but is not discriminating evidence for `colare`.
4. **The 87% passive claim needs an audit:** literal `lch-` endings in the EVA scan do not themselves show an obvious 87% concentration in `-edy`. This is not a refutation until the earlier classifier's definition is recovered and reconciled with surface forms.

## Decision and next step

Do not promote `lch = colare` to a reading. Keep it as a low-to-medium semantic candidate because the historical lexical family is directly attested, but its Voynich contextual prediction has not passed.

Next, audit the H29 morphology classifier and extract all `lch-` tokens with exact folio, line, neighbouring tokens, and morphological class. Then compare with other candidate meanings for `lch-` (e.g. `exprimere`, `liquefacere`, or a non-verb/nominal reading) rather than forcing `colare`. The same contextual test should be applied to `ch-`, `ot-`, and `qok-` without assuming the recipe order in advance.
