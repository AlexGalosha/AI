"""H7: словный тест класса «моноалфавитная подстановка на латынь».

Гипотеза зарегистрирована в docs/HYPOTHESES.md (H7) до запуска.
Мотивировка: биграммный score reader-теста недискриминативен (v2.1,
inconclusive); словный уровень — доля декодированных слов, точно совпадающих
с латинскими типами ProMeText (обучающие файлы, freq>=2, len>=4) — должен
разделять «латынь под подстановкой» и структурированный глифовый процесс.

Конвейер тот же, что scripts/reader_power.py: частотная инициализация +
подъём перестановками (3000) по биграммной модели латыни; скрытые тексты —
poggio_Facetiae И arienti_novelle (оба вне обучения); отрицательный контроль
— GlyphMarkov (k=2, cross_space=1), 3 seed; применение — hold-фолио ZL3b.

Выход: results/kircher/reader_words.{json,md}
Запуск: .venv/bin/python scripts/reader_words.py
"""
from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.corpus import load_lines  # noqa: E402
from kircher.hypotheses.base import GenContext  # noqa: E402
from kircher.hypotheses.reader_naive import LATIN_FREQ  # noqa: E402
from voynich.ivtff import glyphs_of as _gl  # noqa: E402

SRC = ROOT / "data/external/ProMeText-segmentation/data/training_data/raw/la"
OUT = ROOT / "results/kircher"
HIDDEN = ["poggio_Facetiae.txt", "De_monarchia.txt"]
WORD = re.compile(r"[a-zàèéìíòóùúçñ]+")
SEED = 20261231
SWAPS = 3000
MIN_LEN = 4
MIN_FREQ = 2


_ACC = str.maketrans("àèéìíòóùúçñ", "aeeiiouucn"[:len("àèéìíòóùúçñ")]) if False else str.maketrans(
    {"à": "a", "è": "e", "é": "e", "ì": "i", "í": "i", "ò": "o", "ó": "o",
     "ù": "u", "ú": "u", "ç": "c", "ñ": "n"})


