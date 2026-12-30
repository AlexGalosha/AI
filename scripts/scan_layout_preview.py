"""Превью для ручной разметки промежутков на скане (2r, нижний левый блок).

Выход:
  results/scans/<page>_<block>_preview.jpg — изображение с пронумерованными строками (L) и промежутками (G)
  results/scans/<page>_<block>_gaps.tsv — таблица для заполнения: строка, промежуток, координаты, ширина,
    колонки mapped_locus и mapped_after_word (заполняете вручную)
Параметры блока заданы вручную (x0, x1, y0, y1) и порог промежутка GAP_MIN.
"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PAGE = "2r"
BLOCK = "bottom_left"
X0, X1, Y0, Y1 = 190, 640, 990, 1230
GAP_MIN = 6
MIN_LINE_H = 8

im = Image.open(ROOT / "docs" / f"{PAGE}.jpg").convert("RGB")
a = np.asarray(im).astype(float)
gray = a.mean(axis=2)
sat = a.max(axis=2) - a.min(axis=2)
mask = (gray < 110) & (sat < 60)
m = mask[Y0:Y1, X0:X1]

rows = m.sum(axis=1)
thr = max(3, 0.08 * rows.max())
on = rows > thr
bands, s = [], None
for i, v in enumerate(on):
    if v and s is None:
        s = i
    if not v and s is not None:
        if i - s >= MIN_LINE_H:
            bands.append((s, i))
        s = None
if s is not None and len(on) - s >= MIN_LINE_H:
    bands.append((s, len(on)))

canvas = im.crop((X0, Y0, X1, Y1)).copy()
d = ImageDraw.Draw(canvas)
out_rows = []
for li, (ya, yb) in enumerate(bands, start=1):
    band = m[ya:yb]
    cols = band.sum(axis=0) > 0
    gaps, run, started, start_x = [], 0, False, None
    xs = np.where(cols)[0]
    if len(xs) == 0:
        continue
    # промежутки между ink-колонками длиной >= GAP_MIN
    prev = xs[0]
    for x in xs[1:]:
        if x - prev - 1 >= GAP_MIN:
            gaps.append((prev + 1, x - 1))
        prev = x
    d.rectangle([0, ya, 8, yb], outline=(255, 0, 0))
    d.text((10, ya), f"L{li}", fill=(255, 0, 0))
    for gi, (ga, gb) in enumerate(gaps, start=1):
        d.line([(ga, ya), (ga, yb)], fill=(0, 0, 255), width=1)
        d.text((ga + 1, ya - 10), f"G{li}.{gi}", fill=(0, 0, 255))
        out_rows.append((li, gi, ga + X0, gb + X0, gb - ga + 1, ya + Y0, yb + Y0, "", ""))

outdir = ROOT / "results" / "scans"
outdir.mkdir(parents=True, exist_ok=True)
canvas = canvas.resize((canvas.width * 2, canvas.height * 2))
canvas.save(outdir / f"{PAGE}_{BLOCK}_preview.jpg", quality=90)
with open(outdir / f"{PAGE}_{BLOCK}_gaps.tsv", "w", encoding="utf-8") as f:
    f.write("line\tgap\tx0\tx1\twidth\ty0\ty1\tmapped_locus\tmapped_after_word\n")
    for r in out_rows:
        f.write("\t".join(str(x) for x in r) + "\n")
print(f"строк {len(bands)}, промежутков {len(out_rows)}")
