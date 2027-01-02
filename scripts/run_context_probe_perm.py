"""Run v3 within-folio permutation-null contextual probe."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from voynich.ivtff import load_ivtff
from kircher.context_probe_perm import run_permutation_probe

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/ZL3b-n.txt")
    parser.add_argument("--output", default="results/context-probe-v3")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--permutations", type=int, default=100)
    args = parser.parse_args()
    source = Path(args.input)
    raw = source.read_bytes()
    loci = load_ivtff(source)
    result = run_permutation_probe(loci, n_folds=args.folds, permutations=args.permutations)
    report = {"corpus_sha256": hashlib.sha256(raw).hexdigest(), "parser_variant": 0, "result": result}
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "counts": result["counts"],
        "observed_joint_gain_vs_markov_bits": result["observed_joint_gain_vs_markov_bits"],
        "permutation_null": result["permutation_null"],
        "folds": result["folds"],
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
