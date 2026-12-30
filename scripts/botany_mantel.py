"""Тест Мантела: сходство страниц по словам против сходства по признакам растений.

Пары страниц берутся только внутри одного языка Currier ($L), чтобы не смешивать
различие языков с ботаникой. Сходство слов: Jaccard по типам слов страницы.
Сходство признаков: Jaccard по бинарным признакам из botany_words.features().
Значимость: перестановки строк/столбцов матрицы признаков (200 перестановок).
Выход: results/botany/mantel.{md,json}
"""
from __future__ import annotations

import csv
import json
import random
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from voynich.ivtff import load_ivtff, words_of  # noqa: E402
import botany_words as bw  # noqa: E402

OUT = ROOT / "results" / "botany"
PERMS = 2000
rng = random.Random(20261230)


def jacc(a: set, b: set) -> float:
    u = len(a | b)
    return len(a & b) / u if u else 0.0


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    rx = x.argsort().argsort().astype(float)
    ry = y.argsort().argsort().astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])


def main() -> None:
    rows = list(csv.DictReader((OUT / "catalog.tsv").open(encoding="utf-8"), delimiter="\t"))
    feat_names = list(bw.features(rows[0]).keys())
    pages = {}
    for r in rows:
        f = "f" + r["folio"]
        pages[f] = {k: int(v) for k, v in bw.features(r).items()}
    words = {}
    curr = {}
    for locus in load_ivtff(ROOT / "data/raw/ZL3b-n.txt"):
        words.setdefault(locus.page, []).extend(w.lower() for w in words_of(locus.text, "split"))
        if locus.currier:
            curr[locus.page] = locus.currier
    keys = [p for p in pages if p in words and words[p]]
    keys.sort()
    pairs = [(a, b) for a, b in combinations(keys, 2) if curr.get(a) == curr.get(b)]
    wsets = {p: set(words[p]) for p in keys}
    fmat = {p: np.array([pages[p][k] for k in feat_names]) for p in keys}
    wsim = np.array([jacc(wsets[a], wsets[b]) for a, b in pairs])
    fsim = np.array([jacc(set(np.flatnonzero(fmat[a])), set(np.flatnonzero(fmat[b])))
                     if (fmat[a].sum() + fmat[b].sum()) else 0.0 for a, b in pairs])
    r_obs = spearman(wsim, fsim)
    # перестановки: случайно переставляем признаки между страницами (сохраняя сходство внутри пар)
    idx = {p: i for i, p in enumerate(keys)}
    null = []
    for _ in range(PERMS):
        perm = keys[:]
        rng.shuffle(perm)
        mapped = {p: fmat[perm[i]] for i, p in enumerate(keys)}
        fs = np.array([jacc(set(np.flatnonzero(mapped[a])), set(np.flatnonzero(mapped[b])))
                       if (mapped[a].sum() + mapped[b].sum()) else 0.0 for a, b in pairs])
        null.append(spearman(wsim, fs))
    null = np.array(null)
    p_perm = float((np.sum(null >= r_obs) + 1) / (PERMS + 1))
    res = {"pages": len(keys), "pairs_same_currier": len(pairs), "rho_obs": r_obs,
           "null_mean": float(null.mean()), "null_sd": float(null.std()), "p_one_sided": p_perm,
           "features": feat_names}
    (OUT / "mantel.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# Тест Мантела: слова × признаки растений", "",
          f"Страниц: {len(keys)}; пар внутри одного языка Currier: {len(pairs)}.",
          f"Корреляция Спирмена (сходство слов ~ сходство признаков): ρ = {r_obs:.3f}.",
          f"Перестановки ({PERMS}): среднее {null.mean():.3f} ± {null.std():.3f}; односторонний p = {p_perm:.3g}.", "",
          "Признаки: " + "; ".join(feat_names) + "."]
    (OUT / "mantel.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
