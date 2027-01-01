"""H8: профиль межсловного сцепления (edge coupling) за пределами y|q.

Гипотеза зарегистрирована в docs/HYPOTHESES.md (H8) до запуска.
Метрика: пары (последний глиф слова i, первый глиф слова i+1) в строке;
exp — среднее по 200 перестановкам порядка слов внутри строк (внутрисловная
структура сохраняется, межсловная разрушается); lift = log2((obs+1)/(exp+1))
для пар с obs >= 20.

Предсказания:
  П1: число пар |lift|>=1.5 в MS > 95-й перцентиль того же числа на
      перестановочных нулях (exp для нуля j исключает сам ноль j:
      exp_other = (N*exp_all - obs_j)/(N-1)).
  П2: корреляция lift(MS) с lift(champion chain_positional k=3, gain=0.585,
      n_sim=217) по топ-30 пар MS; <0.5 -> скалярный obe не отражает структуру.
  П3 (описательно): топ-пары концентрируются на конечных y/n/d и начальных q/o.

Выход: results/kircher/edge_coupling.{json,md}, предпросмотр результатов.
Запуск: .venv/bin/python scripts/edge_coupling.py
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.corpus import load_lines  # noqa: E402
from kircher.hypotheses.base import GenContext  # noqa: E402
from kircher.hypotheses.generators import ChainPositional, GlyphMarkov  # noqa: E402
from voynich.ivtff import glyphs_of  # noqa: E402

OUT = ROOT / "results/kircher"
ZL = ROOT / "data/raw/ZL3b-n.txt"
PERMS = 200
OBS_MIN = 20
SEED = 20261231


def edge_pairs(lines: list[list[str]], glyph_fn=glyphs_of) -> Counter:
    c: Counter = Counter()
    for line in lines:
        prev = None
        for w in line:
            gs = glyph_fn(w)
            if not gs:
                continue
            if prev is not None:
                c[(prev, gs[0])] += 1
            prev = gs[-1]
    return c


def perm_null(lines: list[list[str]], rng: random.Random) -> Counter:
    c: Counter = Counter()
    for line in lines:
        ws = [w for w in line if glyphs_of(w)]
        rng.shuffle(ws)
        prev = None
        for w in ws:
            gs = glyphs_of(w)
            if prev is not None:
                c[(prev, gs[0])] += 1
            prev = gs[-1]
    return c


def lifts(obs: Counter, exp: Counter) -> dict[tuple[str, str], float]:
    return {k: math.log2((v + 1) / (exp.get(k, 0.0) + 1)) for k, v in obs.items() if v >= OBS_MIN}


def corr(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)) or 1e-12
    return num / den


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    _, lines = load_lines(ZL)
    fit_lines = lines[: len(lines) // 2]
    hold_lines = lines[len(lines) // 2:]
    n_hold = sum(len(line) for line in hold_lines)

    obs = edge_pairs(lines)
    print(f"межсловных пар в MS: {sum(obs.values())}, уникальных: {len(obs)}")

    rng = random.Random(SEED)
    perms = [perm_null(lines, random.Random(SEED + i)) for i in range(PERMS)]
    exp_all = Counter()
    for pc in perms:
        exp_all.update(pc)
    for k in exp_all:
        exp_all[k] /= PERMS

    L = lifts(obs, exp_all)
    ms_count = sum(1 for v in L.values() if abs(v) >= 1.5)

    # нули: exp исключает сам ноль
    null_counts = []
    for j, pc in enumerate(perms):
        exp_j = {k: (PERMS * exp_all[k] - v) / (PERMS - 1) for k, v in pc.items()}
        Lj = {k: math.log2((v + 1) / (exp_j.get(k, 0.0) + 1)) for k, v in pc.items() if v >= OBS_MIN}
        null_counts.append(sum(1 for v in Lj.values() if abs(v) >= 1.5))
    null_counts.sort()
    p95 = null_counts[int(0.95 * PERMS)]
    rank = sum(1 for c in null_counts if c >= ms_count) / PERMS
    p1_ok = ms_count > p95
    print(f"П1: MS пар |lift|>=1.5: {ms_count}; нули: медиана {null_counts[PERMS//2]}, "
          f"p95 {p95}, p = {rank:.3f}")

    top30 = sorted(L.items(), key=lambda kv: -kv[1])[:30]

    # champion chain_positional
    gc = Counter(g for line in fit_lines for w in line for g in glyphs_of(w))
    tot = sum(gc.values()) or 1
    ctx = GenContext(
        n_tokens=n_hold, line_lengths=[len(l) for l in lines], seed=SEED,
        fit_lines=fit_lines, hold_lines=hold_lines,
        glyph_unigrams={k: v / tot for k, v in gc.items()},
        word_lengths=[len(glyphs_of(w)) for line in fit_lines for w in line])
    champ = ChainPositional({"k": 3, "gain": 0.585, "n_sim": 217})
    champ_lines = champ.generate(GenContext(**{**ctx.__dict__, "seed": 777}))
    obs_ch = edge_pairs(champ_lines)
    exp_ch = Counter()
    prng = random.Random(20270101)
    for i in range(50):
        exp_ch.update(perm_null(champ_lines, random.Random(SEED + 1000 + i)))
    for k in exp_ch:
        exp_ch[k] /= 50
    L_ch = lifts(obs_ch, exp_ch) if obs_ch else {}

    gm = GlyphMarkov({"k": 2, "cross_space": 0})
    gm_lines = gm.generate(GenContext(**{**ctx.__dict__, "seed": 888}))
    obs_gm = edge_pairs(gm_lines)
    exp_gm = Counter()
    for i in range(50):
        exp_gm.update(perm_null(gm_lines, random.Random(SEED + 2000 + i)))
    for k in exp_gm:
        exp_gm[k] /= 50
    L_gm = lifts(obs_gm, exp_gm) if obs_gm else {}

    xs = [L.get(k, 0.0) for k, _ in top30]
    ys_ch = [L_ch.get(k, math.log2(1 / (exp_ch.get(k, 0.0) + 1))) if obs_ch else 0.0 for k, _ in top30]
    ys_gm = [L_gm.get(k, math.log2(1 / (exp_gm.get(k, 0.0) + 1))) if obs_gm else 0.0 for k, _ in top30]
    r_ch = corr(xs, ys_ch)
    r_gm = corr(xs, ys_gm)
    p2_ok = r_ch < 0.5
    print(f"П2: corr(MS, champion) по топ-30 = {r_ch:.3f}; corr(MS, GlyphMarkov0) = {r_gm:.3f}")

    # П3 описательно
    fin = Counter(k[0] for k, _ in top30)
    init = Counter(k[1] for k, _ in top30)

    res = {
        "registration": "docs/HYPOTHESES.md H8 (до запуска)",
        "n_pairs": sum(obs.values()), "n_unique": len(obs),
        "obs_min": OBS_MIN, "perms": PERMS,
        "p1": {"ms_count": ms_count, "null_median": null_counts[PERMS // 2],
               "null_p95": p95, "p_rank": round(rank, 4), "ok": p1_ok},
        "p2": {"corr_champion_top30": round(r_ch, 3), "corr_gm0_top30": round(r_gm, 3),
               "ok_structure_not_reproduced": p2_ok},
        "p3": {"final_glyphs": dict(fin), "initial_glyphs": dict(init)},
        "top30": [{"pair": f"{a}|{b}", "obs": obs[(a, b)],
                   "exp": round(exp_all.get((a, b), 0.0), 2),
                   "lift_ms": round(L.get((a, b), 0.0), 2),
                   "lift_champ": round(ys_ch[i], 2), "lift_gm0": round(ys_gm[i], 2)}
                  for i, ((a, b), _) in enumerate(top30)],
    }
    (OUT / "edge_coupling.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                            encoding="utf-8")

    md = ["# H8: профиль межсловного сцепления (edge coupling)", "",
          f"Пар через пробел: {res['n_pairs']} ({res['n_unique']} уникальных);",
          f"exp — 200 перестановок порядка слов внутри строк; lift по парям с obs≥{OBS_MIN}.", "",
          "## П1. Глобальность сцепления", "",
          f"- MS: пар с |lift|≥1.5: **{ms_count}**; перестановочные нули: медиана "
          f"{null_counts[PERMS // 2]}, p95 {p95}; ранговый p = {rank:.4f} → "
          f"{'✅ предсказание выполнено' if p1_ok else '❌ не выполнено'}.", "",
          "## П2. Воспроизводит ли чемпион структуру", "",
          f"- corr(lift_MS, lift_champion) по топ-30: **{r_ch:.3f}** "
          f"({'<0.5: скалярный obe не отражает структуру' if p2_ok else '≥0.5: структура воспроизводится'});",
          f"- corr(lift_MS, lift_GlyphMarkov0): {r_gm:.3f} (база без переноса контекста).", "",
          "## Топ-30 пар MS", "",
          "| пара | obs | exp | lift(MS) | lift(champion) | lift(GM0) |", "|---|---:|---:|---:|---:|---:|"]
    md += [f"| `{r['pair']}` | {r['obs']} | {r['exp']} | {r['lift_ms']} | {r['lift_champ']} | {r['lift_gm0']} |"
           for r in res["top30"]]
    md += ["", f"## П3 (описательно)", "",
           f"- конечные глифы топ-пар: {dict(fin.most_common())};",
           f"- начальные глифы топ-пар: {dict(init.most_common())}."]
    (OUT / "edge_coupling.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:20]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
