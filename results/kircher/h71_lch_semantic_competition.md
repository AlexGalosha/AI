# H71 — lch-: semantic competition and diagram-context check

Date: 2027-01-02  
Branch: experiment/blind-reader-v1

## 1. New decisive contextual correction

The 309-token exploratory extraction in H69 was not enough to interpret the semantic domain. Inspecting the IVTFF folio headers shows that the prominent lch- cluster on f75r–f82v is in the **biological** section, Currier language B, hand 2. These folios depict lakes, nymphs, vessels/tubes, and bathing-like scenes; they are not recipe pages.

Examples from the actual lines:
- f75r.10: `... qokain ... ot ey ... lchedy` (full line retained in source data)
- f76r.20: `dshedy.qo.chedy.lchedy.qokey.qolchey.qotain...`
- f76r.41: `sain.ar.okedy.lcheey.qokey.shckhy.otedy...`
- f82r.2: `dchedy.qolchedy.qokain.dy.qokeedy.qokal.lcheckhy.lched...`

This changes the semantic prior. If lch- is an operation such as straining, pressing, or dissolving, the biological pages would require a biological/physiological interpretation (fluid movement, bodily processes, vessel contents, etc.); the recipe interpretation cannot simply be carried over from herbal pages.

The distribution is not exclusive to the biological section: lch- also appears in herbal and astronomical/cosmological/star text areas (for example f39r, f45r, f103r, f115v, f116r). Therefore a single recipe-operation gloss is not currently justified.

## 2. Historical distinction between colare and exprimere

A useful procedural distinction is attested in medieval recipe writing.

**Liber de coquina (A), Paris BnF lat. 7131, Naples, 1308–1314**, recipe *De sumac*:
- `tere fortiter` — grind thoroughly;
- `distempera cum aqua frigida` — mix with cold water;
- `cola cum stamina vel seta` — strain through cloth or silk;
- `primam colaturam reserva` — reserve the first filtrate;
- later `cola` again and `pone ibi colaturam`.

This source clearly distinguishes the filtering action (`cola`) and its product (`colatura`). It does **not** contain an instruction to squeeze in this recipe. It is an early-14th-century control, not a 15th-century witness. Source: https://corpus.atliteg.org/opera/liber-de-coquina-a/93

A later technical text found during the search makes the distinction explicit with `cola & praelo fortiter exprime`: strain, and then press/squeeze strongly. This is a useful semantic contrast but is not a medieval/15th-century witness and must not be used as evidence for Voynich vocabulary. Source: https://upload.wikimedia.org/wikipedia/commons/9/92/Codex_medicamentarius%2C_seu_Pharmacopoea_Parisiensis%2C_ex_mandato_facultatis_medicinae_Parisiensis_in_lucem_edita%2C_M.P._Harduino_de_S._Jacques%2C_decano_%28IA_BIUSante_pharma_res011003%29.pdf

The 1498 Latin printed witness of Lanfranc's *Chirurgia parva* (recorded in H67) independently attests `cola`, `colatur`, `colando cum stamegna`, and `colatum`, i.e. filtering and the resulting filtrate. This supports the historical availability of the operation vocabulary, not a mapping to lch-.

## 3. Candidate predictions that can distinguish the readings

| Candidate | Expected semantic frame | Distinguishing evidence to seek |
|---|---|---|
| `colare` | material/liquid passes through cloth, sieve, or filter | filter/cloth/container and a named filtrate or residue; repeated filtering stage |
| `exprimere` | pressure applied to soaked/softened material to extract juice/liquid | explicit pressure, squeezing, pressing, wringing; extracted juice |
| `dissolvere/liquefacere` | solid becomes dissolved or liquid under a solvent/heat | solvent or heat as cause; solid-to-liquid transformation; no necessary filter |
| non-operation / other | biological, anatomical, astronomical, or diagram-label function | stable occurrence in labels/diagram descriptions without process syntax |

## 4. Current result

- The historical distinction between filtering and squeezing is real and useful.
- The f75–f82 lch- cluster belongs to biological, not recipe, pages.
- lch- also occurs outside that cluster, so section specificity must be checked before assigning a single gloss.
- No current evidence selects colare over exprimere or dissolvere.
- The previous H69 statement that lch- is especially frequent in f75r–f82r is correct as a location observation, but it is not evidence that these lines describe recipes or filtration.

## 5. Next falsifiable step

Build separate occurrence profiles for lch- by manuscript section, Currier language, hand, and text type; then compare the contexts of the biological occurrences against other recurring root families. Only after that should recipe-operation semantics be tested against herbal pages. Exclude diagram labels and uncertain token readings in a sensitivity pass. Do not assign a gloss from raw co-occurrence alone.
