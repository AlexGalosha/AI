"""Порядок 3 по глифам в разделе ботаники (разведочный тест).

Предрегистрация: docs/GRAMMAR.md, раздел 7 (записано до запуска).
Пороги и данные — как в scripts/botany_glyph.py (раздел 5 docs/GRAMMAR.md).

Новое правило порядка 3: (X1, X2, X3) -> Y, P >= 0.9, n >= 50, где (X2, X3) сам по себе
не даёт правила порядка 2. Внутрисловные: ни X1–X3, ни Y не равны границе "_".
Контроли: Марков порядка 2 (5 прогонов), Naibbe на латинском.
Выход: results/botany/glyph3.{md,json}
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
import botany_glyph as bgl  # noqa: E402
from voynich.ivtff import glyphs_of  # noqa: E402

F_MIN, N_RULE, N_HOLD_LEARN, N_HOLD_TEST = bgl.F_MIN, bgl.N_RULE, bgl.N_HOLD_LEARN, bgl.N_HOLD_TEST
SEED, RUNS, BOUND = bgl.SEED, bgl.RUNS, bgl.BOUND


def rules_k(seqs, k: int, n_min: int):
    """Правила порядка k: контекст длины k -> следующий глиф."""
    cnt = defaultdict(Counter)
    for s in seqs:
        for i in range(len(s) - k):
            cnt[tuple(s[i:i + k])][s[i + k]] += 1
    out = {}
    for ctx, c in cnt.items():
        n = sum(c.values())
        if n >= n_min:
            y, m = c.most_common(1)[0]
            if m / n >= F_MIN:
                out[ctx] = (y, n, m / n)
    return out


def new3(r2, r3):
    return {ctx: v for ctx, v in r3.items() if ctx[1:] not in r2}


def is_interior(ctx, y):
    return BOUND not in ctx and y != BOUND


def holdout3(seqs_by_page, learn_pages, test_pages):
    learn = [s for p, ss in seqs_by_page.items() if p in learn_pages for s in ss]
    test = [s for p, ss in seqs_by_page.items() if p in test_pages for s in ss]
    r2 = rules_k(learn, 2, N_HOLD_LEARN)
    r3 = new3(r2, rules_k(learn, 3, N_HOLD_LEARN))
    cnt = defaultdict(Counter)
    for s in test:
        for i in range(len(s) - 3):
            cnt[tuple(s[i:i + 3])][s[i + 3]] += 1
    kept = 0
    for ctx, (y, _, _) in r3.items():
        c = cnt[ctx]
        n = sum(c.values())
        if n >= N_HOLD_TEST and c.most_common(1)[0][0] == y and c[y] / n >= F_MIN:
            kept += 1
    return {"learned_new3": len(r3), "kept_new3": kept}


def summarize(seqs, pages, label, parity, pages_sorted):
    r2 = rules_k(seqs, 2, N_RULE)
    r3_all = rules_k(seqs, 3, N_RULE)
    n3 = new3(r2, r3_all)
    inter = {c: v for c, v in n3.items() if is_interior(c, v[0])}
    seqs_by_page = defaultdict(list)
    for s, p in zip(seqs, pages):
        seqs_by_page[p].append(s)
    tr = {p for p in pages_sorted if parity[p] == 0}
    te = {p for p in pages_sorted if parity[p] == 1}
    ho = holdout3(seqs_by_page, tr, te)
    return {"label": label, "rules2": len(r2), "rules3_all": len(r3_all), "new3": len(n3),
            "new3_interior": len(inter), "holdout": ho,
            "new3_list": {"".join(c) + "→" + v[0]: [v[1], round(v[2], 3), is_interior(c, v[0])]
                          for c, v in sorted(n3.items())}}


def main():
    lines, dropped, total = bgl.load_botany()
    pages_sorted = sorted({p for p, _ in lines})
    parity = {p: i % 2 for i, p in enumerate(pages_sorted)}
    real_lines = [bgl.to_stream(ws) for _, ws in lines]
    real_pages = [p for p, _ in lines]
    word_counts = [len(ws) for _, ws in lines]
    glyph_lengths = [len(s) for s in real_lines]

    res = {"params": {"F_MIN": F_MIN, "N_RULE": N_RULE, "N_HOLD_LEARN": N_HOLD_LEARN,
                      "N_HOLD_TEST": N_HOLD_TEST, "RUNS": RUNS, "SEED": SEED}}
    res["real"] = summarize(real_lines, real_pages, "реально", parity, pages_sorted)

    ctrl = {"markov2": [], "naibbe_la": []}
    for run in range(RUNS):
        rng = random.Random(SEED + 1000 + run)
        m2 = bgl.fit_markov(real_lines, 2)
        g2 = bgl.gen_markov(m2, glyph_lengths, 2, rng)
        ctrl["markov2"].append(summarize(g2, real_pages, f"markov2 run{run}", parity, pages_sorted))
    nb_words = bgl.bg.naibbe_lines(word_counts)
    nb = []
    for ws in nb_words:
        ws2 = [w for w in ws if w and all(x in bgl.STD for x in glyphs_of(w))]
        nb.append(bgl.to_stream(ws2))
    ctrl["naibbe_la"].append(summarize(nb, real_pages, "naibbe_la", parity, pages_sorted))
    res["controls"] = ctrl
    json.dump(res, open(ROOT / "results/botany/glyph3.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    def row(s):
        h = s["holdout"]
        keep = f"{h['kept_new3']}/{h['learned_new3']}" if h["learned_new3"] else "–"
        return f"| {s['label']} | {s['rules2']} | {s['rules3_all']} | {s['new3']} | {s['new3_interior']} | {keep} |"

    md = ["# Порядок 3 по глифам: разведочный тест", "",
          f"Пороги: P ≥ {F_MIN}, n ≥ {N_RULE}; перенос: обучение n ≥ {N_HOLD_LEARN}, проверка n ≥ {N_HOLD_TEST}.",
          "", "| Набор | правил порядка 2 | правил порядка 3 (всего) | новых порядка 3 | из них внутрисловных | перенос новых порядка 3 |",
          "|---|---:|---:|---:|---:|---:|", row(res["real"])]
    for k, runs in ctrl.items():
        for r in runs:
            md.append(row(r))
    md += ["", "## Новые правила порядка 3 в тексте", ""]
    if res["real"]["new3_list"]:
        md += ["| Правило | n | P | внутрисловное |", "|---|---:|---:|---|"]
        for k, v in res["real"]["new3_list"].items():
            md.append(f"| {k} | {v[0]} | {v[1]} | {'да' if v[2] else 'нет'} |")
    else:
        md.append("Нет.")
    (ROOT / "results/botany/glyph3.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:12]))


if __name__ == "__main__":
    main()
