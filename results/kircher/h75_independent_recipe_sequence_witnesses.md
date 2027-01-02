# H75 — Independent historical witnesses for the proposed operation sequence

Date: 2027-01-02  
Branch: experiment/blind-reader-v1  
Status: lexical/semantic evidence; not a decipherment result

## Question

Does the candidate sequence previously observed in Voynich f116r.16,

`ch → ot → lch → qot`

(hypothesized as grind/pound → mix/temper → strain/filter → give/administer),

resemble real recipe syntax in independent late-medieval sources?

This report does **not** retest the Voynich line scan and does not call the result blind. The sequence was already noticed in H74, so it is treated as a discovery requiring external corroboration, not as a preregistered prediction.

## Independent historical witnesses

### 1. Cambridge University Library, MS Dd.6.29, f.25r

The Cambridge catalogue dates the relevant medical recipe additions to several 15th-century hands and supplies a full transcription. The recipe says:

- wash the herbs clean;
- `bray þan in a morter wel`;
- add bark dust;
- `temper hem vp with staale ale`;
- `strayne þam`;
- `ȝif þe seke to drinke` daily while fasting.

This is a direct Middle English witness to the complete functional order **pound → temper/mix → strain → give**. It is especially relevant because the text is a medical prescription, not merely a culinary analogy.

Catalogue and transcription: https://medieval.lib.cam.ac.uk/catalogue/University%20Library/MS-DD-00006-00029

### 2. Cambridge University Library, MS Dd.4.44, f.38v

The catalogue transcription of a rosemary remedy says:

`Take þe flouris and bray hem a litill and bynd and sethe hem in vater ... and yif þe sek to drink`.

This gives **pound → boil/prepare → give**, supporting the general recipe grammar but not the complete four-operation chain.

Catalogue: https://medieval.lib.cam.ac.uk/catalogue/University%20Library/MS-DD-00004-00044

### 3. Harley MS 279, c.1430s, recipe “Coleys”

The British Library catalogue dates Harley MS 279 to the 1430s. A published transcription of its Coleys recipe has:

- boil the capon;
- `bray hym in a morter`;
- `tempere hym wyth the same brothe`;
- `strayne hym þorw a straynoure`;
- continue preparation and serve forth.

This independently confirms the adjacent **pound → temper → strain** sequence in a culinary context. It does not contain the medical imperative “give to the sick”, so it is not a full match for qot=dare.

British Library catalogue: https://searcharchives.bl.uk/catalog/040-002046107  
Transcription and editorial translation: https://giveitforth.blogspot.com/2019/05/harleian-ms-279-ab-1430-xxvj-coleys.html

### 4. Anonimo Mediano, late 14th–early 15th century, recipe “Sumaco”

The AtLiTeG digital corpus gives a full transcription of a recipe that says to grind sumac in a mortar, temper it with cold water, strain it through a straining cloth, reserve the first filtrate, then later add that reserved filtrate. This is another independent witness for **grind → temper → strain**, with explicit handling of the filtrate.

Digital corpus: https://corpus.atliteg.org/opera/anonimo-mediano/86

## Result

The historical operation order itself is not unusual or contrived. At least one independent 15th-century medical prescription (CUL MS Dd.6.29 f.25r) explicitly contains the full functional sequence pound → temper → strain → give. A separate 1430s cookery manuscript (Harley MS 279) and the Anonimo Mediano recipe independently attest the first three operations in that order.

This strengthens the **historical plausibility of the proposed semantic chain**, especially the idea that a short recipe line could encode a sequence of operations.

It does **not** establish that:
- EVA `ch` means *terere/pistare*;
- `ot` means *temperare/miscere*;
- `lch` means *colare/filtrare*;
- `qot` means *dare*;
- f116r.16 is correctly translated;
- the Voynich text is a recipe or that the same order is productive throughout the manuscript.

The match remains one Voynich line out of the 4,438 lines counted in H74. The candidate mapping was not independently learned from the historical witnesses and then blindly tested; the H74 match preceded this comparison.

## Next discriminating test

Do not search for more lines matching the same four-token order alone. Instead:

1. Freeze the four lexical hypotheses and their allowed morphological variants.
2. Build a small, independently annotated corpus of 15th-century recipes, recording ordered operations and whether each step is optional.
3. On the Voynich side, count all occurrences of the four candidate families on preselected folios, not only lines that happen to contain all four.
4. Compare the observed order against competing orders and against a null model preserving each family's frequency and line length.
5. Require replication on folios not used in H74. If no replication appears, downgrade the sequence hypothesis rather than adding ad hoc variants.

## Sources and evidence level

The Cambridge and British Library catalogue records are institutional manuscript descriptions. The Middle English transcriptions are supplied by the Cambridge catalogue; the Harley MS 279 transcription is an editorial secondary presentation. AtLiTeG is a scholarly digital corpus. These are witnesses to period recipe vocabulary and operation order, not to the Voynich readings themselves.
