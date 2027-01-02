# H74 — Recipe-sequence comparison: historical operations vs Voynich candidate roots

**Status:** exploratory sequence audit; not a decipherment.  
**Corpus:** `data/ZL3b-n.txt`, IVTFF Eva 2.0 M 5, branch `experiment/blind-reader-v1`.  
**Question:** does the proposed operation sequence `ch → ot → lch → qot` occur in Voynich lines in a way comparable to independently attested 15th-century recipes?

## 1. Independent historical sequence witnesses

### Cambridge UL MS Dd.6.29, f.25r (first half of 15th century)

The catalogue gives a full Middle English transcription of a remedy:

- wash herbs clean;
- crush them well in a mortar;
- add bark dust;
- “temper” them with stale ale;
- “strayne” them;
- give the patient a saucerful daily while fasting.

The sequence directly attests the operational chain:

**wash → grind/crush → add → mix/temper → strain → administer**

The manuscript is a medical miscellany copied by several hands in the first half of the 15th century; the recipe collection is largely Middle English with some Latin. The catalogue supplies both transcription and translation.

### Cambridge, St John's College MS B.15, f.1:48v (later 15th-century hand)

A skin ointment recipe says to scrape and wash roots, stamp them in a pan with butter, boil them together, then “drawe them thorow a strayner”, discard the dregs, and keep the oil.

Sequence:

**prepare/wash → grind/stamp → combine → boil → strain → discard residue → store filtrate**

### Cambridge, St John's College MS B.15, f.1:51r

A rue oil recipe says to mix rue with butter, boil it gently in oil, add fresh rue, boil again, then another recipe macerates poplar buds in oil for nine days, boils it down to one third, and “coule it thour a cloth”, discarding the dregs and keeping the oil.

Sequence:

**mix → boil → add → boil again → (macerate) → reduce by boiling → strain → discard residue → retain oil**

These are genuine operational sequences, not word lists. They show that straining commonly follows grinding, mixing, or boiling, but its position depends on the recipe.

## 2. Corpus probe

A literal token-prefix scan was run over 4,438 parsed text lines. Prefix families were counted exactly as written: `ch-`, `ot-`, `lch-`, `qot-`, `qok-`. A line counts as ordered if at least one token from each family occurs in that order; intervening tokens are allowed.

| Candidate sequence | Whole corpus lines | Recipe/starred section lines |
|---|---:|---:|
| `ch → ot → lch → qot` | 1 | 1 |
| `ch → ot → lch` | 16 | 12 |
| `ot → lch → qot` | 5 | 4 |
| `ch → lch → qot` | 18 | 8 |
| `qok → ch → ot → lch` | 8 | 5 |
| `ch → ot → lch → qok` | 2 | 2 |

The only full four-part line in the exact historical order under the user's proposed glosses is:

**f116r line 16:**  
`dar chedy sheedy otal al lchedy shcthy qotey dain otar otarar opam`

The relevant ordered tokens are `chedy → otal → lchedy → qotey`.

This is a noteworthy lead because it matches the historical chain “crush → temper/mix → strain → give”. However, it is **one line**, and the roots were selected before the scan based on the user's hypotheses. It is not independent validation.

## 3. Negative and cautionary findings

- The full `ch → ot → lch → qot` sequence occurs only **once in 4,438 parsed lines**. This is too sparse to claim a recurring recipe syntax.
- Among the 18 lines containing all four candidate families, the exact order `ch → ot → lch → qot` appears once; several competing orders also occur. The sequence is not a stable grammar across the corpus.
- The three-part subsequences are more frequent, but this can arise from the high baseline frequency of these prefixes and flexible token order.
- In some lines, token segmentation contains editorial marks or uncertain readings; this scan does not normalize or resolve them.
- Prefix-family matching is deliberately permissive: it does not prove that every `ch-` token has the same lemma, nor that `ot-`, `lch-`, and `qot-` are verbs.
- Recipe-section line grouping here uses folio ranges f58 and f103–f116. It is an exploratory location filter, not a semantic annotation.

## 4. Interpretation

This is the first concrete bridge between an independently attested 15th-century operational sequence and a Voynich line under the proposed candidate readings:

- `ch` ≈ crush/grind;
- `ot` ≈ temper/mix;
- `lch` ≈ strain/filter;
- `qot` ≈ give/administer.

But the bridge currently rests on **one matching line**. It is a hypothesis worth preserving, not evidence strong enough to confirm the readings.

The result also puts pressure on the user's candidate `qot ← dare`: the verb “give” is a plausible final operation in the Cambridge remedy, but the Voynich line does not independently establish that `qot` means “give”. Other recipe sequences could use the same token family for a different grammatical role.

## 5. Next discriminating test

Do not search only for the one desired sequence. Build a blind, preregistered sequence test:

1. Freeze the four glosses and their permitted morphological variants before looking at more pages.
2. Select a holdout set of recipe folios not used to formulate the candidate meanings.
3. Extract all ordered operation sequences from dated 14th–15th-century recipes, including negative examples and alternative orders.
4. Compare the observed Voynich token-order distribution with:
   - the predicted operation order;
   - all competing permutations;
   - within-line shuffled controls;
   - non-recipe Voynich sections.
5. Score whole sequences and context, not isolated matches. Allow abstention and report all mismatches.

A valid positive result must be repeated across independent folios and must outperform competing gloss assignments. If it does not, reject or revise the mapping.

## References

- Cambridge UL MS Dd.6.29, f.25r, first-half-15th-century medical miscellany and full recipe transcription: https://medieval.lib.cam.ac.uk/catalogue/University%20Library/MS-DD-00006-00029
- Cambridge, St John's College MS B.15, f.1:48v and f.1:51r, late-15th-century recipes: https://medieval.lib.cam.ac.uk/catalogue/St%20John%27s/MS-SJC-B-00015
- CoReMA, *Cooking Recipes of the Middle Ages*, manuscript collection and transcription portal: https://gams.uni-graz.at/context%3Acorema
