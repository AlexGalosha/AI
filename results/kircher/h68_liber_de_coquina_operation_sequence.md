# H68 — Cross-check of recipe-operation vocabulary in the early-14th-century Liber de coquina

Date: 2027-01-02  
Branch: experiment/blind-reader-v1

## Scope and caution

This is an earlier control, not a 15th-century source: *Liber de coquina* A is catalogued as a Neapolitan recipe manuscript dated 1308–1314 (Paris, BnF, lat. 7131). It is useful because it independently attests the same Latin operational vocabulary that appears in the late-15th-century Lanfranc witness. It must not be counted as another 15th-century hit.

Digital edition: https://corpus.atliteg.org/opera/liber-de-coquina-a/93  
Full transcription: https://corpus.atliteg.org/testi/liber-de-coquina-a/93

## Exact clauses

### De sumac (recipe 11; fol. 97v)
- `tere fortiter` — grind strongly.
- `distempera cum aqua frigida` — mix/temper with cold water.
- `cola cum stamina vel seta` — strain through a cloth or silk.
- `primam colaturam reserva` — reserve the first strained liquid.
- `fac bullire` — make it boil.
- `pone ibi colaturam sumac` — put the sumac filtrate in it.

This single recipe contains the complete sequence: grind → temper with liquid → strain → reserve the filtrate → boil → add the filtrate.

### Aliter de mustardo (recipe 14)
- `colatur per stamina` — let it be strained through cloth.
- `fortiter tere` — grind strongly.
- `distemperando cum ... musto` — tempering with must.
- `misceantur` — let them be mixed.

### Other examples
- `pistandum` — to be pounded (recipe 22, chickpeas).
- `pone ad coquendum` — put on to cook.
- `pistatis in mortario` — pounded in a mortar.
- `bullita` / `bullire` — boiled / to boil.

## What this adds to the Voynich candidate search

1. **`lch` → `colare/colatur`:** this is now independently attested in both a 1308–1314 recipe manuscript and the 1498 Lanfranc Latin witness. In *Liber de coquina*, `colatur`, `colatura`, and `cola` are explicitly tied to passing a liquid through cloth and reserving the filtrate. This strongly validates the historical semantic field, not the glyph mapping.
2. **`ch` → `terere`:** `tere fortiter` occurs as a concrete operation on sumac and spices, and `pistatis in mortario` supplies a related pounding form. This confirms that `terere` is a real recipe verb, while `pistare` is a neighbouring verb family.
3. **`ot` → `temperare`:** `distempera` and `distemperando` occur with explicit liquid complements. This is stronger than a generic gloss “mix”: it describes bringing ingredients into a workable suspension/consistency.
4. **`qok` → `coquere`:** `fac bullire` and `pone ad coquendum` show that boiling and cooking are expressed by distinct but overlapping verbs.
5. **`ok` → `ponere/mittere`:** `pone ibi colaturam` shows placement/addition in the exact procedural sequence.
6. These forms occur together in an actual recipe, which is more useful than isolated dictionary equivalences. The next corpus-side comparison should test whether the Voynich candidates occupy analogous positions: material → operation → liquid/medium → filtration → subsequent heating/addition.

## Combined source assessment

| Semantic operation | Early-14th-c Liber de coquina | 1498 Lanfranc witness | Current Voynich candidate |
|---|---|---|---|
| Grind | `tere fortiter` | `teri`, `terendorum`, `pista` | `ch` (semantic field only) |
| Temper/mix | `distempera`, `distemperando` | `distempera`, `distemperentur` | `ot` (semantic field only) |
| Strain | `cola`, `colatur`, `colatura` | `cola`, `colentur`, `colatura` | `lch` (promising semantic candidate) |
| Boil/cook | `bullire`, `coquendum` | `bullire`, `coque` | `qok` (semantic field only) |
| Put/add | `pone` | `pone`, `ponatur` | `ok` (semantic field only) |

## Decision

The lexical research now has independent period witnesses for five operation families. This is enough to stop collecting generic synonyms for those five and move to the harder discriminating question: do the Voynich word families appear in the same functional sequence and with compatible arguments? The next work should be focused on exact Voynich contexts and independent ingredient/measure vocabulary, not another round of generic operation-word searching.
