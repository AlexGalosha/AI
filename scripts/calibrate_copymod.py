"""Подбор параметров copy-and-modify под лексику ZL3b (TTR, hapax, H(w|prev)).

Критерий: близость к ZL3b по TTR, доле hapax и условной энтропии слов (без смотрения на стык y|q).
Стык y|q смотрим только после выбора — чтобы не подгонять модель под нужный результат.
Выход: results/controls/copymod_calibration.md
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402
from voynich.metrics import metrics, rechunk  # noqa: E402
from make_controls import copy_modify_words  # noqa: E402

zl_lines = [words_of(l.text) for l in load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")]
zl_lines = [l for l in zl_lines if l]
n = sum(len(l) for l in zl_lines)
lens = [len(l) for l in zl_lines]
zl = metrics(zl_lines, glyphs_of)

grid = list(itertools.product([30, 200, 1000], [0.02, 0.05, 0.1], [0.5, 0.7, 0.8, 0.9], [0.3, 0.7, 0.95]))
rows = []
for window, p_new, p_exact, p_two in grid:
    lines = rechunk(copy_modify_words(zl_lines, n, 1234, window=window, p_new=p_new, p_exact=p_exact, p_two=p_two), lens)
    m = metrics(lines, glyphs_of)
    dist = (abs(m["ttr"] - zl["ttr"]) / zl["ttr"]
            + abs(m["hapax_share_of_types"] - zl["hapax_share_of_types"]) / zl["hapax_share_of_types"]
            + abs(m["word_cond_entropy_bits_H(w|prev)"] - zl["word_cond_entropy_bits_H(w|prev)"]) / zl["word_cond_entropy_bits_H(w|prev)"])
    rows.append((dist, window, p_new, p_exact, p_two, m))
rows.sort(key=lambda r: r[0])

out = ["# Калибровка copy-and-modify под ZL3b (только лексика)", "",
       f"ZL3b: TTR={zl['ttr']}, hapax={zl['hapax_share_of_types']}, H(w|prev)={zl['word_cond_entropy_bits_H(w|prev)']}", "",
       "| окно | p_new | p_exact | p_two | ошибка | TTR | hapax | H(w|prev) |", "|---|---|---|---|---|---|---|---|"]
for dist, w, pn, pe, pt, m in rows[:12]:
    out.append(f"| {w} | {pn} | {pe} | {pt} | {dist:.3f} | {m['ttr']} | {m['hapax_share_of_types']} | {m['word_cond_entropy_bits_H(w|prev)']} |")
best = rows[0]
out += ["", f"Выбрано: window={best[1]}, p_new={best[2]}, p_exact={best[3]}, p_two={best[4]} (наименьшая суммарная относительная ошибка).",
        "Замечание: даже лучшая конфигурация не воспроизводит одновременно TTR, hapax и H(w|prev) ZL3b. Модель — упрощение, не точная копия Timm & Schinner."]
(ROOT / "results" / "controls").mkdir(parents=True, exist_ok=True)
(ROOT / "results" / "controls" / "copymod_calibration.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
