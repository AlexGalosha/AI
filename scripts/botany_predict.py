"""Шаг 3: предсказывают ли слова страницы объективные цветовые признаки.

Цели (бинарно, выше/ниже медианы по 113 страницам): frac_blue, frac_red, frac_green.
Модель: логистическая регрессия по бинарным словам страницы (слова ≥ 5 страниц).
Оценка: leave-one-page-out, AUC по всем отложенным предсказаниям.
Контроли:
  - базовые признаки без слов: язык Currier ($L) и число слов страницы (длина);
  - перестановка меток (200): какой AUC получается при случайных метках.
Выход: results/botany/predict.{md,json}
"""
from __future__ import annotations

import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.feature_extraction.text import CountVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from voynich.ivtff import load_ivtff, words_of  # noqa: E402

OUT = ROOT / "results" / "botany"
TARGETS = ["frac_blue", "frac_red", "frac_green"]
PERMS = 200
rng = random.Random(20261230)


def load_words():
    words = defaultdict(list)
    currier = {}
    for locus in load_ivtff(ROOT / "data/raw/ZL3b-n.txt"):
        words[locus.page].extend(w.lower() for w in words_of(locus.text, "split"))
        if locus.currier:
            currier[locus.page] = locus.currier
    return words, currier


def loo_auc(X, y, C=0.5):
    n = len(y)
    pred = np.zeros(n)
    for i in range(n):
        m = np.ones(n, bool)
        m[i] = False
        clf = LogisticRegression(C=C, max_iter=500, class_weight="balanced")
        clf.fit(X[m], y[m])
        pred[i] = clf.predict_proba(X[i:i + 1])[0, 1]
    return float(roc_auc_score(y, pred))


def main() -> None:
    rows = list(csv.DictReader((OUT / "color_features.csv").open(encoding="utf-8")))
    pages = [r["page"] for r in rows]
    words, currier = load_words()
    docs = [" ".join(words.get(p, [])) for p in pages]
    cv = CountVectorizer(binary=True, token_pattern=r"\S+", min_df=5)
    X = cv.fit_transform(docs).toarray().astype(float)
    lengths = np.array([len(words.get(p, [])) for p in pages], float)
    cur = np.array([1.0 if currier.get(p) == "B" else 0.0 for p in pages])
    results = {}
    lines = ["# Предсказание цветовых признаков по словам страницы", "",
             f"Страниц: {len(pages)}; признаков-слов (≥5 страниц): {X.shape[1]}. "
             f"Оценка: leave-one-page-out, логистическая регрессия (C=0.5).", "",
             "| Цель | AUC слов | AUC контроль: Currier | AUC контроль: длина | Перестановки (среднее ± sd, max) | p (перест.) |",
             "|---|---:|---:|---:|---:|---:|"]
    for t in TARGETS:
        v = np.array([float(r[t]) for r in rows])
        y = (v > np.median(v)).astype(int)
        auc_w = loo_auc(X, y)
        auc_c = roc_auc_score(y, cur)
        auc_l = roc_auc_score(y, lengths)
        null = []
        for _ in range(PERMS):
            yp = y.copy()
            rng.shuffle(yp)
            null.append(loo_auc(X, yp))
        null = np.array(null)
        p = float((np.sum(null >= auc_w) + 1) / (PERMS + 1))
        results[t] = {"auc_words": auc_w, "auc_currier_control": float(auc_c), "auc_length_control": float(auc_l),
                      "null_mean": float(null.mean()), "null_sd": float(null.std()), "null_max": float(null.max()), "p_perm": p}
        lines.append(f"| {t} (выше медианы) | {auc_w:.2f} | {auc_c:.2f} | {auc_l:.2f} | "
                     f"{null.mean():.2f} ± {null.std():.2f}, max {null.max():.2f} | {p:.3g} |")
        print(t, results[t], flush=True)
    (OUT / "predict.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "predict.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
