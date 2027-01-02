"""Run the v1 blind morphology probe on the checked-in IVTFF corpus."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from voynich.ivtff import load_ivtff, words_of
from kircher.blind_reader import (
    EXCLUDED_FOLIOS,
    BlindReader,
    deterministic_folio_split,
    evaluate,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/ZL3b-n.txt")
    parser.add_argument("--output", default="results/blind-reader-v1")
    args = parser.parse_args()

    source = Path(args.input)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, strata = deterministic_folio_split(loci)
    train_set, holdout_set = set(train_pages), set(holdout_pages)

    train_loci = [x for x in loci if x.page in train_set]
    holdout_loci = [x for x in loci if x.page in holdout_set]
    excluded_present = sorted({x.page for x in loci} & set(EXCLUDED_FOLIOS))

    # Train vocabulary is used only for a transparent exact-word baseline.
    train_words = [w for x in train_loci for w in words_of(x.text, "split")]
    train_vocab = set(train_words)

    reader = BlindReader().fit(train_loci)
    metrics = evaluate(reader, holdout_loci)

    holdout_words = [
        (x.page, x.locus, word)
        for x in holdout_loci
        for word in words_of(x.text, "split")
    ]
    exact_seen = sum(word in train_vocab for _, _, word in holdout_words)
    exact_metrics = {
        "tokens": len(holdout_words),
        "seen_in_train": exact_seen,
        "unseen_in_train": len(holdout_words) - exact_seen,
        "seen_token_rate": exact_seen / len(holdout_words) if holdout_words else 0.0,
        "warning": "Lexical recurrence baseline only; not a decipherment score.",
    }

    predictions_path = output / "holdout_predictions.csv"
    with predictions_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["page", "locus", "word", "status", "root_glyphs",
                         "suffix_glyphs", "evidence_score"])
        for page, locus_id, word in holdout_words:
            parsed = reader.parse_word(word)
            writer.writerow([
                page, locus_id, word, parsed.status,
                "".join(parsed.root or ()),
                "".join(parsed.suffix or ""),
                f"{parsed.confidence:.4f}",
            ])

    report = {
        "experiment": "blind-reader-v1",
        "corpus_file": str(source),
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "parser_variant": 0,
        "split": {
            "method": "deterministic SHA-256 by whole folio, stratified by joint $I/$L",
            "holdout_share_target": 0.20,
            "salt": "voynich-blind-reader-v1",
            "train_pages": train_pages,
            "holdout_pages": holdout_pages,
            "excluded_pages": excluded_present,
            "strata": strata,
        },
        "counts": {
            "all_loci": len(loci),
            "train_loci": len(train_loci),
            "holdout_loci": len(holdout_loci),
            "train_pages": len(train_pages),
            "holdout_pages": len(holdout_pages),
            "train_word_tokens": len(train_words),
            "holdout_word_tokens": len(holdout_words),
        },
        "reader": reader.manifest(),
        "reader_metrics": metrics,
        "exact_word_recurrence_baseline": exact_metrics,
        "interpretation": [
            "This is an exploratory morphology segmentation probe, not semantic translation.",
            "Coverage is not accuracy; no independent gold-standard segmentation is available.",
            "The existing user hypothesis about context-dependent glyph permutations is not tested by this suffix baseline.",
        ],
    }
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "report": str(output / "report.json"),
        "predictions": str(predictions_path),
        "counts": report["counts"],
        "reader_metrics": metrics,
        "exact_word_recurrence_baseline": exact_metrics,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
