"""Считает метрики для рукописи (ZL3b) и контролей; сравнивает: где ZL3b относительно распределения контролей.

Выход: results/controls/metrics.json (все значения), results/controls/summary.md (таблица).
Для каждого контроля — 5 вариантов (разные seed / окна); для каждого признака:
  среднее и разброс по вариантам, z = (ZL − среднее)/разброс, и доля вариантов, которые ZL превосходит.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voynich.ivtff import glyphs_of  # noqa: E402
from voynich.metrics import metrics  # noqa: E402

GEN = ROOT / "data" / "generated"
OUT = ROOT / "results" / "controls"

GROUPS = {
    "naibbe_la": ("naibbe_la_{k}.txt", glyphs_of, "шифр Naibbe поверх латыни"),
    "naibbe_it": ("naibbe_it_{k}.txt", glyphs_of, "шифр Naibbe поверх итальянского"),
    "markov_zl": ("markov_zl_{k}.txt", glyphs_of, "цепь Маркова 2-го порядка, обученная на ZL3b"),
    "shuffle_zl": ("shuffle_zl_{k}.txt", glyphs_of, "слова ZL3b перемешаны"),
    "rugg_zl": ("rugg_zl_{k}.txt", glyphs_of, "упрощённая решётка Кардано (Rugg), фрагменты из ZL3b"),
    "copymod_zl": ("copymod_zl_{k}.txt", glyphs_of, "копирование с мутацией (упрощённо, Timm & Schinner)"),
    "plain_la": ("plain_la_{k}.txt", list, "естественная латынь (буквы)"),
    "plain_it": ("plain_it_{k}.txt", list, "естественный итальянский (буквы)"),
}
N = 5

FEATURES = [
    "ttr", "mattr_500", "hapax_share_of_types", "zipf_slope_top1000", "mean_word_glyphs",
    "word_len_entropy_bits", "word_entropy_bits", "word_cond_entropy_bits_H(w|prev)",
    "glyph_entropy_bits", "glyph_cond_entropy_bits_H(g|prev)",
    "junction_yq_ratio", "cond_yq_ratio", "share_end_y", "share_start_q", "immediate_repeat_share",
]


def read_lines(path: Path) -> list[list[str]]:
    return [l.split() for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    zl = metrics(read_lines(GEN / "zl3b.txt"), glyphs_of)
    results: dict = {"ZL3b": zl, "controls": {}}
    for name, (pattern, gfn, desc) in GROUPS.items():
        runs = []
        for k in range(N):
            runs.append(metrics(read_lines(GEN / pattern.format(k=k)), gfn))
        summary = {"description": desc, "runs": runs, "stats": {}}
        for f in FEATURES:
            vals = [r[f] for r in runs if r.get(f) is not None]
            if not vals:
                continue
            mu = statistics.mean(vals)
            sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
            z = (zl[f] - mu) / sd if sd > 0 and zl.get(f) is not None else None
            summary["stats"][f] = {
                "mean": round(mu, 4), "sd": round(sd, 4),
                "zl": zl.get(f), "z_zl": round(z, 2) if z is not None else None,
            }
        results["controls"][name] = summary
    (OUT / "metrics.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- таблица в markdown
    cols = list(GROUPS)
    lines = ["| признак | ZL3b | " + " | ".join(cols) + " |", "|---" * (len(cols) + 2) + "|"]
    for f in FEATURES:
        row = [f, f"{zl[f]}"]
        for c in cols:
            st = results["controls"][c]["stats"].get(f)
            row.append("—" if not st else f"{st['mean']} ± {st['sd']} (z={st['z_zl']})")
        lines.append("| " + " | ".join(row) + " |")
    md = "# Рукопись (ZL3b) против контролей\n\n" + \
         "Значения контролей: среднее ± разброс по 5 вариантам; z = (ZL3b − среднее) / разброс.\n\n" + \
         "\n".join(lines) + "\n\n" + \
         "\n".join(f"- **{c}**: {results['controls'][c]['description']}" for c in cols) + "\n"
    (OUT / "summary.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
