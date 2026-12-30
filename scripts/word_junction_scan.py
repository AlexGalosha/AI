"""Словный уровень: пары «слово X → слово Y» внутри строки, обогащение относительно перемешивания.

Единица — целое слово. Берём K самых частых словоформ данного подмножества (Currier A или B);
остальные объединяются в класс OTHER, чтобы ожидания по маргиналам были верными.
Нулевая гипотеза: порядок слов внутри строк не важен (перестановка всех токенов подмножества,
длины строк сохраняются). Значимость — перестановочный тест (P перестановок), поправка BH по клеткам E>=5.
Вариант «без s»: из анализа исключается однобуквенное слово «s» (проверка артефакта сегментации).

Выход: results/junction/word_scan_<file>_<lang>[_nos].csv и results/junction/word_scan_summary.md
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voynich.ivtff import load_ivtff, words_of  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "results" / "junction"
K = 60
N_PERM = 2000
SEED = 11
OTHER = "<OTHER>"


def build(lines: list[list[str]], exclude: set[str]) -> tuple[list[list[str]], list[str]]:
    lines = [[w for w in l if w not in exclude] for l in lines]
    lines = [l for l in lines if l]
    cnt: dict[str, int] = {}
    for l in lines:
        for w in l:
            cnt[w] = cnt.get(w, 0) + 1
    top = [w for w, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:K]]
    tops = set(top)
    lines = [[w if w in tops else OTHER for w in l] for l in lines]
    vocab = top + [OTHER]
    return lines, vocab


def pair_counts(ids: np.ndarray, valid: np.ndarray, V: int) -> np.ndarray:
    x = ids[:-1][valid]
    y = ids[1:][valid]
    return np.bincount(x * V + y, minlength=V * V).reshape(V, V)


def scan(lines: list[list[str]], vocab: list[str], rng: np.random.Generator) -> dict:
    V = len(vocab)
    idx = {w: i for i, w in enumerate(vocab)}
    flat = [w for l in lines for w in l]
    lens = [len(l) for l in lines]
    ids = np.array([idx[w] for w in flat], dtype=np.int64)
    # маска: соседние позиции в одной строке
    valid = np.zeros(len(ids) - 1, dtype=bool)
    pos = 0
    for L in lens:
        if L >= 2:
            valid[pos:pos + L - 1] = True
        pos += L
    C = pair_counts(ids, valid, V)
    N = C.sum()
    E = C.sum(1, keepdims=True) @ C.sum(0, keepdims=True) / N
    ge = np.zeros_like(C)
    for _ in range(N_PERM):
        p_ids = ids[rng.permutation(len(ids))]
        Cp = pair_counts(p_ids, valid, V)
        ge += (Cp >= C)
    p = (ge + 1) / (N_PERM + 1)
    mask = E >= 5
    pv = p[mask]
    order = np.argsort(pv)
    m = len(pv)
    q = np.empty_like(pv)
    ranked = pv[order] * m / (np.arange(m) + 1)
    q[order] = np.minimum(np.minimum.accumulate(ranked[::-1])[::-1], 1.0)
    rows = []
    for i in range(V):
        for j in range(V):
            if mask[i, j]:
                rows.append({"x": vocab[i], "y": vocab[j], "observed": int(C[i, j]),
                             "expected": round(float(E[i, j]), 1),
                             "enrichment": round(float(C[i, j] / E[i, j]), 3),
                             "p_perm": round(float(p[i, j]), 5),
                             "q_bh": round(float(np.nan), 5)})
    qi = 0
    for r, qq in zip(rows, [None] * len(rows)):
        pass
    # присвоить q клеткам (порядок rows = порядок mask.True в C-order, как и pv)
    qfull = np.full(C.shape, np.nan)
    qfull[mask] = q
    for r in rows:
        r["q_bh"] = round(float(qfull[vocab.index(r["x"]), vocab.index(r["y"])]), 5)
    return {"rows": rows, "N_pairs": int(N), "cells": int(mask.sum())}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    summary = []
    for fname in ["ZL3b-n.txt", "IT2a-n.txt"]:
        loci = load_ivtff(RAW / fname)
        for lang in ["A", "B"]:
            base = [words_of(l.text) for l in loci if l.currier == lang]
            base = [l for l in base if l]
            for variant, excl in [("all", set()), ("nos", {"s"})]:
                lines, vocab = build(base, excl)
                res = scan(lines, vocab, rng)
                tag = f"word_scan_{Path(fname).stem}_{lang}" + ("" if variant == "all" else "_nos")
                with (OUT / f"{tag}.csv").open("w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=list(res["rows"][0].keys()))
                    w.writeheader()
                    w.writerows(sorted(res["rows"], key=lambda r: r["q_bh"]))
                sig = [r for r in res["rows"] if r["q_bh"] < 0.05 and r["x"] != OTHER and r["y"] != OTHER]
                enr = sorted([r for r in sig if r["enrichment"] > 1], key=lambda r: r["q_bh"])
                summary.append((fname, lang, variant, res["N_pairs"], res["cells"], len(enr), enr[:8]))
                print(tag, "pairs", res["N_pairs"], "cells", res["cells"], "sig enriched (no OTHER):", len(enr),
                      [(r["x"], r["y"], r["enrichment"]) for r in enr[:6]])

    md = ["# Словный уровень: стыки слов (перестановки, BH q<0.05)", "",
          f"K={K} самых частых словоформ + OTHER; перестановок {N_PERM}; клетки E≥5; только пары без OTHER.",
          "Вариант «nos» — без однобуквенного слова «s».", "",
          "| файл | Currier | вариант | пар | клеток | значимых обогащённых | лучшие (X→Y, обогащение, q) |",
          "|---|---|---|---|---|---|---|"]
    for fname, lang, variant, npairs, ncells, n_enr, top in summary:
        tops = ", ".join(f"{r['x']}→{r['y']} ({r['enrichment']}, {r['q_bh']})" for r in top[:6]) or "—"
        md.append(f"| {fname} | {lang} | {variant} | {npairs} | {ncells} | {n_enr} | {tops} |")
    (OUT / "word_scan_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
