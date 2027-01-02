# H65 — Medical recipe vocabulary from 15th-century English manuscripts

Date: 2027-01-02  
Branch: experiment/blind-reader-v1

## Purpose

Extend the historical lexical candidate bank using actual 15th-century medical manuscripts, not synthetic text or statistical resemblance. This note records attested forms and their immediate contexts. It does not claim that any form deciphers a Voynich token.

## Source 1: Durham University Library, Cosin MS V.iv.8

Catalogue: https://reed.dur.ac.uk/xtf/view?docId=ark/32150_s1sn009x84b.xml  
The catalogue dates the main manuscript to early 15th-century Yorkshire and describes a treatise on medicinal oils and waters with 162 complete items (ff. 1r–20v), plus 42 further medical recipes (ff. 22v–30r). The text is Middle English.

Attested recipe language in the catalogue:
- `Tak and sethe þe horhowe and celidoyne` — take and boil horehound and celandine (f.22v–30r recipe sequence).
- `For to make drynk ... Tak an handfull ...` — make a drink; take a handful of ingredients (f.21r).
- `For to make gode composte. Tak hony ande clarifie it clene` — clarify honey (early 15th-c addition, f.31v).
- `Take a dyschefull of fayr water` — measure/quantity of water (f.30v).
- `Pro colica passio. Take a quartron of anneys sede ande a quartron of comyne sede` — named measures and seed ingredients (f.31r).
- `To staunche þe flyxe ... Tak clene mylke of a gayte` — stop a flux; take clean goat's milk (f.31r).

Candidate semantic fields:
- heat/boil: `sethe` → Latin `bullire`, sometimes `coquere`;
- clarify/purify: `clarifie` → `clarificare`, `purificare`;
- take/measure: `tak`, `handfull`, `quartron`, `dyschefull`;
- liquids and ingredients: `water`, `hony`, `mylke`, `ann(e)ys`, `comyne`, plant names.
These are real recipe terms, but no specific Voynich root is assigned from them.

## Source 2: Cambridge, Jesus College MS Q.D.1

Catalogue: https://medieval.lib.cam.ac.uk/catalogue/Jesus/MS-JESUS-COLLEGE-Q-D-00001  
The manuscript is a 15th-century medical compilation, copied by several hands in East England. It contains Latin and Middle English medical recipes, herbals, ointment instructions and surgical material.

Useful attested material:
- Apothecaries' measures on f.5r: `scrupill`, `drame`, `unce`, `pownd` (with Latin/medical notation).
- Plant/resin vocabulary: `colyphony id est pykke` (colophony/pitch, f.6r); `Albenkege ... Moreel` and `Ventemary bery ... morelle` (plant-name synonym list, f.69r); `Anetum id est dylle` (dill, f.159r).
- A mouthwash recipe uses `plawnteyn and vynegyr` (f.69r).
- A long herbal/ointment recipe (f.151r) lists bugle, sanicle, daisy, agrimony, pimpernel, plantain, smallage, chervil, comfrey, betony and other plants.
- Surgical Latin, f.151v–152r: `et fiat vnguentum` (and let an ointment be made); `agitando cum spatula` (stirring with a spatula); `ponatur supra apostema` (let it be placed on the abscess); `donec fuerit maturatum` (until it has matured); `materiam ad wulnus derivare` (direct the matter toward the wound).
- Related headings: `mundificandum` (for cleansing/purifying), `maturandum` (for ripening/maturing), `attrahendere` (drawing/attracting, spelling as catalogued), `remouet` (removes).

Candidate semantic fields:
- stir/mix: `agitare`, `agitando`;
- place/apply: `ponere`, `ponatur`;
- make/prepare: `facere`, `fiat`;
- cleanse: `mundificare`, `mundificandum`;
- mature/ripen: `maturare`, `maturandum`;
- attract/draw: `attrahere` (catalogue form requires checking against the manuscript);
- measures, plant names, resins, oils, water, vinegar, milk, honey.

The forms `ponatur`, `fiat`, `agitando`, `mundificandum`, and `maturandum` are especially useful as grammatical/operational examples: recipe language frequently uses passive or jussive instructions. They do not prove that Voynich `ok` means `ponere` or that `lch` means a passive verb.

## Implications for the current Voynich candidate bank

1. **qok ← coquere** remains a semantic candidate only. The new `sethe` example independently confirms boiling as a common operation in period medical recipes; it does not establish the sound mapping.
2. **ch ← terere** should remain a broad grinding/crushing family, not a single fixed gloss. These two newly inspected catalogue records add no decisive direct attestation of the exact Latin verb `terere`.
3. **sh ← solvere** is not strengthened by these records. Do not equate `clarifie` with `solvere`: clarification/purification is a different operation.
4. **ot ← temperare/miscere** remains plausible as a semantic field, but the current newly extracted examples give stronger direct evidence for `agitare` (stir) than for `temperare`.
5. **ok ← ponere/mittere** gains a genuine period parallel at the level of recipe syntax: `ponatur supra apostema`. This is a semantic parallel, not a decipherment.
6. **lch ← colare/colatur** is not supported by these two new sources; keep it open and low-confidence.
7. New unassigned operations worth tracking: `clarificare`, `bullire`, `agitare`, `mundificare`, `maturare`, `attrahere`, plus dosing/ingredient vocabulary.

## Next research target

Prioritise full transcriptions of the large 15th-century medical collections (especially Wellcome MS.MSL.136 and Cambridge Q.D.1) to collect actual recipe clauses, not just catalogue summaries. For each candidate, record folio, exact spelling, language, grammatical form, object/complement, and recipe function. Do not assign a Voynich root until its occurrence contexts and morphology support that assignment independently.
