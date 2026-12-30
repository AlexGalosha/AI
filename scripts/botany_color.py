"""Шаг 1: объективные цветовые признаки страниц (без ручной разметки).

Для каждого скана (docs/*.jpg): HSV, центральная область (без рамки книги), пиксели с
насыщенностью >= SAT. Класс по оттенку: синий, зелёный, красный, коричневый/охра, жёлтый.
Признаки: доля каждого класса от всей центральной области; доля синего/зелёного/коричневого
в верхней, средней и нижней трети страницы (для проверки H2 позже).

Проверки:
1. Устойчивость: пороги насыщенности 0.30 и 0.40 — корреляция Спирмена признаков.
2. Согласие с ручной разметкой (results/botany/catalog.tsv): AUC признака для ручных меток
   «синий цветок» (64 страницы), «красные элементы», «корнеплоды», «колючие/резные листья».
Выход: results/botany/color_features.{csv,md,json}
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import botany_words as bw  # noqa: E402

OUT = ROOT / "results" / "botany"
CLASSES = {"blue": (190, 260), "green": (70, 170), "red": (340, 15), "brown": (15, 45), "yellow": (45, 70)}


def hue_class(h: np.ndarray) -> dict[str, np.ndarray]:
    out = {}
    for name, (lo, hi) in CLASSES.items():
        out[name] = ((h >= lo) & (h < hi)) if lo < hi else ((h >= lo) | (h < hi))
    return out


def page_features(path: Path, sat_thr: float) -> dict[str, float]:
    im = Image.open(path).convert("HSV")
    a = np.asarray(im).astype(float)
    H, W = a.shape[:2]
    y0, y1, x0, x1 = int(0.08 * H), int(0.92 * H), int(0.08 * W), int(0.92 * W)
    a = a[y0:y1, x0:x1]
    h = a[..., 0] * 360 / 255
    s = a[..., 1] / 255
    area = s.size
    col = s >= sat_thr
    feats = {}
    classes = hue_class(h)
    for name, m in classes.items():
        feats[f"frac_{name}"] = float((m & col).sum() / area)
    n = a.shape[0]
    for band, (ya, yb) in {"top": (0, n // 3), "mid": (n // 3, 2 * n // 3), "bot": (2 * n // 3, n)}.items():
        for name in ("blue", "green", "brown"):
            m = classes[name] & col
            feats[f"{name}_{band}"] = float(m[ya:yb].sum() / max(1, (m.sum())) ) if m.sum() else 0.0
    return feats


def main() -> None:
    scans = sorted(ROOT.glob("docs/*.jpg"), key=lambda p: (int(re.match(r"(\d+)", p.stem).group(1)), p.stem))
    rows = {}
    rows_strict = {}
    for p in scans:
        key = "f" + p.stem
        rows[key] = page_features(p, 0.30)
        rows_strict[key] = page_features(p, 0.40)
    keys = list(rows)
    names = list(rows[keys[0]].keys())
    M = np.array([[rows[k][n] for n in names] for k in keys])
    M2 = np.array([[rows_strict[k][n] for n in names] for k in keys])
    stab = {n: float(spearmanr(M[:, i], M2[:, i]).statistic) for i, n in enumerate(names)}

    cat = {("f" + r["folio"]): r for r in csv.DictReader((OUT / "catalog.tsv").open(encoding="utf-8"), delimiter="\t")}
    manual = {}
    for k in keys:
        f = bw.features(cat[k])
        manual[k] = {
            "синий цветок": f["синий цветок"],
            "красные элементы": f["красный элемент (корень/ягода)"],
            "корнеплоды": f["корнеплод/клубень/узел"],
            "колючие/резные листья": f["колючие/резные листья"],
        }
    auc = {}
    for mname in manual["f1r"].keys():
        y = np.array([int(manual[k][mname]) for k in keys])
        if y.min() == y.max():
            continue
        for i, n in enumerate(names):
            if n.startswith("frac_"):
                auc[(mname, n)] = float(roc_auc_score(y, M[:, i]))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "color_features.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["page"] + names)
        for k, row in zip(keys, M):
            w.writerow([k] + [round(x, 4) for x in row])
    md = ["# Цветовые признаки страниц (объективно, из пикселей)", "",
          f"Страниц: {len(keys)}. Порог насыщенности 0.30 (повтор 0.40 для устойчивости).", "",
          "## Устойчивость (Спирмен между порогами 0.30 и 0.40)", "", "| Признак | ρ |", "|---|---:|"]
    md += [f"| {n} | {stab[n]:.2f} |" for n in names if n.startswith("frac_")]
    md += ["", "## AUC признака для ручной метки (разметка catalog.tsv)", "",
           "| Ручная метка | Признак | AUC |", "|---|---|---:|"]
    md += [f"| {m} | {n} | {v:.2f} |" for (m, n), v in sorted(auc.items(), key=lambda x: -abs(x[1] - 0.5))]
    (OUT / "color_features.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "color_features.json").write_text(json.dumps({"stability": stab, "auc": {f"{m}|{n}": v for (m, n), v in auc.items()}},
                                                        ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
