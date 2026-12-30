"""f1r: транскрипция ZL3b с обратным порядком слов в каждой строке, рендер шрифтом Voynich EVA.

Шрифт: data/external/voynich-unicode/Voynich/VoynichEVA.ttf (Kreative Software / Voynich Unicode;
не в git). Букв EVA ↔ глиф один к одному; составные знаки (ch, sh, ckh, cth, ...) в шрифте без лигатур,
поэтому выводятся как последовательность букв (приближение).
Порядок строк сохранён; меняется только порядок слов внутри строки.
Выход: results/render/f1r_reversed_eva.png и results/render/f1r_reversed.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from voynich.ivtff import load_ivtff, words_of  # noqa: E402

FONT = ROOT / "data/external/voynich-unicode/Voynich/VoynichEVA.ttf"
OUT = ROOT / "results/render"
SIZE = 56
MARGIN = 60
LINE_H = 110
ALLOWED = set("abcdefghiklmnopqrstyxjuq?'")  # символы EVA, которые есть в шрифте

loci = [l for l in load_ivtff(ROOT / "data/raw/ZL3b-n.txt") if l.page == "f1r"]
lines_txt = []
for l in loci:
    ws = [w.lower() for w in words_of(l.text, "split")]
    ws = [w for w in ws if w]
    if not ws:
        continue
    rev = list(reversed(ws))
    lines_txt.append(" ".join(rev))

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "f1r_reversed.txt").write_text("\n".join(lines_txt) + "\n", encoding="utf-8")

font = ImageFont.truetype(str(FONT), SIZE)
widest = max(font.getlength("".join(ch for ch in ln if ch in ALLOWED or ch == " ")) for ln in lines_txt)
width = int(widest + 2 * MARGIN)
height = MARGIN * 2 + LINE_H * len(lines_txt)
img = Image.new("RGB", (width, height), (250, 245, 230))
d = ImageDraw.Draw(img)
for i, line in enumerate(lines_txt):
    text = "".join(ch for ch in line if ch in ALLOWED or ch == " ")
    d.text((MARGIN, MARGIN + i * LINE_H), text, font=font, fill=(40, 30, 20))
img.save(OUT / "f1r_reversed_eva.png")
print(f"строк {len(lines_txt)}; слов {sum(len(s.split()) for s in lines_txt)}")
print(lines_txt[0])
