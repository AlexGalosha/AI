"""Базовые статистики для транскрипции. Пишет results/baseline/<name>.json.

Запуск:  python scripts/baseline.py ZL3b-n.txt [--uncertain-spaces split|join]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voynich.ivtff import load_ivtff, words_of  # noqa: E402
from voynich.stats import currier_split, junction_stats, summarize, word_tokens  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--uncertain-spaces", default="split", choices=["split", "join"])
    args = ap.parse_args()

    src = ROOT / "data" / "raw" / args.file
    loci = load_ivtff(src)
    words = word_tokens(loci, args.uncertain_spaces)
    result = {
        "source": args.file,
        "uncertain_spaces": args.uncertain_spaces,
        "loci": len(loci),
        "pages": len({l.page for l in loci}),
        "overall": summarize(words),
        "currier": currier_split(loci),
        "junction_y_q": junction_stats(loci, args.uncertain_spaces),
    }
    out_dir = ROOT / "results" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"{Path(args.file).stem}_{args.uncertain_spaces}"
    (out_dir / f"{name}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    o = result["overall"]
    print(f"{name}: loci={result['loci']} pages={result['pages']} tokens={o['tokens']} types={o['types']} "
          f"TTR={o['ttr']} zipf={o['zipf_slope_top1000']} H_glyph={o['glyph_entropy_bits']} "
          f"H(next|prev)={o['glyph_cond_entropy_bits_H(next|prev)']}")
    print("  top:", ", ".join(f"{w}:{c}" for w, c in o["top20"][:10]))
    for lang in ("A", "B"):
        s = result["currier"][lang]
        print(f"  Currier {lang}: tokens={s['tokens']} types={s['types']} TTR={s['ttr']} zipf={s['zipf_slope_top1000']} "
              f"mean_len={s['mean_word_glyphs']} H={s['glyph_entropy_bits']}")
    print(f"  Jaccard(types A,B)={result['currier']['type_jaccard_A_B']}")
    j = result["junction_y_q"]
    print(f"  y|q junction: observed={j['pairs_y_then_q']} expected={j['expected_if_independent']} ratio={j['ratio_observed_over_expected']}")


if __name__ == "__main__":
    main()
