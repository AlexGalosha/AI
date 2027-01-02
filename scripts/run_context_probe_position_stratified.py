"""Run position-stratified permutation control for previous-word onset context."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from voynich.ivtff import load_ivtff
from kircher.context_probe_position import run_position_control


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/ZL3b-n.txt")
    parser.add_argument("--output", default="results/word-position-stratified-v1")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--permutations", type=int, default=500)
    args = parser.parse_args()
    source = Path(args.input)
    raw = source.read_bytes()
    loci = load_ivtff(source)
    result = run_position_control(
        loci, n_folds=args.folds, permutations=args.permutations,
        preserve_position_in_permutation=True,
    )
    report = {"corpus_sha256": hashlib.sha256(raw).hexdigest(),
              "parser_variant": 0, "result": result}
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
