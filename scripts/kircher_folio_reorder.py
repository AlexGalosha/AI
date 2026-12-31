"""Устойчивость батареи к переплетению (пункт 3 из итогов прогона KIRCHER).

Направление Layfield–Davis 2026: тетрадь рукописи, вероятно, собрана не в
исходном порядке (сингулионы). Проверяем: зависят ли метрики нашей батареи от
порядка фолио. Если нет — вывод о вилке «стык vs лексика» устойчив к будущим
пересборкам корпуса; если да — метрики надо пересчитывать на пересобранном
порядке.

Метод (упрощение LSA Layfield–Davis, «жадная цепочка»):
  1. Вектор фолио = профиль глифовых биграмм внутри слов + гистограмма длин слов.
  2. Жадная цепочка: от f1r каждый раз присоединяем ближайший неиспользованный
     фолио (косинусная близость) — правдоподобная «исходная» последовательность.
  3. Метрики батареи на трёх порядках фолио: исходном, цепочке, случайных
     перестановках (10 вариантов).

Выход: results/kircher/reorder.json, results/kircher/reorder.md
Запуск: .venv/bin/python scripts/kircher_folio_reorder.py
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.signatures import signature_of_lines  # noqa: E402
from kircher.tests.battery import mean_signature  # noqa: E402
from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402

SEED = 20261231
N_SHUFFLES = 10
KEYS = ["junction_obe", "mattr_500", "hapax_share_of_types", "mean_word_glyphs",
        "word_cond_entropy_bits_H(w|prev)", "zipf_slope_top1000", "immediate_repeat_share"]


def folio_lines(loci) -> dict[str, list[list[str]]]:
    out: dict[str, list[list[str]]] = {}
    for l in loci:
        ws = words_of(l.text, "split")
        if ws:
            out.setdefault(l.page, []).append(ws)
    return out


def folio_vector(lines: list[list[str]]) -> np.ndarray:
    bg = Counter()
    lens: Counter = Counter()
    for line in lines:
        for w in line:
            gs = glyphs_of(w)
            lens[len(gs)] += 1
            bg.update(zip(gs, gs[1:]))
    vec = {f"b_{a}|{b}": c for (a, b), c in bg.items()}
    vec.update({f"l_{n}": c for n, c in lens.items()})
    return vec


def cosine(a: dict, b: dict, idf: dict) -> float:
    keys = set(a) | set(b)
    num = sum(a.get(k, 0) * b.get(k, 0) * idf.get(k, 1.0) for k in keys)
    na = sum((a.get(k, 0) * idf.get(k, 1.0)) ** 2 for k in keys)
    nb = sum((b.get(k, 0) * idf.get(k, 1.0)) ** 2 for k in keys)
    if na == 0 or nb == 0:
        return 0.0
    return num / ((na ** 0.5) * (nb ** 0.5))


def greedy_order(folios: dict[str, list[list[str]]]) -> list[str]:
    vecs = {p: folio_vector(fl) for p, fl in folios.items()}
    df = Counter()
    for v in vecs.values():
        df.update(v.keys())
    idf = {k: float(np.log(len(vecs) / min(df[k], len(vecs))) + 1.0) for k in df}
    pages = sorted(vecs.keys())
    order = [pages[0]]
    unused = set(pages[1:])
    while unused:
        cur = vecs[order[-1]]
        best = max(unused, key=lambda p: cosine(cur, vecs[p], idf))
        order.append(best)
        unused.discard(best)
    return order


def metrics_for(folios: dict[str, list[list[str]]], order: list[str]) -> dict:
    lines = [line for p in order for line in folios[p]]
    return mean_signature([signature_of_lines(lines)])["metrics"]


def main() -> int:
    loci = load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")
    folios = folio_lines(loci)
    pages_sorted = sorted(folios.keys())
    greedy = greedy_order(folios)
    rng = random.Random(SEED)
    shuffles = []
    for _ in range(N_SHUFFLES):
        p = list(pages_sorted)
        rng.shuffle(p)
        shuffles.append(metrics_for(folios, p))

    orig = metrics_for(folios, pages_sorted)
    reordered = metrics_for(folios, greedy)

    rows = []
    for key in KEYS:
        vals = [s[key] for s in shuffles if s.get(key) is not None]
        o, r = orig.get(key), reordered.get(key)
        if o is None or r is None or not vals:
            continue
        mean_r = float(np.mean(vals))
        sd_r = float(np.std(vals)) or 1e-9
        z_re = (r - mean_r) / sd_r
        rows.append({"metric": key, "original": round(o, 4), "greedy_reorder": round(r, 4),
                     "random_mean": round(mean_r, 4), "random_sd": round(sd_r, 4),
                     "reorder_vs_random_z": round(z_re, 2),
                     "abs_shift": round(abs(r - o), 4),
                     "abs_shift_in_sd": round(abs(r - o) / sd_r, 2)})

    out_dir = ROOT / "results" / "kircher"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "reorder.json").write_text(
        json.dumps({"greedy_order_first20": greedy[:20], "rows": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    md = ["# Устойчивость батареи к порядку фолио (переплетение)", "",
          "Порядок фолио: исходный (транскрипция), жадная цепочка по глифовым биграммам",
          "(упрощение LSA Layfield–Davis 2026), случайные перестановки (%d)." % N_SHUFFLES, "",
          "| метрика | исходный | цепочка | случайные (среднее±sd) | сдвиг цепочки (в sd) |",
          "|---|---:|---:|---|---:|"]
    for r in rows:
        md.append(f"| {r['metric']} | {r['original']} | {r['greedy_reorder']} | "
                  f"{r['random_mean']}±{r['random_sd']} | {r['abs_shift_in_sd']} |")
    max_shift = max((r["abs_shift_in_sd"] for r in rows), default=0)
    md += ["", f"Максимальный сдвиг метрики при пересборке: **{max_shift:.2f} sd** случайного разброса.", ""]
    if max_shift < 1.0:
        md.append("Вывод: метрики батареи практически не зависят от порядка фолио — вывод о вилке")
        md.append("«стык vs лексика» устойчив к возможной пересборке тетради (Layfield–Davis 2026).")
    else:
        md.append("Вывод: часть метрик чувствительна к порядку фолио — при пересборке корпуса")
        md.append("цели батареи нужно пересчитывать (см. abs_shift_in_sd по каждой метрике).")
    (out_dir / "reorder.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
