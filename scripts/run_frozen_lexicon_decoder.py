"""Apply a frozen, explicitly provisional semantic lexicon to held-out folios.

This is a candidate reader, not a validated translation. It never learns
meanings from the holdout and abstains on forms it cannot parse.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from voynich.ivtff import load_ivtff, words_of
from kircher.blind_reader import deterministic_folio_split, EXCLUDED_FOLIOS

SOURCE = Path("data/ZL3b-n.txt")
OUT = Path("results/frozen-lexicon-decoder")

# Frozen candidates from the existing research protocol. Question marks are
# intentional: these meanings are hypotheses, not established translations.
ROOTS = {
    "qok": ("варить", "strongest_candidate"),
    "ch": ("тереть/растирать", "provisional"),
    "sh": ("растворять", "provisional"),
    "ot": ("смешивать/смешать", "provisional"),
    "ok": ("класть/помещать", "provisional"),
    "qot": ("давать", "provisional"),
    "lch": (None, "unread"),
}
ROOT_ORDER = sorted(ROOTS, key=len, reverse=True)

# Longest suffix wins. These labels preserve the current hypothesis but do
# not silently turn a morphological analogy into a certain translation.
SUFFIXES = {
    "eedy": ("passive_candidate", "provisional"),
    "edy": ("passive_candidate", "provisional"),
    "ody": ("passive_variant_candidate", "provisional"),
    "eey": ("Latin_infinitive_candidate", "provisional"),
    "ain": ("MHG_infinitive_candidate", "provisional"),
    "aiin": ("MHG_infinitive_candidate", "provisional"),
    "chy": ("action_noun_candidate", "provisional"),
    "ar": ("action_noun_candidate", "provisional"),
    "eol": ("product_noun_candidate", "provisional"),
    "eor": ("product_noun_candidate", "provisional"),
    "ol": ("product_noun_candidate", "provisional"),
    "or": ("product_noun_candidate", "provisional"),
    "os": ("product_noun_candidate", "provisional"),
    "ey": ("nominal_candidate", "provisional"),
    "y": ("participle_candidate", "provisional"),
    "al": ("unresolved_ending", "unresolved"),
    "am": ("unresolved_ending", "unresolved"),
}
SUFFIX_ORDER = sorted(SUFFIXES, key=len, reverse=True)


def parse_word(word: str) -> dict:
    root = next((r for r in ROOT_ORDER if word.startswith(r) and len(word) > len(r)), None)
    if root is None:
        return {
            "word": word, "root": None, "root_gloss": None, "root_status": "unparsed",
            "suffix": None, "morphology": None, "reading": None,
            "status": "abstain_no_candidate_root",
        }

    remainder = word[len(root):]
    suffix = next((s for s in SUFFIX_ORDER if remainder.endswith(s) and len(remainder) > len(s)), None)
    gloss, root_status = ROOTS[root]
    if suffix is None:
        return {
            "word": word, "root": root, "root_gloss": gloss, "root_status": root_status,
            "suffix": None, "morphology": "unresolved_stem_extension",
            "reading": gloss, "status": "partial_root_only" if gloss else "abstain_unread_root",
        }

    morphology, suffix_status = SUFFIXES[suffix]
    if gloss is None or suffix_status == "unresolved":
        reading = None
        status = "abstain_unresolved_component"
    else:
        reading = f"{gloss} [{morphology}]"
        status = "candidate_parse_not_translation"
    return {
        "word": word, "root": root, "root_gloss": gloss, "root_status": root_status,
        "suffix": suffix, "morphology": morphology, "reading": reading, "status": status,
    }


def main() -> None:
    raw = SOURCE.read_bytes()
    loci = load_ivtff(SOURCE)
    train_pages, holdout_pages, split_meta = deterministic_folio_split(loci)
    holdout = set(holdout_pages)
    counts = Counter()
    statuses = Counter()
    rows = []
    line_rows = []

    for locus in loci:
        if locus.page not in holdout:
            continue
        words = words_of(locus.text, "split")
        parsed = [parse_word(w) for w in words]
        for item in parsed:
            counts[item["word"]] += 1
            statuses[item["status"]] += 1
            rows.append({
                "folio": locus.page, "locus": locus.locus, **item,
            })
        line_rows.append({
            "folio": locus.page,
            "locus": locus.locus,
            "source_words": words,
            "candidate_readings": [p["reading"] for p in parsed],
            "statuses": [p["status"] for p in parsed],
        })

    total = sum(counts.values())
    parsed_n = sum(v for k, v in statuses.items() if k == "candidate_parse_not_translation")
    root_only_n = statuses["partial_root_only"]
    summary = {
        "experiment": "frozen_lexicon_candidate_reader",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "train_folios": len(train_pages),
        "holdout_folios": len(holdout_pages),
        "excluded_folios": sorted(EXCLUDED_FOLIOS),
        "holdout_tokens": total,
        "candidate_morphological_parses": parsed_n,
        "partial_root_only": root_only_n,
        "abstentions": total - parsed_n - root_only_n,
        "status_counts": dict(statuses),
        "frozen_root_candidates": ROOTS,
        "frozen_suffix_candidates": SUFFIXES,
        "split_metadata": split_meta,
        "interpretation": (
            "Candidate glosses are not validated translations. This run applies "
            "the frozen hypothesis to unseen folios; it does not tune the lexicon, "
            "measure semantic accuracy, or prove that the manuscript is a recipe text."
        ),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "holdout_word_readings.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["folio", "locus", "word"])
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "holdout_line_readings.json").write_text(
        json.dumps(line_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
