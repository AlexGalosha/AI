"""Стык y|q по группам второго глифа (после «qo»). Предрегистрация: docs/JUNCTION_YQ_GROUPS.md.

Пары внутри строк ZL3b, без пар с вторым словом на «qo». Группа: первые два глифа второго слова
(q + следующий глиф). Берутся группы с n >= 30. Выход: results/junction/yq_groups.{md,json}
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402

SEED = 20261230
BOOT = 2000
PERM = 2000
NMIN = 30


def group_of(b: str) -> str:
    g = glyphs_of(b)
    return "".join(g[:2])


def build(loci):
    out = []
    for l in loci:
        ws = words_of(l.text)
        for a, b in zip(ws, ws[1:]):
            if b.startswith("qo"):
                continue
            out.append((l.page, a[-1:] == "y", b))
    return out


def stats(rows):
    """obs/exp по группам (только группы с n >= NMIN во всём наборе)."""
    N = len(rows)
    endy = sum(1 for _, y, _ in rows if y)
    n_g = Counter(group_of(b) for _, _, b in rows if b.startswith("q"))
    obs = Counter(group_of(b) for _, y, b in rows if y and b.startswith("q"))
    res = {}
    for g, ng in n_g.items():
        if ng < NMIN:
            continue
        exp = endy * ng / N
        res[g] = {"n": ng, "obs": obs.get(g, 0), "exp": exp, "ratio": (obs.get(g, 0) / exp) if exp else None}
    return res


def chi_stat(rows, groups):
    """Хи-квадрат-подобная статистика: сумма (набл − ожид)² / ожид по группам (y-конец × группа)."""
    N = len(rows)
    endy = sum(1 for _, y, _ in rows if y)
    tot = 0.0
    cnt_g = Counter(group_of(b) for _, _, b in rows if b.startswith("q"))
    obs_g = Counter(group_of(b) for _, y, b in rows if y and b.startswith("q"))
    for g in groups:
        ng = cnt_g.get(g, 0)
        exp = endy * ng / N
        if exp:
            tot += (obs_g.get(g, 0) - exp) ** 2 / exp
    return tot


def main():
    loci = load_ivtff(ROOT / "data/raw/ZL3b-n.txt")
    rows = build(loci)
    res_all = stats(rows)
    groups = sorted(res_all, key=lambda g: -res_all[g]["n"])

    # бутстрэп по страницам
    by_page = defaultdict(list)
    for r in rows:
        by_page[r[0]].append(r)
    pages = list(by_page)
    rng = random.Random(SEED)
    boots = {g: [] for g in groups}
    for _ in range(BOOT):
        sample = []
        for _ in pages:
            sample += by_page[rng.choice(pages)]
        st = stats(sample)
        for g in groups:
            if g in st and st[g]["ratio"] is not None:
                boots[g].append(st[g]["ratio"])
    ci = {}
    for g in groups:
        v = sorted(boots[g])
        ci[g] = (v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]) if v else (None, None)

    # перестановки метки «конец y» (группы сохраняются)
    obs_chi = chi_stat(rows, groups)
    ys = [y for _, y, _ in rows]
    bs = [b for _, _, b in rows]
    pages_rows = [p for p, _, _ in rows]
    greater = 0
    for _ in range(PERM):
        rng.shuffle(ys)
        perm_rows = list(zip(pages_rows, ys, bs))
        if chi_stat(perm_rows, groups) >= obs_chi:
            greater += 1
    p_het = (greater + 1) / (PERM + 1)

    lower_ok = sum(1 for g in groups if ci[g][0] is not None and ci[g][0] > 1.0)
    P1 = lower_ok >= 0.75 * len(groups)
    P2 = p_het < 0.05
    if len(groups) < 3:
        verdict = "не проверяемо: групп с n >= 30 меньше трёх (данных мало)"
        P1 = P2 = False
    elif P1:
        verdict = "общий эффект для класса q-слов"
    elif P2:
        verdict = "эффект зависит от группы (см. таблицу)"
    else:
        verdict = "группы слишком малы для вывода"

    res = {"groups": {g: {**res_all[g], "ci95": ci[g]} for g in groups},
           "chi_obs": round(obs_chi, 3), "p_heterogeneity": round(p_het, 4),
           "groups_lower_gt_1": lower_ok, "groups_total": len(groups),
           "P1_ok": P1, "P2_ok": P2, "verdict": verdict}
    (ROOT / "results/junction").mkdir(parents=True, exist_ok=True)
    json.dump(res, open(ROOT / "results/junction/yq_groups.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    md = ["# Стык y|q по группам второго глифа (ZL3b, без «qo»)", "",
          f"Групп с n ≥ {NMIN}: {len(groups)}. Гетерогенность: χ² = {res['chi_obs']}, p = {res['p_heterogeneity']} (перестановки).",
          f"Групп с нижней границей CI > 1.0: {lower_ok} из {len(groups)}.", "",
          "| группа | n | набл. | ожид. | obs/exp | 95% CI |", "|---|---:|---:|---:|---:|---|"]
    for g in groups:
        r = res_all[g]
        lo, hi = ci[g]
        md.append(f"| {g} | {r['n']} | {r['obs']} | {r['exp']:.1f} | {r['ratio']:.2f} | "
                  f"{lo:.2f}–{hi:.2f} |" if lo is not None else f"| {g} | {r['n']} | {r['obs']} | {r['exp']:.1f} | {r['ratio']:.2f} | — |")
    md += ["", "## Предсказания", "",
           f"- P1 (≥ 75% групп с нижней границей > 1.0): {'выполнено' if P1 else 'не выполнено'}",
           f"- P2 (p < 0.05 по гетерогенности): {'выполнено' if P2 else 'не выполнено'}",
           "", f"## Решение по предрегистрации: {verdict}"]
    (ROOT / "results/junction/yq_groups.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
