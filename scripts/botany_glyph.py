"""Глифовая грамматика раздела ботаники: строгие правила порядка 1 и 2 порядка.

Предрегистрация и пороги: docs/GRAMMAR.md, раздел 5 (записано до запуска).
Данные: строки ZL3b на фолио со сканами (docs/*.jpg). Единицы: глифы (voynich.ivtff.glyphs_of),
граница слов — токен "_". Слова с нестандартными токенами (@NNN;, ', ?) исключаются.

Правила:
  порядок 1: X -> Y, P(Y|X) >= 0.9 при n(X) >= 50;
  порядок 2: (X1, X2) -> Y, P >= 0.9 при n >= 50;
  «новое правило порядка 2»: контекст (X1, X2), где X2 сам по себе не даёт правила порядка 1.
Перенос: обучение на чётных фолио (n >= 25), проверка на нечётных (P >= 0.9, n >= 10).
Контроли: Марков порядка 1 и порядка 2 по глифам (обучены на тексте, 5 прогонов);
Naibbe на латинском (той же длины в словах и строках).
Выход: results/botany/glyph.{md,json}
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
import botany_grammar as bg  # noqa: E402  (только функции naibbe_lines и константы)
from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402
import glob as _glob  # noqa: E402

SEED = bg.SEED
F_MIN = 0.9
N_RULE = 50
N_HOLD_LEARN = 25
N_HOLD_TEST = 10
RUNS = 5
BOUND = "_"
STD = {"a", "b", "c", "d", "e", "f", "g", "h", "i", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u",
       "x", "y", "j", "ch", "sh", "ckh", "cth", "cph", "cfh"}


def load_botany():
    """Возвращает список (страница, [слова]) по строкам; исключает слова с нестандартными глифами."""
    scans = {Path(p).stem for p in _glob.glob(str(ROOT / "docs" / "*.jpg"))}
    lines = []
    dropped = 0
    total = 0
    for loc in load_ivtff(ROOT / "data/raw/ZL3b-n.txt"):
        if loc.page[1:] not in scans:
            continue
        ws = []
        for w in words_of(loc.text, "split"):
            w = w.lower()
            total += 1
            g = glyphs_of(w)
            if not g or any(x not in STD for x in g):
                dropped += 1
                continue
            ws.append(w)
        if ws:
            lines.append((loc.page, ws))
    return lines, dropped, total


def to_stream(words: list[str]) -> list[str]:
    out = []
    for w in words:
        out.extend(glyphs_of(w))
        out.append(BOUND)
    return out[:-1]  # без хвостовой границы


def rules_order1(seqs, n_min):
    cnt = defaultdict(Counter)
    for s in seqs:
        for a, b in zip(s, s[1:]):
            cnt[a][b] += 1
    out = {}
    for a, c in cnt.items():
        n = sum(c.values())
        if n >= n_min:
            y, m = c.most_common(1)[0]
            if m / n >= F_MIN:
                out[a] = (y, n, m / n)
    return out


def rules_order2(seqs, n_min):
    cnt = defaultdict(Counter)
    for s in seqs:
        for a, b, c in zip(s, s[1:], s[2:]):
            cnt[(a, b)][c] += 1
    out = {}
    for ctx, c in cnt.items():
        n = sum(c.values())
        if n >= n_min:
            y, m = c.most_common(1)[0]
            if m / n >= F_MIN:
                out[ctx] = (y, n, m / n)
    return out


def new_rules(r1, r2):
    """Правила порядка 2, где второй контекст X2 не даёт правила порядка 1."""
    return {ctx: v for ctx, v in r2.items() if ctx[1] not in r1}


def holdout(seqs_by_page, learn_pages, test_pages):
    """Перенос: правила, выученные на learn_pages, проверяются на test_pages."""
    learn = [s for p, ss in seqs_by_page.items() if p in learn_pages for s in ss]
    test = [s for p, ss in seqs_by_page.items() if p in test_pages for s in ss]
    r1 = rules_order1(learn, N_HOLD_LEARN)
    r2 = new_rules(r1, rules_order2(learn, N_HOLD_LEARN))
    cnt1 = defaultdict(Counter)
    cnt2 = defaultdict(Counter)
    for s in test:
        for a, b in zip(s, s[1:]):
            cnt1[a][b] += 1
        for a, b, c in zip(s, s[1:], s[2:]):
            cnt2[(a, b)][c] += 1

    def holds(counter, y):
        n = sum(counter.values())
        return n >= N_HOLD_TEST and counter.most_common(1)[0][0] == y and counter[y] / n >= F_MIN

    kept1 = sum(1 for a, (y, _, _) in r1.items() if holds(cnt1[a], y))
    kept2 = sum(1 for ctx, (y, _, _) in r2.items() if holds(cnt2[ctx], y))
    return {"learned1": len(r1), "kept1": kept1, "learned_new2": len(r2), "kept_new2": kept2}


def fit_markov(seqs, order: int):
    """Таблица переходов: order 1 или 2; для порядка 2 с откатом к порядку 1."""
    c1 = defaultdict(Counter)
    c2 = defaultdict(Counter)
    starts = []
    for s in seqs:
        starts.append(s[0])
        for a, b in zip(s, s[1:]):
            c1[a][b] += 1
        if order == 2:
            for a, b, c in zip(s, s[1:], s[2:]):
                c2[(a, b)][c] += 1
    return starts, c1, c2


def gen_markov(model, length_list, order: int, rng: random.Random):
    starts, c1, c2 = model
    out = []
    for L in length_list:
        cur = [rng.choice(starts)]
        while len(cur) < L:
            if order == 2 and len(cur) >= 2 and (cur[-2], cur[-1]) in c2:
                tab = c2[(cur[-2], cur[-1])]
            elif cur[-1] in c1:
                tab = c1[cur[-1]]
            else:
                cur.append(rng.choice(starts))
                continue
            syms = list(tab.keys())
            weights = list(tab.values())
            cur.append(rng.choices(syms, weights=weights, k=1)[0])
        out.append(cur)
    return out


def main():
    lines, dropped, total = load_botany()
    pages_sorted = sorted({p for p, _ in lines})
    parity = {p: i % 2 for i, p in enumerate(pages_sorted)}  # 0 = обучение, 1 = проверка
    real_lines = [to_stream(ws) for _, ws in lines]
    real_pages = [p for p, _ in lines]
    word_counts = [len(ws) for _, ws in lines]
    glyph_lengths = [len(s) for s in real_lines]
    n_glyphs = sum(len(s) for s in real_lines)
    print(f"строк {len(lines)}, слов {total - dropped} (исключено {dropped} из {total}), глифов {n_glyphs}")

    def summarize(seqs, pages, label):
        r1 = rules_order1(seqs, N_RULE)
        r2 = rules_order2(seqs, N_RULE)
        n2 = new_rules(r1, r2)
        seqs_by_page = defaultdict(list)
        for s, p in zip(seqs, pages):
            seqs_by_page[p].append(s)
        train_pages = {p for p in pages_sorted if parity[p] == 0}
        test_pages = {p for p in pages_sorted if parity[p] == 1}
        ho = holdout(seqs_by_page, train_pages, test_pages)
        return {"label": label, "rules1": len(r1), "rules2_all": len(r2), "rules2_new": len(n2),
                "holdout": ho,
                "r1": {k: [v[0], v[1], round(v[2], 3)] for k, v in sorted(r1.items())},
                "new2": {f"{a}{b}": [v[0], v[1], round(v[2], 3)] for (a, b), v in sorted(n2.items())}}

    results = {"params": {"F_MIN": F_MIN, "N_RULE": N_RULE, "N_HOLD_LEARN": N_HOLD_LEARN,
                          "N_HOLD_TEST": N_HOLD_TEST, "RUNS": RUNS, "SEED": SEED},
               "lines": len(lines), "words_used": total - dropped, "words_dropped": dropped,
               "glyphs": n_glyphs}
    results["real"] = summarize(real_lines, real_pages, "реально")

    ctrl = {"markov1": [], "markov2": [], "naibbe_la": []}
    for run in range(RUNS):
        rng = random.Random(SEED + run)
        m1 = fit_markov(real_lines, 1)
        g1 = gen_markov(m1, glyph_lengths, 1, rng)
        ctrl["markov1"].append(summarize(g1, real_pages, f"markov1 run{run}"))
        m2 = fit_markov(real_lines, 2)
        g2 = gen_markov(m2, glyph_lengths, 2, rng)
        ctrl["markov2"].append(summarize(g2, real_pages, f"markov2 run{run}"))
    # Naibbe: та же длина в словах по строкам; перевод слов в глифы той же схемой
    nb_words = bg.naibbe_lines(word_counts)
    nb_streams = []
    for ws in nb_words:
        ws2 = [w for w in ws if w and all(x in STD for x in glyphs_of(w))]
        nb_streams.append(to_stream(ws2))
    ctrl["naibbe_la"].append(summarize(nb_streams, real_pages, "naibbe_la"))
    results["controls"] = ctrl
    json.dump(results, open(ROOT / "results/botany/glyph.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    def row(s):
        h = s["holdout"]
        keep = f"{h['kept1']}/{h['learned1']}" if h["learned1"] else "–"
        keep2 = f"{h['kept_new2']}/{h['learned_new2']}" if h["learned_new2"] else "–"
        return f"| {s['label']} | {s['rules1']} | {s['rules2_all']} | {s['rules2_new']} | {keep} | {keep2} |"

    md = ["# Глифовая грамматика раздела ботаники", "",
          f"Строк {len(lines)}; слов {total - dropped} (исключено {dropped}); глифов {n_glyphs}.",
          f"Пороги: P ≥ {F_MIN}, n ≥ {N_RULE}; перенос: обучение n ≥ {N_HOLD_LEARN}, проверка n ≥ {N_HOLD_TEST}.",
          "", "| Набор | правил порядка 1 | правил порядка 2 (всего) | новых порядка 2 | перенос порядка 1 | перенос новых порядка 2 |",
          "|---|---:|---:|---:|---:|---:|", row(results["real"])]
    for k, runs in ctrl.items():
        for r in runs:
            md.append(row(r))
    md += ["", "## Новые правила порядка 2 в тексте (X1 X2 → Y, P, n)", ""]
    if results["real"]["new2"]:
        md += ["| Контекст | Y | n | P |", "|---|---|---:|---:|"]
        for k, v in results["real"]["new2"].items():
            md.append(f"| {k} | {v[0]} | {v[1]} | {v[2]} |")
    else:
        md.append("Нет.")
    md += ["", "## Правила порядка 1 в тексте (X → Y, P, n)", ""]
    md += ["| X | Y | n | P |", "|---|---|---:|---:|"]
    for k, v in results["real"]["r1"].items():
        md.append(f"| {k} | {v[0]} | {v[1]} | {v[2]} |")
    (ROOT / "results/botany/glyph.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:14]))


if __name__ == "__main__":
    main()
