"""Разделы рукописи (тег $I транскрипции ZL3b) внутри Currier A и B.

Раздел берётся из разметки самой транскрипции ($I на странице), без ручных границ фолио.
Тексты без $L (Currier неизвестен) попадают только в общую таблицу.

1. Таблица раздел × Currier: объём, страницы, средняя длина слова (с бутстрэпом по страницам),
   TTR и hapax при N=1000 (случайные окна), cond_yq (с бутстрэпом), число пар y, H(w|prev).
2. Тест неоднородности: one-way ANOVA по средней длине слова на уровне страниц внутри каждого Currier;
   p-значение по перестановкам меток раздела между страницами того же Currier.
3. Прогноз по разделам (leave-one-section-out): символьная цепь k=2 с пробелами, обученная на остальных
   разделах того же Currier, генерирует текст того же объёма. Сравниваем метрики при одинаковом N.

Выход: results/sections/
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voynich.ivtff import load_ivtff, words_of, glyphs_of  # noqa: E402
from voynich.metrics import metrics, take_tokens  # noqa: E402
from mechanism_tests import char_stream, train, generate  # noqa: E402

OUT = ROOT / "results" / "sections"
SEED = 20261230
MIN_TOKENS = 500
MIN_PAGE_WORDS = 20
N_WIN = 1000
WIN_REPS = 200
BOOT_REPS = 500
PERMS = 5000
CHAIN_K = 2
CHAIN_SEEDS = 5
SECTION_NAME = {"H": "гербарий", "A": "астрономия", "Z": "зодиак", "C": "космология",
                "B": "биология", "P": "фармация", "S": "звёздчатые рецепты", "T": "только текст"}
LOSO_KEYS = ["mean_word_glyphs", "ttr", "hapax_share_of_types", "word_cond_entropy_bits_H(w|prev)",
             "cond_yq_ratio", "junction_yq_ratio"]


def window_stats(tokens: list[str], n: int, reps: int, rng: random.Random) -> dict:
    """TTR и hapax при фиксированном N по случайным непрерывным окнам."""
    n = min(n, len(tokens))
    ttr, hap = [], []
    for _ in range(reps):
        s = rng.randrange(0, len(tokens) - n + 1) if len(tokens) > n else 0
        c = Counter(tokens[s:s + n])
        ttr.append(len(c) / n)
        hap.append(sum(1 for v in c.values() if v == 1) / len(c))
    return {"n": n, "ttr_mean": round(float(np.mean(ttr)), 4), "ttr_sd": round(float(np.std(ttr)), 4),
            "hapax_mean": round(float(np.mean(hap)), 4)}


def y_pairs(lines: list[list[str]]) -> int:
    """Число внутрилинейных пар, где первое слово оканчивается на y (знаменатель cond_yq)."""
    return sum(1 for line in lines for a, _ in zip(line, line[1:]) if a[-1:] == "y")


def yq_decomposition(lines: list[list[str]]) -> dict:
    """Декомпозиция стыка y|q: cond_yq = P(q|y)/P(q|не-y) сильно зависит от доли y-концов.

    obs/exp (junction_yq) — независимость: P(y,q)/(P(y)P(q)); от доли y-концов почти не зависит.
    """
    y_n = yq_n = o_n = oq_n = 0
    for line in lines:
        for a, b in zip(line, line[1:]):
            if a[-1:] == "y":
                y_n += 1
                yq_n += b[:1] == "q"
            else:
                o_n += 1
                oq_n += b[:1] == "q"
    n = y_n + o_n
    p_y = yq_n / y_n if y_n else None
    p_o = oq_n / o_n if o_n else None
    return {"share_end_y": round(y_n / n, 3) if n else None,
            "P_q_given_y": round(p_y, 3) if p_y is not None else None,
            "P_q_given_noty": round(p_o, 3) if p_o is not None else None}


def bootstrap_ci(by_page: dict, reps: int, rng: random.Random) -> dict:
    """Бутстрэп по страницам: 95% интервалы для cond_yq и средней длины слова."""
    pages = list(by_page.values())
    yq, ln, jn = [], [], []
    for _ in range(reps):
        sample = [line for _ in range(len(pages)) for line in pages[rng.randrange(len(pages))]]
        m = metrics(sample)
        if m["cond_yq_ratio"] is not None:
            yq.append(m["cond_yq_ratio"])
        if m["junction_yq_ratio"] is not None:
            jn.append(m["junction_yq_ratio"])
        ln.append(m["mean_word_glyphs"])

    def ci(a: list[float]) -> list[float]:
        return [round(float(np.percentile(a, 2.5)), 3), round(float(np.percentile(a, 97.5)), 3)]

    return {"cond_yq_ci95": ci(yq) if yq else None, "junction_ci95": ci(jn) if jn else None,
            "len_ci95": ci(ln)}


def load() -> tuple[dict, dict]:
    """groups[(I, L)] = {'lines', 'pages', 'by_page'}; pages[page] = {'I', 'L', 'lens'}."""
    loci = load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")
    groups: dict = defaultdict(lambda: {"lines": [], "pages": set(), "by_page": defaultdict(list)})
    pages: dict = {}
    for l in loci:
        ws = words_of(l.text, "split")
        if not ws:
            continue
        g = groups[(l.illustration, l.currier)]
        g["lines"].append(ws)
        g["pages"].add(l.page)
        g["by_page"][l.page].append(ws)
        p = pages.setdefault(l.page, {"I": l.illustration, "L": l.currier, "lens": []})
        p["lens"].extend(len(glyphs_of(w)) for w in ws)
    return groups, pages


def section_table(groups: dict) -> list[dict]:
    rows = []
    rng = random.Random(SEED)
    order = sorted(groups.items(), key=lambda kv: (str(kv[0][1]), -sum(map(len, kv[1]["lines"]))))
    for (sec, cur), g in order:
        tokens = [w for line in g["lines"] for w in line]
        if len(tokens) < 100:
            continue
        m = metrics(g["lines"])
        win = window_stats(tokens, N_WIN, WIN_REPS, rng)
        ci = bootstrap_ci(g["by_page"], BOOT_REPS, random.Random(SEED))
        rows.append({
            "section": sec, "section_name": SECTION_NAME.get(sec, str(sec)), "currier": cur,
            "tokens": len(tokens), "pages": len(g["pages"]),
            "mean_word_glyphs": m["mean_word_glyphs"], "len_ci95": ci["len_ci95"],
            "ttr_full": m["ttr"],
            "ttr_at_1000": win["ttr_mean"], "ttr_at_1000_sd": win["ttr_sd"], "hapax_at_1000": win["hapax_mean"],
            "H_wprev": m["word_cond_entropy_bits_H(w|prev)"],
            "cond_yq": m["cond_yq_ratio"], "cond_yq_ci95": ci["cond_yq_ci95"],
            "y_pairs": y_pairs(g["lines"]), "junction_yq": m["junction_yq_ratio"],
            **yq_decomposition(g["lines"]),
            "junction_ci95": ci["junction_ci95"],
            "reliable": len(tokens) >= MIN_TOKENS,
        })
    return rows


def anova_f(groups_vals: list[np.ndarray]) -> float:
    allv = np.concatenate(groups_vals)
    grand = allv.mean()
    ssb = sum(len(v) * (v.mean() - grand) ** 2 for v in groups_vals)
    ssw = sum(((v - v.mean()) ** 2).sum() for v in groups_vals)
    k, n = len(groups_vals), len(allv)
    return float((ssb / (k - 1)) / (ssw / (n - k)))


def heterogeneity(pages: dict) -> dict:
    """Средняя длина слова по страницам; раздел внутри Currier, перестановки меток раздела между страницами."""
    rng = np.random.default_rng(SEED)
    out = {}
    for cur in ("A", "B"):
        units = [(p["I"], float(np.mean(p["lens"])), len(p["lens"]))
                 for p in pages.values() if p["L"] == cur and p["I"] and len(p["lens"]) >= MIN_PAGE_WORDS]
        secs = Counter(u[0] for u in units)
        keep = sorted(s for s, c in secs.items() if c >= 3)
        units = [u for u in units if u[0] in keep]
        labels = np.array([u[0] for u in units])
        vals = np.array([u[1] for u in units])

        def f_for(lab: np.ndarray) -> float:
            return anova_f([vals[lab == s] for s in keep])

        f_obs = f_for(labels)
        null = np.array([f_for(rng.permutation(labels)) for _ in range(PERMS)])
        means = {s: round(float(vals[labels == s].mean()), 3) for s in keep}
        out[cur] = {"pages": len(units), "sections": means, "F_obs": round(f_obs, 3),
                    "p_perm": round((np.sum(null >= f_obs) + 1) / (PERMS + 1), 4), "perms": PERMS}
    return out


def loso_chain(groups: dict) -> dict:
    """Для каждого раздела внутри Currier: цепь, обученная на остальных разделах того же Currier."""
    res = {}
    for cur in ("A", "B"):
        secs = sorted(s for (s, c), g in groups.items() if c == cur and
                      sum(map(len, g["lines"])) >= MIN_TOKENS)
        for held in secs:
            g = groups[(held, cur)]
            train_lines = [line for s in secs if s != held for line in groups[(s, cur)]["lines"]]
            n = sum(map(len, g["lines"]))
            model = train(char_stream(train_lines), CHAIN_K, True)
            real = metrics(g["lines"])
            runs = []
            for seed in range(CHAIN_SEEDS):
                gen = take_tokens(generate(model, CHAIN_K, n, random.Random(SEED + seed), True), n)
                runs.append(metrics(gen))
            entry = {"section": held, "section_name": SECTION_NAME.get(held, str(held)), "tokens": n,
                     "train_sections": [s for s in secs if s != held], "metrics": {}}
            for key in LOSO_KEYS:
                vals = [r[key] for r in runs if r[key] is not None]
                entry["metrics"][key] = {
                    "real": real[key],
                    "pred_mean": round(float(np.mean(vals)), 4) if vals else None,
                    "pred_sd": round(float(np.std(vals)), 4) if vals else None,
                }
            res[f"{cur}:{held}"] = entry
    return res


def fmt(x, nd: int = 3) -> str:
    if x is None:
        return "—"
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def ci_str(ci) -> str:
    return "—" if ci is None else f"{ci[0]:.2f}–{ci[1]:.2f}"


def write_md(table: list[dict], het: dict, loso: dict) -> str:
    lines = [
        "# Разделы рукописи (тег $I ZL3b) × Currier", "",
        "Раздел — тег `$I` страницы транскрипции. Разделы с < 500 токенами помечены `*`: выводы по ним слабые.",
        "Интервалы — бутстрэп по страницам (500 повторов, 95%). TTR и hapax — при N=1000, среднее ± sd по окнам (раздел короче 1000 токенов: окно = весь раздел, sd = 0).", "",
        "| Раздел | Currier | Токены | Стр. | Длина слова [95%] | TTR@1000 ± sd | Hapax@1000 | H(w\\|prev) | доля y-концов | P(q\\|y) / P(q\\|не-y) | cond_yq [95%] | junction obs/exp [95%] |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in table:
        star = "" if r["reliable"] else "*"
        cur = r["currier"] if r["currier"] else "нет"
        lines.append(
            f"| {r['section']} {r['section_name']}{star} | {cur} | {r['tokens']} | {r['pages']} | "
            f"{fmt(r['mean_word_glyphs'], 2)} [{ci_str(r['len_ci95'])}] | "
            f"{fmt(r['ttr_at_1000'])} ± {fmt(r['ttr_at_1000_sd'])} | {fmt(r['hapax_at_1000'])} | "
            f"{fmt(r['H_wprev'], 2)} | {fmt(r['share_end_y'], 2)} | "
            f"{fmt(r['P_q_given_y'], 2)} / {fmt(r['P_q_given_noty'], 2)} | "
            f"{fmt(r['cond_yq'], 2)} [{ci_str(r['cond_yq_ci95'])}] | "
            f"{fmt(r['junction_yq'], 2)} [{ci_str(r['junction_ci95'])}] |")
    lines += ["", "## Неоднородность длины слова между разделами внутри Currier", ""]
    for cur, h in het.items():
        lines.append(f"- Currier {cur}: страниц {h['pages']}, средняя длина по разделам {h['sections']}, "
                     f"F = {h['F_obs']}, p (перестановки меток раздела, {h['perms']}) = {h['p_perm']}.")
    lines += ["", "## Прогноз по разделам (цепь k=2 с пробелами, обучена на остальных разделах того же Currier)", "",
              "| Раздел | Currier | N | Метрика | Реально | Предсказано (среднее ± sd) |", "|---|---|---:|---|---:|---:|"]
    for key, e in loso.items():
        cur, sec = key.split(":")
        for mk in LOSO_KEYS:
            m = e["metrics"][mk]
            pred = "—" if m["pred_mean"] is None else f"{m['pred_mean']:.3f} ± {m['pred_sd']:.3f}"
            lines.append(f"| {sec} {e['section_name']} | {cur} | {e['tokens']} | {mk} | {fmt(m['real'])} | {pred} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    groups, pages = load()
    table = section_table(groups)
    het = heterogeneity(pages)
    loso = loso_chain(groups)
    (OUT / "section_table.json").write_text(json.dumps(table, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "heterogeneity.json").write_text(json.dumps(het, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "loso_chain.json").write_text(json.dumps(loso, ensure_ascii=False, indent=2), encoding="utf-8")
    text = write_md(table, het, loso)
    (OUT / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
