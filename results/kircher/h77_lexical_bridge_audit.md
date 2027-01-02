# H77 — Audit of the lexical and graphemic bridge in the user's Voynich reading model

Date: 2027-01-02  
Branch: experiment/blind-reader-v1  
Purpose: reconcile READER_GUIDE.md with H29/H31/H32-H34/H48/H52/H61 and independent philological sources.

## Executive finding

The user's guide contains a valuable, testable macaronic reading hypothesis, but it overstates the status of several roots as "established". The most important distinction is:

- **Semantic/lexical parallel:** a candidate operation is genuinely present in contemporary recipe vocabulary.
- **Morphological parallel:** an EVA form behaves like a proposed Latin or MHG inflectional class.
- **Graphemic/phonological bridge:** a reproducible rule explains why the written Voynich glyph(s) correspond to the proposed Latin/MHG stem.
- **Decipherment:** the rule predicts correct meanings on unseen text.

These are separate levels. Existing evidence often supports the first two, but not the third or fourth.

## 1. qok- → coquere / MHG kochen

**Current status: strongest candidate; lexical borrowing is plausible, glyph-level bridge remains incomplete.**

Evidence already in repository:
- H29 places qok- in the recipe/balneological section profile.
- H32/H33 gives a coherent proposed paradigm: qokedy = coquitur, qokeey = coquere, qokody = coquatur, qokar = coctura.
- H61 reports the Lexer entry "kochen — aus lat. coquere" and "kocherîe — coctio, coctura".
- H48 proposes qokain/qokaiin = MHG kochen with native infinitive ending -en.

Independent lexicographic control:
- Lewis & Short gives coquō, coxī, coctum, coquere with senses including cook/boil: https://atlas.perseus.tufts.edu/dictionaries/entry/urn:cite2:scaife-viewer:dictionary-entries.atlas_v1:lat.ls.perseus-eng2-n47717/
- The 2025 Georgescu & Georgescu study documents historical variation coquere/cocere and early Latin spellings with c in place of qu: https://studia.reviste.ubbcluj.ro/index.php/subbphilologia/article/view/9791
- The historical German loan relation is specifically attested in H61 through Lexer, not inferred from EVA letter names.

Caveat:
- qok is EVA transliteration, not an established phonetic spelling. The alignment qok- ↔ coqu- uses a model-specific graphemic/morphological interpretation, not a direct sound correspondence q-o-k = c-o-qu. H34's aggregate frequency agreement is not a glyph-by-glyph phonetic key.
- Treat qok/coquere as the best lexical anchor, not as a solved alphabet.

## 2. ch- → terere / "grind, pound"

**Current status: semantic niche is plausible; exact Latin stem assignment is weak and the proposed phonetic bridge is not demonstrated.**

Evidence:
- H29/H31 report ch- as strongly herbal and plant-adjacent; this is compatible with grinding/pounding in herbal preparation.
- Period recipes attest several competing verbs for this operation: Latin terere, pistare, contundere, and German/English forms such as bray, reiben, stampen. The operation class is well supported, but this does not select terere specifically.
- H34's own root-frequency comparison reports ch- ↔ t- at ratio 2.53, outside its predeclared [0.5, 2] window. H34 explicitly marks this candidate as failing, then explains it post hoc as a cluster of grinding verbs. That explanation is a possibility, not a repaired phonetic bridge.
- H52's ReM scan reports forms chol/cholte/choln/cholde and interprets them as a ch/h spelling variant of MHG holen/holn ("fetch, bring"). This is an alternative lexical lead, not proof that ch- means "grind". Independent MHG lexicography attests holen/holn, but the cited dictionary evidence does not independently establish the specific spelling chol: https://drw-www.adw.uni-heidelberg.de/drw-cgi/zeige?index=lemmata&term=holen

Decision:
- Keep "pound/grind" as a semantic-family hypothesis, not ch = terere as a phonetic equivalence.
- Keep MHG holen/holn as a competing candidate only if its spelling and context can be independently verified in the ReM witness texts.
- Do not claim ch↔t is supported by H34; it failed that threshold.

## 3. ot- → temperare / miscere

**Current status: recipe semantics plausible; stem/phonology bridge absent.**

