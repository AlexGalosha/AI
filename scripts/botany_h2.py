"""H2: положение строки текста на странице совпадает с высотой объекта того же цвета.

Высота строки: (i + 0.5) / n, где i — номер строки с текстом внутри фолио, n — число таких строк.
  Грубое приближение: транскрипция не содержит координат строк.
Высота объекта: доля пикселей данного цвета (синий, зелёный, коричневый) по 10 горизонтальным
  полосам скана (центральная область, насыщенность ≥ 0.30), нормированная внутри страницы (z).
Статистика по слову w и цвету c: средний z(c, полоса строки) по всем вхождениям w.
Null: перестановка номеров строк внутри каждой страницы (500 раз). Для каждой пары (слово, цвет)
  p = доля перестановок со статистикой не меньше по модулю (двусторонний).
Поправка: Бенджамини–Хохберг по всем парам. Итог: сколько пар значимо при q < 0.05 против null.
Выход: results/botany/h2.{md,json}
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from voynich.ivtff import load_ivtff, words_of  # noqa: E402
import botany_color as bc  # noqa: E402

OUT = ROOT / "results" / "botany"
BANDS = 10
COLORS = ["blue", "green", "brown"]
MIN_PAGES = 8
PERMS = 500
rng = random.Random(20261230)


def band_density(path: Path) -> dict[str, np.ndarray]:
    a = np.asarray(Image.open(path).convert("HSV")).astype(float)
    H, W = a.shape[:2]
    y0, y1, x0, x1 = int(0.08 * H), int(0.92 * H), int(0.08 * W), int(0.92 * W)
    a = a[y0:y1, x0:x1]
    h = a[..., 0] * 360 / 255
    s = a[..., 1] / 255
    col = s >= 0.30
    classes = bc.hue_class(h)
    out = {}
    edges = np.linspace(0, a.shape[0], BANDS + 1).astype(int)
    for c in COLORS:
        m = classes[c] & col
        dens = np.array([m[edges[b]:edges[b + 1]].mean() for b in range(BANDS)])
        out[c] = dens
    return out


def zscore(v: np.ndarray) -> np.ndarray:
    sd = v.std()
    return (v - v.mean()) / sd if sd > 1e-9 else np.zeros_like(v)


def bh(p):
    p = np.asarray(p)
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank, i in zip(range(n, 0, -1), order[::-1]):
        val = min(prev, p[i] * n / rank)
        q[i] = val
        prev = val
    return q


def main() -> None:
    # страницы: строки с текстом в порядке следования
    lines = defaultdict(list)
    for locus in load_ivtff(ROOT / "data/raw/ZL3b-n.txt"):
        ws = [w.lower() for w in words_of(locus.text, "split")]
        if ws:
            lines[locus.page].append(ws)
    pages = [p for p in lines if (ROOT / "docs" / f"{p[1:]}.jpg").exists()]
    dens = {p: band_density(ROOT / "docs" / f"{p[1:]}.jpg") for p in pages}
    zden = {p: {c: zscore(dens[p][c]) for c in COLORS} for p in pages}
    vocab = defaultdict(int)
    for p in pages:
        for w in set(x for ln in lines[p] for x in ln):
            vocab[w] += 1
    words = [w for w, c in vocab.items() if c >= MIN_PAGES]

    # вхождения: слово -> список (страница, индекс строки i)
    occ = defaultdict(list)
    for p in pages:
        for i, ln in enumerate(lines[p]):
            for w in set(ln):
                if vocab.get(w, 0) >= MIN_PAGES:
                    occ[w].append((p, i))

    def band_of(p, i):
        n = len(lines[p])
        return min(BANDS - 1, int((i + 0.5) / n * BANDS))

    def stat_for(w, perm, c):
        vals = []
        for p, i in occ[w]:
            j = perm[p][i] if perm is not None else i
            vals.append(zden[p][c][band_of(p, j)])
        return float(np.mean(vals)) if vals else 0.0

    real = {(w, c): stat_for(w, None, c) for w in words for c in COLORS}

    null_counts = defaultdict(list)
    for _ in range(PERMS):
        perm = {}
        for p in pages:
            order = list(range(len(lines[p])))
            rng.shuffle(order)
            perm[p] = order
        for w in words:
            for c in COLORS:
                null_counts[(w, c)].append(stat_for(w, perm, c))

    pvals = []
    keys = list(real.keys())
    for k in keys:
        nul = np.array(null_counts[k])
        pvals.append(float((np.sum(np.abs(nul) >= abs(real[k])) + 1) / (PERMS + 1)))
    q = bh(pvals)
    sig = [(k, real[k], pv, qq) for k, pv, qq in zip(keys, pvals, q) if qq < 0.05]
    sig.sort(key=lambda x: x[3])

    res = {"pages": len(pages), "words_tested": len(words), "pairs": len(keys),
           "significant_q05": len(sig), "perms": PERMS,
           "expected_under_null_p05": round(0.05 * len(keys), 1),
           "top": [{"word": k[0], "color": k[1], "stat": v, "p": pv, "q": qq} for k, v, pv, qq in sig[:30]]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "h2.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# H2: положение строки текста × высота цвета на странице", "",
          f"Страниц: {len(pages)}; слов (≥{MIN_PAGES} страниц): {len(words)}; пар слово×цвет: {len(keys)}.",
          f"Перестановок строк внутри страниц: {PERMS}.",
          f"Пар с q < 0.05: {len(sig)}. Ожидаемо при нулевой гипотезе по p < 0.05: {0.05*len(keys):.0f}.", "",
          "| Слово | Цвет | Статистика (z) | p | q |", "|---|---|---:|---:|---:|"]
    md += [f"| {k[0]} | {k[1]} | {v:.2f} | {pv:.3g} | {qq:.3g} |" for k, v, pv, qq in sig[:40]]
    (OUT / "h2.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:8]))


if __name__ == "__main__":
    main()
