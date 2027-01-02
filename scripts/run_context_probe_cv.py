"""Run nested five-fold folio-blocked contextual prediction evaluation."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from voynich.ivtff import load_ivtff
from kircher.context_probe_cv import run_five_fold_probe


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/ZL3b-n.txt")
    parser.add_argument("--output", default="results/context-probe-v2")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--bootstrap", type=int, default=2000)
    args = parser.parse_args()

    source = Path(args.input)
    raw = source.read_bytes()
    loci = load_ivtff(source)
    result = run_five_fold_probe(loci, n_folds=args.folds,
                                 bootstrap_iterations=args.bootstrap)
    report = {
        "experiment": "context-probe-v2",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "parser_variant": 0,
        "result": result,
    }
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "report": str(output / "report.json"),
        "counts": result["counts"],
        "pooled_out_of_fold_log_loss_bits": result["pooled_out_of_fold_log_loss_bits"],
        "gains_bits": result["gains_bits"],
        "cluster_bootstrap_95ci": result["cluster_bootstrap_95ci"],
        "folds": result["folds"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