Evidence:
- H29 gives ot- a distinct section/form profile.
- 15th-century recipe witnesses independently attest mixing/tempering actions. Latin temperare is semantically apt: Lewis & Short defines it as mixing in due proportion / combining properly, with examples involving herbs, wine, unguents and collyria: https://atlas.perseus.tufts.edu/dictionaries/entry/urn:cite2:scaife-viewer:dictionary-entries.atlas_v1:lat.ls.perseus-eng2-n47717/
- H34 reports aggregate ot- ↔ t- frequency ratio 1.19. This is a frequency resemblance, not a phonological rule. It does not explain the initial EVA o or the full root.

Decision:
- Keep temperare/miscere as competing semantic candidates.
- No phonetic or graphemic bridge has yet been supplied for ot-.

## 4. qot- → dare ("give")

**Current status: unsupported and internally contradicted; downgrade sharply.**

Conflicts inside the user's research files:
- READER_GUIDE.md lists qot- = d- (dare) "give".
- H31 instead lists qot- = decoqu-/distill- as a low-confidence candidate; H29 describes qot- as strongly passive (71%) and only 18% imperative.
- H31 identifies **ok-**, not qot-, as the only strong command-like family and pairs it with ponere ("put/place").
- H34's qot- ↔ d- frequency ratio (0.98) is only a frequency comparison and does not establish that qot spells dare.
- The one f116r.16 sequence found in H74 cannot resolve this contradiction: it was selected after viewing the corpus, occurs once, and H76 found the proposed four-root order only once among 18 all-four lines.

Decision:
- Remove qot=dare from the "established" tier. Keep it only as an explicit low-confidence candidate if a separate derivational rule is proposed.
- Compare qot against decoquere, distillare and other process verbs using independent recipe contexts.
- Do not use qot=dare as a premise in future sequence tests.

## 5. What the EVA evidence permits

Bowern & Lindemann (2021) explain that EVA is a conventionalized transliteration of written shapes into ASCII, not a phonetic transcription. They note, for example, that EVA ch combines two visual components and that the transliteration alone cannot establish phonological values:
https://www.annualreviews.org/content/journals/10.1146/annurev-linguistics-011619-030613

Therefore:
- Never pronounce EVA strings as if they were Latin letters and infer sound similarity from that.
- A valid bridge must start from actual glyph shapes/units and demonstrate a stable mapping to Latin or MHG graphemes, or else present a reproducible cipher/orthographic transformation.
- Frequency correlation is useful as a filter, not as a decipherment key.
- A mapping selected from candidate meanings must then predict other words and inflections without changing its rules.

## 6. Updated candidate ledger

| EVA family | Candidate | Semantic evidence | Bridge evidence | Decision |
|---|---|---|---|---|
| qok- | coquere / MHG kochen | strong | lexical borrowing and paradigm plausible; graphemic key incomplete | retain as anchor |
| ch- | grind/pound; terere/pistare/contundere | strong operation class | ch↔t fails H34 frequency threshold; no graphemic key | retain broad class only |
| ot- | temperare/miscere | strong recipe parallel | aggregate t-frequency only | retain as low-confidence |
| ok- | ponere/mittere | operation/command profile | no full stem bridge | retain as competitor |
| sh- | solvere/dissolvere/infundere | semantic parallels | weak, multiple competing roots | retain as low-confidence |
| qot- | dare vs decoquere/distillare | conflicting | d-frequency only; H31 contradicts dare | downgrade/reopen |
| lch- | colare/exprimere/other | historical filtering parallel | no phonetic bridge; morphology unverified | unresolved |

## 7. Next discriminating work

1. Reopen H34 from raw counts and test the root mappings with a predeclared glyph-to-grapheme model, not just frequency ratios.
2. For ch-, compare the exact manuscript glyph unit and the actual ReM spellings of holen/holn before accepting the H52 alternative.
3. For qot-, test dare against decoquere/distillare on independent recipe instructions and morphology; do not assume dare.
4. Keep qok as anchor but test its full paradigm on folios not used to construct the mapping.
5. Freeze all mappings before any further Voynich sequence scan.

## Bottom line

The user's central insight—that the manuscript may combine Latin technical vocabulary with a German morphological layer—remains a legitimate research hypothesis. The strongest external anchor is qok/coquere ↔ MHG kochen. The operation family behind ch and the semantics behind ot are plausible but lack a phonological bridge. The qot=dare assignment is contradicted by the project's own earlier analysis and must be downgraded. No result here amounts to a decipherment.
