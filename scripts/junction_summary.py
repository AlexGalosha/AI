"""Сводка стыка y|q по контролям: наблюдаемое/ожидаемое (junction obs/exp) рядом с cond_yq.

Читает results/controls/n5000/metrics.json и results/controls/n39017/metrics.json
(их пишет scripts/length_matched.py) и выводит results/controls/junction_summary.md.
Не пересчитывает метрики.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CTRL = ROOT / "results" / "controls"


def cell(stat: dict | None, key: str) -> str:
    if not stat or stat.get(key) is None:
        return "—"
    x = stat[key]
    return f"{x['mean']:.2f} ± {x['sd']:.2f}"


def main() -> None:
    lines = ["# Стык y|q: наблюдаемое/ожидаемое (junction obs/exp) и cond_yq", "",
             "Источник: `results/controls/n*/metrics.json` (`length_matched.py`). Среднее ± разброс по окнам.",
             "obs/exp = P(y,q)/(P(y)·P(q)) внутри строки: 1 — нет связи. cond_yq = P(q|y)/P(q|не-y).", ""]
    for n in (39017, 5000):
        d = json.loads((CTRL / f"n{n}" / "metrics.json").read_text(encoding="utf-8"))
        z = d["ZL3b"]
        lines += [f"## N = {n} (окон: {d['chunks']})", "",
                  "| Текст | junction obs/exp | cond_yq |", "|---|---|---|",
                  f"| ZL3b (рукопись) | {z['mean']['junction_yq_ratio']:.2f} ± {z['sd']['junction_yq_ratio']:.2f} | "
                  f"{z['mean']['cond_yq_ratio']:.2f} ± {z['sd']['cond_yq_ratio']:.2f} |"]
        for name, v in d["controls"].items():
            st = v.get("stats")
            lines.append(f"| {name} | {cell(st, 'junction_yq_ratio')} | {cell(st, 'cond_yq_ratio')} |")
        lines.append("")
    lines += ["Plain-латиница (`plain_la`) — без `y`, метрика не определена. Plain-итальянский нестабилен "
              "(разброс больше среднего), для вывода не используется.", ""]
    out = CTRL / "junction_summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
