"""Выбор уровня анализа (глиф или слово) для проверки гипотез (PLAN, этап 4).

Две проверки, на которых основано решение (docs/HYPOTHESES.md):
1. Устойчивость к транскрипции. Одна и та же рукопись в разных транскрипциях (ZL3b, IT2a, RF1b, VT0e, LSI).
   Глифовый стык (junction obs/exp) должен совпадать, а словные метрики зависят от решений о пробелах.
   IT_ivtff_1a — другая версия того же итальянского текста (отличается в части локусов; число
   различающихся локусов печатается скриптом).
   Транскрипции в другом алфавите (GC2a, CD2a, FG2a) не парсятся по EVA-словам и не сравниваются.
2. Разделение рукописи и контролей при N=5000. Для каждой метрики: разность средних в единицах
   объединённого разброса (z). Берём results/controls/n5000/metrics.json (его пишет length_matched.py).

Выход: results/level/level_choice.md и .json
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voynich.ivtff import load_ivtff, words_of  # noqa: E402
from voynich.metrics import metrics, take_tokens  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "results" / "level"
TRANSCRIPTIONS = ["ZL3b-n", "IT2a-n", "IT_ivtff_1a", "RF1b-e", "VT0e-n", "LSI_ivtff_0d"]
N = 5000
SEPARATION_METRICS = ["ttr", "hapax_share_of_types", "mean_word_glyphs", "word_cond_entropy_bits_H(w|prev)",
                      "glyph_cond_entropy_bits_H(g|prev)", "cond_yq_ratio", "junction_yq_ratio"]
CONTROLS = ["naibbe_la", "naibbe_it", "markov_zl (k=2, слово)", "shuffle_zl", "rugg_zl", "copymod_zl",
            "charmarkov_k2_через_пробел"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def transcription_table() -> list[dict]:
    wa = [w for w in (words_of(l.text, "split") for l in load_ivtff(RAW / "IT2a-n.txt")) if w]
    wb = [w for w in (words_of(l.text, "split") for l in load_ivtff(RAW / "IT_ivtff_1a.txt")) if w]
    same = sum(x == y for x, y in zip(wa, wb))
    print(f"IT2a-n и IT_ivtff_1a: SHA-256 {'совпадают' if sha(RAW / 'IT2a-n.txt') == sha(RAW / 'IT_ivtff_1a.txt') else 'различаются'}; "
          f"строк с одинаковыми словами: {same} из {len(wa)}")
    rows = []
    for name in TRANSCRIPTIONS:
        lines = [words_of(l.text, "split") for l in load_ivtff(RAW / f"{name}.txt")]
        lines = [l for l in lines if l]
        full = metrics(lines)
        part = metrics(take_tokens(lines, N))
        rows.append({
            "transcription": name, "tokens": full["tokens"], "types": full["types"],
            "ttr_full": full["ttr"], "mean_word_glyphs": full["mean_word_glyphs"],
            "junction_full": full["junction_yq_ratio"],
            "ttr_N": part["ttr"], "junction_N": part["junction_yq_ratio"],
        })
    return rows


def separation_table() -> list[dict]:
    d = json.loads((ROOT / "results" / "controls" / "n5000" / "metrics.json").read_text(encoding="utf-8"))
    zm, zs = d["ZL3b"]["mean"], d["ZL3b"]["sd"]
    rows = []
    for k in SEPARATION_METRICS:
        z = {}
        for c in CONTROLS:
            st = d["controls"][c]["stats"].get(k)
            if not st or zm.get(k) is None:
                z[c] = None
                continue
            sd = (zs.get(k, 0) ** 2 + st["sd"] ** 2) ** 0.5
            z[c] = round((zm[k] - st["mean"]) / sd, 1) if sd else None
        rows.append({"metric": k, "level": "глиф" if k.startswith(("junction", "cond_yq", "glyph")) else "слово/лексика",
                     "z": z})
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tr = transcription_table()
    sep = separation_table()
    (OUT / "level_choice.json").write_text(json.dumps({"transcriptions": tr, "separation": sep},
                                                      ensure_ascii=False, indent=2), encoding="utf-8")
    L = ["# Выбор уровня анализа: глиф или слово", "",
         "## 1. Одна рукопись, разные транскрипции", "",
         "| Транскрипция | Токены | Типы | TTR (всё) | Длина слова | Стык obs/exp (всё) | TTR (N=5000) | Стык obs/exp (N=5000) |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in tr:
        L.append(f"| {r['transcription']} | {r['tokens']} | {r['types']} | {r['ttr_full']:.3f} | "
                 f"{r['mean_word_glyphs']:.2f} | {r['junction_full']:.2f} | {r['ttr_N']:.3f} | {r['junction_N']:.2f} |")
    L += ["", "## 2. Разделение рукописи и контролей при N=5000 (z: разность в единицах объединённого разброса)", "",
          "| Метрика | Уровень | " + " | ".join(CONTROLS) + " |", "|---|---|" + "---:|" * len(CONTROLS)]
    for r in sep:
        cells = ["—" if r["z"][c] is None else f"{r['z'][c]}" for c in CONTROLS]
        L.append(f"| {r['metric']} | {r['level']} | " + " | ".join(cells) + " |")
    text = "\n".join(L) + "\n"
    (OUT / "level_choice.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
