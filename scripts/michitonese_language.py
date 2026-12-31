"""H6: маргиналии f116v («мичитонез») — написаны ли они орфографией рукописи?

Гипотеза зарегистрирована в docs/HYPOTHESES.md (H6) до запуска скрипта.
Токены строк 2–3 по чтению ZL3b (заголовочные комментарии data/raw/ZL3b-n.txt,
строки 8503–8507) с примирением по фото оператора и литературе (Newbold
«michiton oladabas», Albus, Winkler). Латинские буквы токенов отображаются в
EVA-имена тождественно; токенизация как в рукописи (включая биграф ch —
руко-орфографический разбор voynich.ivtff.glyphs_of).

Модель рукописи: биграммы глифов с маркерами границ слова (ZL3b целиком —
это эталон «как выглядит войничезе», не предсказание на hold-out).
Модель латыни: тот же конструктор на ProMeText/la (26 файлов).
Вердикты по правилам H6: токен «в полосе рукописи» = скор ≥ 5-й процентили
слов рукописи той же длины (±1 символ глифов).

Выход: results/marginalia/f116v_tokens.{json,md}
Запуск: .venv/bin/python scripts/michitonese_language.py
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().__parent__ if False else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.corpus import load_lines  # noqa: E402
from voynich.ivtff import glyphs_of  # noqa: E402

OUT = ROOT / "results/marginalia"
LA = ROOT / "data/external/ProMeText-segmentation/data/training_data/raw/la"
WORD = __import__("re").compile(r"[a-z]+")

# Токены строк 2–3 f116v (чтение ZL3b; <yd> в oladab<yd> даёт два варианта).
TOKENS = [
    {"token": "nuchicon", "zl": "+ nuchicon", "note": "Newbold/фото: anchiton/michiton"},
    {"token": "oladabas", "zl": "oladab<yd>", "note": "финал по фото δ; Newbold «oladabas»"},
    {"token": "oladabyd", "zl": "oladab<yd>", "note": "вариант ZL: y|d в предпоследней позиции", "variant": True},
    {"token": "multod",   "zl": "multo<d>",   "note": "фото: um?le?oδ"},
    {"token": "portad",   "zl": "porta<d>",   "note": "фото: ?so?r?caδ"},
    {"token": "fix",      "zl": "fix",        "note": "фото: six?/ʃix"},
    {"token": "marix",    "zl": "marix",      "note": "фото: ama?r?o"},
    {"token": "mocix",    "zl": "mocix",      "note": "фото: mo?so?o?"},
    {"token": "vix",      "zl": "vix",        "note": "фото: v?x"},
    {"token": "ahra",     "zl": "ahra",       "note": "фото: a?le?a?"},
    {"token": "maria",    "zl": "maria",      "note": "фото: nada?no?"},
]


def build_model(sequences: list[list[str]]):
    """Биграммы с маркерами границ '#'; add-0.5 сглаживание; (log P, total)."""
    bg: Counter = Counter()
    uni: Counter = Counter()
    for seq in sequences:
        s = ["#"] + list(seq) + ["#"]
        uni.update(s)
        bg.update(zip(s, s[1:]))
    total = sum(uni.values())
    model = {}
    for (a, b) in bg:
        model[(a, b)] = math.log((bg[(a, b)] + 0.5) / (uni[a] + 0.5 * total))
    return model, total


def score(seq: list[str], model, total: int) -> float:
    s = ["#"] + list(seq) + ["#"]
    floor = math.log(0.5 / total)  # невиданная биграмма
    out = []
    for a, b in zip(s, s[1:]):
        out.append(model[(a, b)] if (a, b) in model else floor)
    return sum(out) / max(1, len(out))


def pctile(x: float, xs: list[float]) -> float:
    return sum(1 for v in xs if v <= x) / len(xs)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    # рукопись: слова как последовательности глифов
    _, lines = load_lines(ROOT / "data/raw/ZL3b-n.txt")
    ms_words = [glyphs_of(w) for line in lines for w in line if glyphs_of(w)]
    ms_model, ms_total = build_model(ms_words)
    ms_scores_by_len: dict[int, list[float]] = {}
    for w in ms_words:
        s = score(w, ms_model, ms_total)
        for L in (len(w) - 1, len(w), len(w) + 1):
            ms_scores_by_len.setdefault(L, []).append(s)

    # латынь: слова как последовательности букв (плоский список по всему тексту)
    lat_words = []
    for f in sorted(LA.glob("*.txt")):
        text = f.read_text(encoding="utf-8", errors="replace").lower()
        lat_words += WORD.findall(text)
    lat_model, lat_total = build_model(lat_words)
    lat_scores_by_len: dict[int, list[float]] = {}
    for w in lat_words:
        s = score(w, lat_model, lat_total)
        for L in (len(w) - 1, len(w), len(w) + 1):
            lat_scores_by_len.setdefault(L, []).append(s)

    rows = []
    for t in TOKENS:
        g = glyphs_of(t["token"])
        s_ms = score(g, ms_model, ms_total)
        s_lat = score(list(t["token"]), lat_model, lat_total)
        band = ms_scores_by_len.get(len(g), [])
        bl = lat_scores_by_len.get(len(t["token"]), [])
        p_ms = pctile(s_ms, band) if band else float("nan")
        p_lat = pctile(s_lat, bl) if bl else float("nan")
        rows.append({**t, "n_glyphs": len(g), "glyphs": "".join(g),
                     "score_ms": round(s_ms, 3), "pct_ms": round(p_ms, 3),
                     "score_lat": round(s_lat, 3), "pct_lat": round(p_lat, 3),
                     "in_ms_band": bool(p_ms >= 0.05)})

    main_rows = [r for r in rows if not r.get("variant")]
    n_in = sum(1 for r in main_rows if r["in_ms_band"])
    verdict = ("rejected: ≥3 токенов в полосе рукописи — часть «мичитонеза» совместима "
               "с войничезе (гибридная орфография)") if n_in >= 3 else (
        "supported: <3 токенов в полосе; предсказание выполнено" if (10 - n_in) >= 8 else
        "неопределённый исход")
    # «ближайшая модель» — сравнение ПРОЦЕНТИЛЕЙ внутри своих моделей (сырые
    # log P несопоставимы: энтропия глифовой грамматики ниже буквенной)
    closer = {}
    for r in main_rows:
        if r["pct_ms"] != r["pct_ms"] or r["pct_lat"] != r["pct_lat"]:
            closer[r["token"]] = "n/a"
        else:
            closer[r["token"]] = "ms" if r["pct_ms"] > r["pct_lat"] else "lat"

    res = {
        "registration": "docs/HYPOTHESES.md H6 (до запуска)",
        "ms_words": len(ms_words), "lat_words": len(lat_words),
        "tokens": rows,
        "n_main": len(main_rows), "n_in_ms_band": n_in,
        "verdict": verdict,
        "closer_model": closer,
    }
    (OUT / "f116v_tokens.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# H6: «мичитонез» f116v — орфография рукописи или нет?", "",
          f"Модель рукописи: биграммы глифов ZL3b ({len(ms_words)} слов, границы слова как символ);",
          f"модель латыни: ProMeText la ({len(lat_words)} слов). Токены — чтение ZL3b + фото.",
          "«В полосе» = скор ≥ 5-й процентили слов рукописи той же длины.", "",
          "| токен | глифы | скор(MS) | пcntl(MS) | скор(la) | пcntl(la) | в полосе рукописи |",
          "|---|---|---:|---:|---:|---:|---|"]
    for r in rows:
        md.append(f"| {r['token']}{'*' if r.get('variant') else ''} | `{r['glyphs']}` | "
                  f"{r['score_ms']:.2f} | {r['pct_ms']:.2f} | {r['score_lat']:.2f} | "
                  f"{r['pct_lat']:.2f} | {'✅ да' if r['in_ms_band'] else 'нет'} |")
    md += ["", f"**Вердикт H6 ({len(main_rows)} основных токенов): {n_in} в полосе рукописи — {verdict}.**", "",
           f"Ближе к какой модели (описательно): " +
           ", ".join(f"{k}→{v}" for k, v in res["closer_model"].items()) + ".", "",
           "`*` — вариант чтения (не входит в счёт вердикта).", "",
           "Интерпретация:"]
    if n_in < 3:
        md += ["- токены «мичитонеза» систематически нарушают войничезе-законы (позиционные",
               "  запреты: m/n в начале слова, редкие цепочки), т.е. маргиналии НЕ написаны",
               "  орфографией рукописи — независимое подтверждение позиции voynich.nu;",
               "  вместе с §H5: писец маргиналий работал с реальным инвентарём глифов (таблица f1r),",
               "  но писал по-своему — картина «владелец/дешифровщик, а не автор рукописи»."]
    else:
        md += ["- часть токенов совместима с войничезе: гипотеза чистой не-орфографии опровергнута;"]
    md += ["- оговорка: чтение маргиналий приблизительное (см. варианты в ZL и литературе);",
           "  вывод относится к этому чтению, не к «мичитонезу вообще»."]
    (OUT / "f116v_tokens.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
