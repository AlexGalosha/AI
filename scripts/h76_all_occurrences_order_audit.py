#!/usr/bin/env python3
"""H76: audit all occurrences and within-line order of frozen Voynich root candidates."""
from __future__ import annotations
import collections
import itertools
import re
from pathlib import Path

SOURCE = Path("data/ZL3b-n.txt")
OUT = Path("results/kircher/h76_all_occurrences_order_audit.md")
ROOTS = ("ch", "ot", "lch", "qot")
TAG = re.compile(r"<[^>]*>")
BRACE = re.compile(r"\{[^}]*\}")
BRACKET = re.compile(r"\[[^]]*\]")
WORD = re.compile(r"[a-z]+")
FOLIO = re.compile(r"^<([^>.]+)>")

def clean_text(s: str) -> str:
    s = TAG.sub(" ", s)
    s = BRACE.sub(" ", s)
    s = BRACKET.sub(" ", s)
    return s.replace("!", " ").replace("?", " ").replace("%", " ").replace("$", " ")

def main() -> None:
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    current_folio = None
    records = []
    tagged_line_count = 0
    empty_tagged_line_count = 0
    for raw in lines:
        if raw.startswith("<") and "." not in raw.split(">", 1)[0]:
            m = FOLIO.match(raw)
            if m:
                current_folio = m.group(1)
            continue
        if not raw.startswith("<") or ">" not in raw or current_folio is None:
            continue
        tag, body = raw.split(">", 1)
        if not re.match(r"<f\d+[rv]\.\d+", tag):
            continue
        tagged_line_count += 1
        line_id = tag[1:]
        words = WORD.findall(clean_text(body).lower())
        if words:
            records.append((current_folio, line_id, words))
        else:
            empty_tagged_line_count += 1

    line_presence = collections.Counter()
    token_counts = collections.Counter()
    folio_presence = collections.defaultdict(collections.Counter)
    order_counts = collections.Counter()
    pair_precedence = collections.Counter()
    all_four = 0
    exact_order_lines = []
    triple_ch_ot_lch = 0
    triple_ot_lch_qot = 0

    for folio, line_id, words in records:
        positions = {}
        for idx, w in enumerate(words):
            for root in ROOTS:
                if w.startswith(root):
                    token_counts[root] += 1
                    positions.setdefault(root, idx)
        present = [r for r in ROOTS if r in positions]
        for root in present:
            line_presence[root] += 1
            folio_presence[folio][root] += 1
        for a, b in itertools.combinations(present, 2):
            if positions[a] < positions[b]:
                pair_precedence[(a, b)] += 1
            else:
                pair_precedence[(b, a)] += 1
        if len(present) == 4:
            all_four += 1
            order = tuple(sorted(ROOTS, key=lambda r: positions[r]))
            order_counts[order] += 1
            if order == ROOTS:
                exact_order_lines.append((folio, line_id, words))
        if all(r in positions for r in ("ch", "ot", "lch")):
            triple_ch_ot_lch += 1
        if all(r in positions for r in ("ot", "lch", "qot")):
            triple_ot_lch_qot += 1

    total_lines = len(records)
    expected = all_four / 24 if all_four else 0
    out = [
        "# H76 — All-occurrence and within-line order audit",
        "",
        "**Status:** descriptive corpus audit; no semantic gloss is assumed true.",
        "**Corpus:** data/ZL3b-n.txt, IVTFF Eva 2.0 M5, branch experiment/blind-reader-v1.",
        "**Frozen prefixes:** ch, ot, lch, qot (same candidate families as H74/H75).",
        "",
        "## Parsing and counting",
        "",
        f"- Tagged IVTFF text lines: **{tagged_line_count:,}**.",
        f"- Tagged lines with at least one parsed word: **{total_lines:,}**; empty/annotation-only tagged lines: **{empty_tagged_line_count:,}**.",
        "- A token belongs to a family when its normalized EVA word begins with that literal prefix.",
        "- Each family's first occurrence in a line determines its within-line order. Repeated tokens are counted separately in token totals, but once per line in line-presence/order totals.",
        "- This is a prefix-family audit, not a validated morphological segmentation.",
        "",
        "## All occurrences",
        "",
        "| Candidate family | Token occurrences | Lines containing family |",
        "|---|---:|---:|",
    ]
    for root in ROOTS:
        out.append(f"| {root}- | {token_counts[root]:,} | {line_presence[root]:,} |")
    out += [
        "",
        "## Pairwise precedence on lines containing both families",
        "",
        "Counts below are based on first occurrence within each line; they are not restricted to lines containing all four families.",
        "",
        "| Earlier → later | Lines | Reverse order |",
        "|---|---:|---:|",
    ]
    for a, b in itertools.combinations(ROOTS, 2):
        ab = pair_precedence[(a, b)]
        ba = pair_precedence[(b, a)]
        out.append(f"| {a} → {b} | {ab:,} | {b} → {a}: {ba:,} |")
    out += [
        "",
        "## Four-family order",
        "",
        f"- Lines containing all four families: **{all_four}**.",
        f"- Simple equal-order reference: {expected:.2f} lines per each of 24 orders. This is descriptive only, not a formal null model.",
        f"- Candidate order ch → ot → lch → qot: **{order_counts[ROOTS]}** lines.",
        "",
        "| First-occurrence order | Lines |",
        "|---|---:|",
    ]
    for order, count in order_counts.most_common():
        out.append(f"| {' → '.join(order)} | {count} |")
    out += [
        "",
        "## Three-family coverage",
        "",
        f"- Lines containing ch, ot, and lch, regardless of order: **{triple_ch_ot_lch}**.",
        f"- Lines containing ot, lch, and qot, regardless of order: **{triple_ot_lch_qot}**.",
        "",
        "## Candidate-order line(s)",
        "",
    ]
    if exact_order_lines:
        for folio, line_id, words in exact_order_lines:
            out.append(f"- {line_id} ({folio}):")
            out.append("  " + ".".join(words))
    else:
        out.append("- None.")
    out += [
        "",
        "## Folio distribution",
        "",
        "| Folio | ch | ot | lch | qot |",
        "|---|---:|---:|---:|---:|",
    ]
    for folio in sorted(folio_presence, key=lambda x: (int(re.search(r"\d+", x).group()), x[-1])):
        c = folio_presence[folio]
        out.append(f"| {folio} | {c['ch']} | {c['ot']} | {c['lch']} | {c['qot']} |")
    out += [
        "",
        "## Cross-audit discrepancies",
        "",
        "- H76 literal-prefix extraction gives 310 lch-initial tokens. Earlier H72 reported 316 and H69 reported 309 under different extraction paths. This six-token spread (H72 vs H76) is unresolved; do not merge these counts. It may reflect markup/uncertainty handling or tokenization differences.",
        "- H74 cited 4,438 parsed lines; H76 now distinguishes all tagged lines from lines with parsed words so that the denominator can be reconciled explicitly.",
        "",
        "## Interpretation limits",
        "",
        "- Prefix occurrence is not proof of a root or a word meaning.",
        "- Pairwise precedence can be driven by section, line type, or high-frequency tokens.",
        "- The 24-order equal-frequency reference is not a formal null model.",
        "- H74's discovered f116r.16 match is not an independent holdout; it is reported only if the literal scan reproduces it.",
        "- A positive result would justify a stronger controlled test, not a translation. A weak or inconsistent result should downgrade the sequence hypothesis.",
        "",
        "## Reproducibility",
        "",
        "Run: python scripts/h76_all_occurrences_order_audit.py",
        "The script writes this report from the checked-in IVTFF source file.",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
