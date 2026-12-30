"""Систематический поиск стыков на границе слов внутри строки.

Для каждой пары (концевой глиф слова X, начальный глиф следующего слова Y) — наблюдаемое число пар C[X,Y].
Нулевая гипотеза: порядок слов внутри строк не важен. Проверяется перестановками: слова подселяются
случайно внутри того же подмножества (Currier A или B), длины строк сохраняются. Для каждой клетки:
  p = доля перестановок, где C_perm >= C_obs (односторонне, с +1 в числителе и знаменателе);
  enrichment = C_obs / E, где E — ожидание при независимости концов и начал (по маргиналам);
Поправка: Benjamini–Hochberg (FDR) по клеткам с E >= 5.
Варианты единиц: 1 глиф (конец) × 1 глиф (начало) и 2 глифа (конец) × 1 глиф (начало).

Выход: results/junction/scan_<file>_<lang>_<unit>.csv и results/junction/scan_summary.md
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "results" / "junction"
N_PERM = 2000
SEED = 7


def line_words(loci) -> list[list[str]]:
    return [words_of(l.text) for l in loci if words_of(l.text)]


def unit_ends(word: str, mode: str) -> str:
    g = glyphs_of(word)
    if not g:
        return ""
    return g[-1] if mode == "end1" else "".join(g[-2:])


def unit_start(word: str) -> str:
    g = glyphs_of(word)
    return g[0] if g else ""


def pair_matrix(lines: list[list[str]], mode: str, index_e: dict, index_s: dict) -> np.ndarray:
    C = np.zeros((len(index_e), len(index_s)), dtype=np.int64)
    for line in lines:
        for a, b in zip(line, line[1:]):
            ea = unit_ends(a, mode)
            sb = unit_start(b)
            if ea and sb:
                C[index_e[ea], index_s[sb]] += 1
    return C


def scan(lines: list[list[str]], mode: str, rng: np.random.Generator) -> dict:
    ends = sorted({unit_ends(w, mode) for l in lines for w in l} - {""})
    starts = sorted({unit_start(w) for l in lines for w in l} - {""})
    ie = {e: i for i, e in enumerate(ends)}
    is_ = {s: i for i, s in enumerate(starts)}
    C = pair_matrix(lines, mode, ie, is_)
    N = C.sum()
    row = C.sum(1, keepdims=True)
    col = C.sum(0, keepdims=True)
    E = row @ col / N

    # перестановки: слова подмешиваются внутри подмножества, длины строк сохраняются
    flat = [w for l in lines for w in l]
    lens = [len(l) for l in lines]
    ge = np.zeros_like(C)
    for _ in range(N_PERM):
        perm = rng.permutation(len(flat))
        shuffled = [flat[i] for i in perm]
        lines_p = []
        pos = 0
        for L in lens:
            lines_p.append(shuffled[pos:pos + L])
            pos += L
        Cp = pair_matrix(lines_p, mode, ie, is_)
        ge += (Cp >= C)
    p = (ge + 1) / (N_PERM + 1)

    # BH по клеткам с достаточным ожиданием
    mask = E >= 5
    pv = p[mask]
    order = np.argsort(pv)
    m = len(pv)
    q = np.empty_like(pv)
    ranked = pv[order] * m / (np.arange(m) + 1)
    q_sorted = np.minimum.accumulate(ranked[::-1])[::-1]
    q[order] = np.minimum(q_sorted, 1.0)
    Q = np.full(C.shape, np.nan)
    Q[mask] = q

    rows = []
    for i, e in enumerate(ends):
        for j, s in enumerate(starts):
            if not mask[i, j]:
                continue
            rows.append({
                "end": e, "start": s, "observed": int(C[i, j]), "expected": round(float(E[i, j]), 1),
                "enrichment": round(float(C[i, j] / E[i, j]), 3), "p_perm": round(float(p[i, j]), 5),
                "q_bh": round(float(Q[i, j]), 5),
            })
    return {"rows": rows, "N_pairs": int(N), "cells_tested": int(mask.sum())}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    summary = []
    for fname in ["ZL3b-n.txt", "IT2a-n.txt"]:
        loci = load_ivtff(RAW / fname)
        for mode in ["end1", "end2"]:
            for lang in ["A", "B"]:
                lines = line_words([l for l in loci if l.currier == lang])
                res = scan(lines, mode, rng)
                tag = f"{Path(fname).stem}_{lang}_{mode}"
                with (OUT / f"scan_{tag}.csv").open("w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=list(res["rows"][0].keys()) if res["rows"] else ["end"])
                    w.writeheader()
                    w.writerows(sorted(res["rows"], key=lambda r: r["q_bh"]))
                sig = [r for r in res["rows"] if r["q_bh"] < 0.05]
                enr = [r for r in sig if r["enrichment"] > 1]
                dep = [r for r in sig if r["enrichment"] < 1]
                top = sorted(enr, key=lambda r: -r["enrichment"])[:5]
                summary.append((fname, lang, mode, res["N_pairs"], res["cells_tested"], len(enr), len(dep), top))
                print(tag, "pairs", res["N_pairs"], "cells", res["cells_tested"], "enriched q<.05:", len(enr),
                      "depleted:", len(dep), "top:", [(t["end"], t["start"], t["enrichment"]) for t in top])

    md = ["# Систематический поиск стыков (перестановочный тест, BH q<0.05)", "",
          f"Перестановок: {N_PERM}. Клетки с ожиданием >= 5. Обогащение = набл./ожид.", "",
          "| файл | Currier | единица конца | пар | клеток | обогащённых | обеднённых | лучшие (конец→начало, обогащение) |",
          "|---|---|---|---|---|---|---|---|"]
    for fname, lang, mode, npairs, ncells, n_enr, n_dep, top in summary:
        tops = ", ".join(f"{t['end']}→{t['start']} ({t['enrichment']})" for t in top) or "—"
        md.append(f"| {fname} | {lang} | {mode} | {npairs} | {ncells} | {n_enr} | {n_dep} | {tops} |")
    md += ["", "Сравнение с заявлением S22: 54 стыка в Currier B, 10 в Currier A (другое определение единиц и теста).", ""]
    (OUT / "scan_summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