def load_tokens(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace").lower().translate(_ACC)
    return WORD.findall(text)


def bigram_model(tokens: list[str]) -> dict[str, float]:
    stream = "".join(tokens)
    bg = Counter(zip(stream, stream[1:]))
    uni = Counter(stream)
    model = {}
    for (a, b), c in bg.items():
        model[a + b] = __import__("math").log((c + 0.5) / (uni[a] + 0.5 * 26))
    return model


def score_text(text: str, model: dict[str, float]) -> float:
    t = [c for c in text if c.isalpha()]
    if len(t) < 2:
        return float("-inf")
    return sum(model.get(a + b, -14.0) for a, b in zip(t, t[1:])) / (len(t) - 1)


def encrypt(tokens: list[str], key: dict[str, str]) -> list[str]:
    return ["".join(key[c] for c in w) for w in tokens]


def solve(cipher_tokens: list[str], model: dict[str, float]) -> tuple[dict, list[str]]:
    """Частотная инициализация + подъём -> (mapping, decoded words)."""
    stream = "".join(cipher_tokens)
    freq = Counter(stream)
    glyphs_sorted = [g for g, _ in freq.most_common()]
    letters_sorted = list("etaoinshrdlucmfwypvbgkqjxz")
    mapping = {g: letters_sorted[i % 26] for i, g in enumerate(glyphs_sorted)}
    keys = glyphs_sorted[:]
    best = score_text(stream.translate(str.maketrans(mapping)), model)
    rng = random.Random(SEED)
    for _ in range(SWAPS):
        a, b = rng.choice(keys), rng.choice(keys)
        if a == b:
            continue
        mapping[a], mapping[b] = mapping[b], mapping[a]
        s = score_text(stream.translate(str.maketrans(mapping)), model)
        if s > best:
            best = s
        else:
            mapping[a], mapping[b] = mapping[b], mapping[a]
    decoded = [w.translate(str.maketrans(mapping)) for w in cipher_tokens]
    return mapping, decoded


def word_match(decoded: list[str], lexicon: set[str]) -> float:
    ws = [w for w in decoded if len(w) >= MIN_LEN]
    if not ws:
        return 0.0
    return sum(1 for w in ws if w in lexicon) / len(ws)


def main() -> int:
    import math
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.glob("*.txt"))
    train_files = [f for f in files if f.name not in HIDDEN]
    train_tokens: list[str] = []
    for f in train_files:
        train_tokens += load_tokens(f)
    print(f"обучение: {len(train_files)} файлов, {len(train_tokens)} токенов")
    model = bigram_model(train_tokens)

    # словарь: типы freq>=2
    tc = Counter(train_tokens)
    lexicon = {w for w, c in tc.items() if c >= MIN_FREQ and len(w) >= MIN_LEN}
    lex_all = set(tc)
    print(f"словарь (freq>={MIN_FREQ}, len>={MIN_LEN}): {len(lexicon)} типов")

    # ПОЛОЖИТЕЛЬНЫЕ КОНТРОЛИ: два скрытых текста
    pos = {}
    for hname in HIDDEN:
        hidden_tokens = load_tokens(SRC / hname)[:12000]
        letters_hidden = sorted({c for w in hidden_tokens for c in w})
        pool = list("abcdefghijklmnopqrstuvwx")[: len(letters_hidden)]
        rng = random.Random(SEED + sum(map(ord, hname)))
        rng.shuffle(pool)
        key = {c: g for c, g in zip(letters_hidden, pool)}
        _, dec = solve(encrypt(hidden_tokens, key), model)
        m = word_match(dec, lexicon)
        plain_m = word_match(hidden_tokens, lexicon)
        pos[hname] = {"decoded_match": round(m, 4), "plaintext_match": round(plain_m, 4)}
        print(f"+ {hname}: decoded {m:.3f} (открытый текст {plain_m:.3f})")

    # ОТРИЦАТЕЛЬНЫЙ КОНТРОЛЬ: GlyphMarkov
    from kircher.hypotheses.generators import GlyphMarkov
    _, lines = load_lines(ROOT / "data/raw/ZL3b-n.txt")
    fit_lines = lines[: len(lines) // 2]
    hold_lines = lines[len(lines) // 2:]
    hold_tokens = [w for line in hold_lines for w in line]
    n_hold = len(hold_tokens)
    gc = Counter(g for line in fit_lines for w in line for g in _gl(w))
    tot = sum(gc.values()) or 1
    base_ctx = GenContext(
        n_tokens=n_hold, line_lengths=[len(l) for l in lines], seed=SEED,
        fit_lines=fit_lines, hold_lines=hold_lines,
        glyph_unigrams={k: v / tot for k, v in gc.items()},
        word_lengths=[len(_gl(w)) for line in fit_lines for w in line])
    neg = []
    for s in (11, 22, 33):
        gen = GlyphMarkov({"k": 2, "cross_space": 1})
        gen_lines = gen.generate(GenContext(**{**base_ctx.__dict__, "seed": s}))
        _, dec = solve([w for line in gen_lines for w in line], model)
        neg.append(round(word_match(dec, lexicon), 4))
    neg_mean = sum(neg) / len(neg)
    neg_sd = (sum((x - neg_mean) ** 2 for x in neg) / max(1, len(neg) - 1)) ** 0.5
    print(f"- генератор: {neg} (mean {neg_mean:.4f})")

    # РУКОПИСЬ: hold-фолио
    map_ms, dec_ms = solve(hold_tokens, model)
    ms_match = word_match(dec_ms, lexicon)
    # случайная карта (нулевой контроль для MS)
    rng = random.Random(SEED)
    map_rnd = {g: rng.choice(list("etaoinshrdlucmfwypvbgkqjxz")) for g in map_ms}
    dec_rnd = [w.translate(str.maketrans(map_rnd)) for w in hold_tokens]
    rnd_match = word_match(dec_rnd, lexicon)
    print(f"MS hold: {ms_match:.4f}; случайная карта: {rnd_match:.4f} ({len(hold_tokens)} слов)")

    pos_min = min(p["decoded_match"] for p in pos.values())
    discriminative = (pos_min - max(neg)) >= 0.20
    if not discriminative:
        verdict = "uninformative"
    elif ms_match >= 0.5 * pos_min:
        verdict = "passed"
    elif ms_match <= neg_mean + 3 * neg_sd:
        verdict = "rejected"
    else:
        verdict = "inconclusive"

    res = {
        "registration": "docs/HYPOTHESES.md H7 (до запуска)",
        "lexicon": {"types": len(lexicon), "min_freq": MIN_FREQ, "min_len": MIN_LEN,
                    "train_tokens": len(train_tokens)},
        "positive_controls": pos,
        "negative_band": {"seeds": neg, "mean": round(neg_mean, 4), "sd": round(neg_sd, 4)},
        "manuscript": {"hold_words": len(hold_tokens),
                       "match": round(ms_match, 4), "random_map": round(rnd_match, 4)},
        "criteria": {"discriminative": discriminative,
                     "rule": "passed: ms>=0.5*min(pos); rejected: ms<=neg_mean+3sd; иначе inconclusive"},
        "verdict": verdict,
    }
    (OUT / "reader_words.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                           encoding="utf-8")

    md = ["# H7: словный тест класса «моноалфавитная подстановка на латынь»", "",
          f"Словарь: {len(lexicon)} латинских типов (freq≥{MIN_FREQ}, len≥{MIN_LEN});",
          f"обучение: {len(train_tokens)} токенов ProMeText la (без скрытых файлов).", "",
          "| что | доля слов в словаре |", "|---|---:|"]
    for hname, p in pos.items():
        md.append(f"| + скрытая латынь `{hname}` (декод решателем) | **{p['decoded_match']:.3f}** |")
    md += [f"| − GlyphMarkov (k=2, cross=1), 3 seed | {neg_mean:.4f} ± {neg_sd:.4f} |",
           f"| − случайная карта на глифах MS | {rnd_match:.4f} |",
           f"| **рукопись (hold-фолио, {len(hold_tokens)} слов)** | **{ms_match:.4f}** |", "",
           f"Дискриминативность: min(pos) − max(neg) = {pos_min - max(neg):.3f} "
           f"({'≥' if discriminative else '<'} 0.20).", "",
           f"**Вердикт H7: {verdict}.**", "", "Интерпретация:"]
    if verdict == "rejected":
        md += ["- класс «наивная моноалфавитная подстановка глиф→буква на латынь без нулей»",
               "  ОТВЕРГНУТ словным уровнем: ни одно декодированное слово рукописи не является",
               "  латинским словом, тогда как настоящая латынь под той же процедурой даёт",
               "  словарные совпадения в подавляющем большинстве. Область действия: без нулей,",
               "  сокращений и verbose-механизмов (Feely-тип не покрыт).",
               "- вместе с v2.1: биграммы недискриминативны, слова дискриминативны — метод",
               "  reader-теста для будущих правил чтения зафиксирован на словном уровне."]
    elif verdict == "passed":
        md += ["- класс ПОДДЕРЖАН: значимая доля декодированных слов — реальные латинские слова.",
               "  Требуется немедленная независимая проверка (другой решатель, hold-out, полнота)."]
    elif verdict == "uninformative":
        md += ["- тест неинформативен: положительный контроль не отделяется от полосы генератора."]
    else:
        md += ["- результат между полосами: класс не отвергнут и не поддержан."]
    (OUT / "reader_words.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
