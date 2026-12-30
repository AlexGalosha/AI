"""Стык y|q внутри строки без слов на «qo» (предрегистрация: docs/JUNCTION_YQ.md).

T0: obs/exp на полных данных (ZL3b, пары внутри строки).
T1: то же без пар, где второе слово начинается на «qo».
T2: перемешивание слов внутри каждой строки (200 прогонов).
Неопределённость: бутстрэп по страницам (2000), 95% перцентильный интервал.
Выход: results/junction/yq_qo.{md,json}
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voynich.ivtff import load_ivtff, words_of  # noqa: E402
from junction_check import ratio, cond_ratio  # noqa: E402

SEED = 20261230
BOOT = 2000
SHUF = 200
THR = 1.2


def line_lists(loci):
    """Список строк (слова) с меткой страницы; пустые строки отбрасываются."""
    out = []
    for l in loci:
        ws = words_of(l.text)
        if ws:
            out.append((l.page, ws))
    return out


def pairs_of(lines, drop_qo: bool):
    pairs = []
    for _, ws in lines:
        for a, b in zip(ws, ws[1:]):
            if drop_qo and b.startswith("qo"):
                continue
            pairs.append((a, b))
    return pairs


def stat(lines, drop_qo: bool):
    p = pairs_of(lines, drop_qo)
    r = ratio(p)
    c = cond_ratio(p)
    return r.get("ratio"), c.get("ratio"), len(p)


def bootstrap(lines, drop_qo: bool, rng: random.Random):
    pages = defaultdict(list)
    for pg, ws in lines:
        pages[pg].append((pg, ws))
    keys = list(pages.keys())
    vals = []
    for _ in range(BOOT):
        sample = []
        for _ in keys:
            sample += pages[rng.choice(keys)]
        r, _, _ = stat(sample, drop_qo)
        if r is not None:
            vals.append(r)
    vals.sort()
    lo = vals[int(0.025 * len(vals))]
    hi = vals[int(0.975 * len(vals)) - 1]
    return lo, hi


def shuffled_lines(lines, rng: random.Random):
    out = []
    for pg, ws in lines:
        w2 = list(ws)
        rng.shuffle(w2)
        out.append((pg, w2))
    return out


def main():
    loci = load_ivtff(ROOT / "data/raw/ZL3b-n.txt")
    lines = line_lists(loci)
    rng = random.Random(SEED)
    res = {"lines": len(lines)}

    r0, c0, n0 = stat(lines, drop_qo=False)
    lo0, hi0 = bootstrap(lines, False, rng)
    res["T0"] = {"ratio": r0, "cond": c0, "pairs": n0, "ci95": [lo0, hi0]}

    r1, c1, n1 = stat(lines, drop_qo=True)
    lo1, hi1 = bootstrap(lines, True, rng)
    res["T1"] = {"ratio": r1, "cond": c1, "pairs": n1, "ci95": [lo1, hi1]}

    shuf = []
    for _ in range(SHUF):
        r, _, _ = stat(shuffled_lines(lines, rng), drop_qo=False)
        shuf.append(r)
    shuf.sort()
    res["T2"] = {"mean": round(sum(shuf) / len(shuf), 3), "p2.5": shuf[int(0.025 * SHUF)],
                 "p97.5": shuf[int(0.975 * SHUF) - 1], "runs": SHUF}

    # Дополнение после запуска (post hoc): контроль с тем же удалением «qo», что и T1.
    # T2 даёт около 1.16, а не 1.0: внутристрочный состав сдвигает ожидание. Сравнивать с T2b честнее.
    shuf_qo = []
    for _ in range(SHUF):
        r, _, _ = stat(shuffled_lines(lines, rng), drop_qo=True)
        shuf_qo.append(r)
    shuf_qo.sort()
    res["T2b_post_hoc"] = {"mean": round(sum(shuf_qo) / len(shuf_qo), 3), "p2.5": shuf_qo[int(0.025 * SHUF)],
                           "p97.5": shuf_qo[int(0.975 * SHUF) - 1], "runs": SHUF}
    res["excess_T0"] = round(r0 / res["T2"]["mean"], 3)
    res["excess_T1_vs_T2b"] = round(r1 / res["T2b_post_hoc"]["mean"], 3)

    # Количество слов на «qo» и доля пар с ними
    qo_words = sum(1 for _, ws in lines for w in ws if w.startswith("qo"))
    total_words = sum(len(ws) for _, ws in lines)
    res["qo_share_words"] = round(qo_words / total_words, 4)

    # Решение по предрегистрации
    if lo1 > THR:
        verdict = "структурный"
    elif lo1 <= THR or (lo1 <= 1.0 <= hi1):
        verdict = "лексический"
    else:
        verdict = "смешанный"
    res["verdict"] = verdict
    res["P1_ok"] = abs(r0 - 1.79) <= 0.02
    res["P2_ok"] = 1.0 <= r1 <= 1.2 or (lo1 <= 1.0 <= hi1)
    res["P3_ok"] = res["T2"]["p2.5"] <= 1.0 <= res["T2"]["p97.5"]

    (ROOT / "results/junction").mkdir(parents=True, exist_ok=True)
    json.dump(res, open(ROOT / "results/junction/yq_qo.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    md = ["# Стык y|q внутри строки без «qo» (ZL3b)", "",
          "| Тест | obs/exp | 95% интервал (страницы) | условная версия | пар |",
          "|---|---:|---|---:|---:|",
          f"| T0 полные данные | {r0} | {lo0:.3f}–{hi0:.3f} | {c0} | {n0} |",
          f"| T1 без пар с «qo» | {r1} | {lo1:.3f}–{hi1:.3f} | {c1} | {n1} |",
          f"| T2 перемешивание внутри строк (среднее, 2.5–97.5%) | {res['T2']['mean']} | "
          f"{res['T2']['p2.5']}–{res['T2']['p97.5']} | — | — |",
          f"| T2b (post hoc) перемешивание + удаление «qo» | {res['T2b_post_hoc']['mean']} | "
          f"{res['T2b_post_hoc']['p2.5']}–{res['T2b_post_hoc']['p97.5']} | — | — |",
          "", f"Доля слов на «qo»: {res['qo_share_words']}.",
          f"Избыток над своим контролем (post hoc): T0 / T2 = {res['excess_T0']}; "
          f"T1 / T2b = {res['excess_T1_vs_T2b']}.", "",
          "## Предсказания", "",
          f"- P1 (T0 ≈ 1.79): {'выполнено' if res['P1_ok'] else 'не выполнено'}",
          f"- P2 (T1 в 1.0–1.2 или интервал содержит 1.0): {'выполнено' if res['P2_ok'] else 'не выполнено'}",
          f"- P3 (T2 покрывает 1.0): {'выполнено' if res['P3_ok'] else 'не выполнено'}",
          "", f"## Решение по предрегистрации: {verdict}"]
    (ROOT / "results/junction/yq_qo.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
