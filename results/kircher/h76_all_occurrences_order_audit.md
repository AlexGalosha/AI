# H76 — All-occurrence order audit of the four candidate roots

Date: 2027-01-02  
Branch: experiment/blind-reader-v1  
Run: https://github.com/AlexGalosha/AI/actions/runs/53321538644  
Artifact: h76-all-occurrence-order-audit (ID 18475726037)  
Script: scripts/h76_all_occurrences_order_audit.py

## Frozen hypothesis

The candidate semantic sequence remains unchanged:
- ch → pound/grind (broad candidate family: terere, pistare, contundere)
- ot → mix/temper (temperare, miscere)
- lch → strain/filter (colare/percolare; not yet securely distinguished from pressing)
- qot → give/administer (dare; still the weakest lexical assignment)

This audit tests ordering only. It does not assume these meanings are correct.

## Corpus extraction

Source: data/ZL3b-n.txt, IVTFF Eva 2.0 M5.

- 4,197 tagged IVTFF text lines.
- 4,188 lines yielded at least one parsed word; 9 tagged lines were annotation-only/empty under this parser.
- Literal-prefix token totals: ch 5,228; ot 1,836; lch 310; qot 1,017.
- Lines containing each family: ch 2,662; ot 1,299; lch 279; qot 801.

Important extraction discrepancy: H74 reported 4,438 parsed lines, while this reproducible script identifies 4,197 tagged lines (4,188 with parsed words). H72 reported 316 lch-initial tokens, H69 309, and H76 310. These differences remain unresolved. Do not combine the counts as if they were identical; the parser/tokenization path needs a separate reconciliation.

## Pairwise order

First occurrence within each line; denominator includes every line containing both families, not just lines containing all four.

| Pair | First order | Reverse |
|---|---:|---:|
| ch / ot | ch before ot: 521 | ot before ch: 306 |
| ch / lch | ch before lch: 134 | lch before ch: 72 |
| ch / qot | ch before qot: 310 | qot before ch: 245 |
| ot / lch | ot before lch: 39 | lch before ot: 51 |
| ot / qot | ot before qot: 148 | qot before ot: 168 |
| lch / qot | lch before qot: 30 | qot before lch: 34 |

The proposed sequence is not supported as a stable pairwise ordering: ch-before-ot is more common, but the predicted ot-before-lch and lch-before-qot directions are both less common than their reverses.

## All four families in one line

- 18 lines contain all four families.
- Only 1 line has first-occurrence order ch → ot → lch → qot.
- The other 17 lines are distributed among 13 different orders.
- The one matching line is f116r.16:
  dar.chedy.sheedy.otal.al.lchedy.shcthy.qotey.dain.otar.otarar.opam

Thus H74's exact sequence match is reproducible, but it is still a single line, not a recurring syntax pattern.

## Three-family coverage

- ch, ot, lch co-occur on 60 lines, regardless of order.
- ot, lch, qot co-occur on 28 lines, regardless of order.

## Interpretation

This is a mixed-to-negative result for the strong claim that these four candidate roots regularly occur in the order grind → mix → strain → give. The first pair (ch→ot) has a directional bias, but the two later transitions reverse more often than they follow the proposed order. The exact four-part order occurs once.

This does not disprove each individual lexical hypothesis. It does mean we must not present the four-root chain as a demonstrated recipe grammar. In particular, qot=dare remains unconfirmed and lch=colare remains an uncertain candidate.

## Historical control

A separate 15th-century Cambridge medical recipe in MS Dd.6.29, f.25r explicitly gives the order wash → pound in a mortar → temper with stale ale → strain → give to the sick. Cambridge MS Kk.6.6 contains a medical eye remedy in which ingredients are crushed, tempered with breast milk, then wrung through linen. These establish that such operation sequences existed in contemporary medical recipe language; they do not establish that the Voynich prefixes encode those verbs.

Sources:
- Cambridge UL MS Dd.6.29: https://medieval.lib.cam.ac.uk/catalogue/University%20Library/MS-DD-00006-00029
- Cambridge UL MS Kk.6.6: https://medieval.lib.cam.ac.uk/catalogue/University%20Library/MS-KK-00006-00006

## Decision and next step

Do not expand the semantic glosses to force more matches. Keep the four mappings as hypotheses, but downgrade the claim of a recurring ordered sequence.

Next useful research is lexical, not another unconstrained order scan: test whether each candidate root independently has a distinctive distribution compatible with its proposed verb class, and search 15th-century bilingual/medical glossaries for plausible sound/letter bridges. A candidate should be rejected if no plausible phonological or morphological bridge can be supplied.
