"""Run the train-only context prediction probe on the blind folio split."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from voynich.ivtff import load_ivtff
from kircher.blind_reader import deterministic_folio_split, EXCLUDED_FOLIOS
from kircher.context_probe import extract_events, run_context_probe


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/ZL3b-n.txt")
    parser.add_argument("--output", default="results/context-probe-v1")
    args = parser.parse_args()

    source = Path(args.input)
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, strata = deterministic_folio_split(loci)
    train_set, holdout_set = set(train_pages), set(holdout_pages)
    train_loci = [x for x in loci if x.page in train_set]
    holdout_loci = [x for x in loci if x.page in holdout_set]
    train_events = extract_events(train_loci)
    holdout_events = extract_events(holdout_loci)
    metrics = run_context_probe(train_events, holdout_events)

    report = {
        "experiment": "context-probe-v1",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "split": {
            "method": "same deterministic whole-folio SHA-256 split as blind-reader-v1",
            "train_pages": train_pages,
            "holdout_pages": holdout_pages,
            "excluded_pages": sorted({x.page for x in loci} & set(EXCLUDED_FOLIOS)),
            "strata": strata,
        },
        "counts": {
            "train_events": len(train_events),
            "holdout_events": len(holdout_events),
            "train_pages": len(train_pages),
            "holdout_pages": len(holdout_pages),
        },
        "metrics": metrics,
    }
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "report": str(output / "report.json"),
        "counts": report["counts"],
        "metrics": metrics,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
