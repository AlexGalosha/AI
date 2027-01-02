"""Direct corpus test of a manuscript-wide glyph inventory.

Uses whole-folio train/holdout split. Tests whether the same observed EVA glyph
inventory is shared across the manuscript and Currier A/B strata, and whether
held-out folios introduce glyphs absent from training. This is a necessary
inventory check only; it cannot identify plaintext symbols or prove a cipher.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from voynich.ivtff import glyphs_of, load_ivtff, words_of
from kircher.blind_reader import deterministic_folio_split, EXCLUDED_FOLIOS

UNKNOWN = {"?", "*", "!", "'"}


def inventory_for(loci, pages, currier=None, include_extended=True):
    counts = Counter()
    pages_by_glyph = defaultdict(set)
    token_count = 0
    for locus in loci:
        if locus.page not in pages:
            continue
        if currier is not None and locus.currier != currier:
            continue
        for word in words_of(locus.text, "split"):
            for glyph in glyphs_of(word):
                if glyph in UNKNOWN:
                    continue
                if not include_extended and glyph.startswith("@"):
                    continue
                counts[glyph] += 1
                pages_by_glyph[glyph].add(locus.page)
                token_count += 1
    return counts, pages_by_glyph, token_count


def compare(train, holdout):
    train_counts, train_pages, train_n = train
    test_counts, test_pages, test_n = holdout
    train_set, test_set = set(train_counts), set(test_counts)
    union = train_set | test_set
    intersection = train_set & test_set
    return {
        "train_glyph_types": len(train_set),
        "holdout_glyph_types": len(test_set),
        "shared_glyph_types": len(intersection),
        "train_only_glyphs": sorted(train_set - test_set),
        "holdout_only_glyphs": sorted(test_set - train_set),
        "holdout_type_coverage_from_train": len(intersection) / len(test_set) if test_set else None,
        "jaccard": len(intersection) / len(union) if union else None,
        "train_glyph_tokens": train_n,
        "holdout_glyph_tokens": test_n,
        "holdout_unseen_glyph_token_count": sum(n for g, n in test_counts.items() if g not in train_set),
        "holdout_unseen_glyph_token_rate": (
            sum(n for g, n in test_counts.items() if g not in train_set) / test_n
            if test_n else None
        ),
        "holdout_only_glyph_page_counts": {
            g: len(test_pages.get(g, set())) for g in sorted(test_set - train_set)
        },
        "train_glyph_page_counts": {
            g: len(train_pages.get(g, set())) for g in sorted(train_set)
        },
    }


def main():
    source = Path("data/ZL3b-n.txt")
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, split_meta = deterministic_folio_split(loci)
    train_pages, holdout_pages = set(train_pages), set(holdout_pages)

    global_result = compare(
        inventory_for(loci, train_pages),
        inventory_for(loci, holdout_pages),
    )
    strata = {}
    core_strata = {}
    for currier in ("A", "B", None):
        label = "all" if currier is None else currier
        strata[label] = compare(
            inventory_for(loci, train_pages, currier),
            inventory_for(loci, holdout_pages, currier),
        )
        core_strata[label] = compare(
            inventory_for(loci, train_pages, currier, include_extended=False),
            inventory_for(loci, holdout_pages, currier, include_extended=False),
        )

    per_hand = {}
    hands = sorted({l.hand for l in loci if l.hand})
    for hand in hands:
        train_filtered = [l for l in loci if l.hand == hand]
        per_hand[hand] = compare(
            inventory_for(train_filtered, train_pages),
            inventory_for(train_filtered, holdout_pages),
        )

    report = {
        "experiment": "global_glyph_inventory_holdout",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "split": {
            "train_folios": len(train_pages),
            "holdout_folios": len(holdout_pages),
            "excluded_folios": sorted(EXCLUDED_FOLIOS),
            "train_folios_list": sorted(train_pages),
            "holdout_folios_list": sorted(holdout_pages),
            "metadata": split_meta,
        },
        "global": global_result,
        "currier_strata_including_extended_codes": strata,
        "core_eva_strata_excluding_at_codes": core_strata,
        "hand_strata": per_hand,
        "interpretation_limits": [
            "A shared observed glyph inventory is compatible with many languages, ciphers, and non-linguistic systems.",
            "A zero unseen-glyph rate supports inventory stability, not a shared plaintext alphabet or a decipherment.",
            "Different strata can have different frequencies while sharing the same inventory.",
            "This experiment does not test the previous-word/previous-line permutation rule.",
        ],
    }
    out = Path("results/global-glyph-inventory/report.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": report["experiment"],
        "corpus_sha256": report["corpus_sha256"],
        "split": {k: v for k, v in report["split"].items() if not k.endswith("_list") and k != "metadata"},
        "global": {k: v for k, v in global_result.items() if k not in ("train_glyph_page_counts", "holdout_only_glyph_page_counts")},
        "currier_A_all_codes": {k: v for k, v in strata["A"].items() if k not in ("train_glyph_page_counts", "holdout_only_glyph_page_counts")},
        "currier_B_all_codes": {k: v for k, v in strata["B"].items() if k not in ("train_glyph_page_counts", "holdout_only_glyph_page_counts")},
        "core_eva_all": {k: v for k, v in core_strata["all"].items() if k not in ("train_glyph_page_counts", "holdout_only_glyph_page_counts")},
        "core_eva_A": {k: v for k, v in core_strata["A"].items() if k not in ("train_glyph_page_counts", "holdout_only_glyph_page_counts")},
        "core_eva_B": {k: v for k, v in core_strata["B"].items() if k not in ("train_glyph_page_counts", "holdout_only_glyph_page_counts")},
        "output": str(out),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
