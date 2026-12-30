"""Независимая проверка заявления incrediblecrab о стыке `-y` | `q-` (S22; YQ-MECHANISM-PROTOCOL.md).

Вход: таблица 2×2 по типам соединений, которую пишет их скрипт `scripts/yq_mechanism.py`.
Подготовка (клон вне git, в data/external/):
  git clone --depth 1 https://github.com/incrediblecrab/voynich-manuscript data/external/incrediblecrab
  cd data/external/incrediblecrab && python3 scripts/yq_mechanism.py
Их скрипт воспроизводит R = 4.07 / 8.84 / 1.13 / 1.18 / 1.37 (Currier B) и 2.00 (Currier A).

Считаем две величины по тем же данным:
  R         = P(q-начало | y-конец) / P(q-начало | не-y): отношение условных частот (как у них);
  obs/exp   = P(y,q) / (P(y)·P(q)) внутри типа: независимость, без деления на одну из условных частот.
Интервалы — мультиномиальный бутстрэп по парам. Страницы в их таблице не сохранены, поэтому
кластеризация по страницам не учтена: интервалы занижены.

Выход: results/external/incrediblecrab_yq.md и .json
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data" / "external" / "incrediblecrab" / "data" / "index" / "yq-junctions.csv"
OUT = ROOT / "results" / "external"
SEED = 20261230
BOOT = 2000


def stats(cells: np.ndarray) -> tuple[float, float, float, float]:
    """cells: [y->q, y->other, other->q, other->other]. Возвращает R, obs/exp, P(y-конец), P(q-начало)."""
    a, b, c, d = (float(x) for x in cells)
    n = a + b + c + d
    py = (a + b) / n if n else float("nan")
    pq = (a + c) / n if n else float("nan")
    r = (a / (a + b)) / (c / (c + d)) if (a + b) and (c + d) and c else float("nan")
    oe = a * n / ((a + b) * (a + c)) if (a + b) and (a + c) else float("nan")
    return r, oe, py, pq


def boot_ci(cells: np.ndarray, rng: np.random.Generator, idx: int) -> list[float]:
    n = int(cells.sum())
    p = cells / n
    draws = rng.multinomial(n, p, size=BOOT)
    vals = np.array([stats(d)[idx] for d in draws], dtype=float)
    vals = vals[~np.isnan(vals)]
    return [round(float(np.percentile(vals, 2.5)), 2), round(float(np.percentile(vals, 97.5)), 2)]


def main(csv_path: Path = DEFAULT_CSV) -> None:
    if not csv_path.exists():
        raise SystemExit(f"Нет файла {csv_path}: см. инструкцию в начале скрипта.")
    rng = np.random.default_rng(SEED)
    rows = []
    for r in csv.DictReader(csv_path.open(encoding="utf-8")):
        cells = np.array([int(r["y_then_q"]), int(r["y_then_other"]),
                          int(r["other_then_q"]), int(r["other_then_other"])])
        R, oe, py, pq = stats(cells)
        rows.append({
            "currier": r["currier"], "junction": r["junction"], "pairs": int(cells.sum()),
            "y_then_q": int(cells[0]), "R": round(R, 2), "R_ci95_their_bootstrap": [float(r["boot_lo95"]), float(r["boot_hi95"])],
            "obs_exp": round(oe, 2), "obs_exp_ci95": boot_ci(cells, rng, 1),
            "share_y_end": round(py, 3), "share_q_start": round(pq, 3),
            "P_q_given_y": round(cells[0] / (cells[0] + cells[1]), 3) if cells[0] + cells[1] else None,
        })
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "incrediblecrab_yq.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Заявление incrediblecrab о стыке `-y`|`q-` (S22): R и независимость", "",
             "R — их величина (отношение условных частот). obs/exp — P(y,q)/(P(y)·P(q)) внутри типа. "
             "Интервалы: бутстрэп по парам, без кластеризации по страницам (занижены).", "",
             "| Currier | Тип соединения | Пары | y→q | R (их) | obs/exp [95%] | доля y-концов | доля q-начал | P(q\\|y) |",
             "|---|---|---:|---:|---:|---|---:|---:|---:|"]
    for x in rows:
        lines.append(f"| {x['currier']} | {x['junction']} | {x['pairs']} | {x['y_then_q']} | {x['R']} | "
                     f"{x['obs_exp']} [{x['obs_exp_ci95'][0]}–{x['obs_exp_ci95'][1]}] | {x['share_y_end']} | "
                     f"{x['share_q_start']} | {x['P_q_given_y']} |")
    (OUT / "incrediblecrab_yq.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
