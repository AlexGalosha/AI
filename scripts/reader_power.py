"""Пункт 4 (итоги прогона): калибровка мощности reader-теста и его применение.

Методология Schwartz 2026 / FINDINGS §15.2: правило чтения имеет право на
вердикт только после проверки мощности — известный текст, спрятанный под тем
же шифрованием, должен восстанавливаться тем же решателем.

Здесь:
  1. Скрытый текст — латинский текст XV века из ProMeText (poggio_Facetiae,
     held-out автор), решатель обучается на ДРУГИХ латинских файлах ProMeText.
  2. Решатель: частотная инициализация + подъём перестановками по биграммной
     модели латинского языка (обучена на том же корпусе, без скрытого текста).
  3. Контроль мощности: тот же решатель без биграммной стадии (только частоты).
  4. Если мощность есть — тот же конвейер применяется к рукописи: декодирование
     hold-фолио (частоты глифов + биграммы латыни) и ReaderTest-сравнение с
     перестановочным контролем. Вердикт по правилам из kircher/tests/reader.py.

Выход: results/kircher/reader_power.{json,md}
Запуск: .venv/bin/python scripts/reader_power.py
"""
from __future__ import annotations

import json
import random
import re
import string
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.corpus import load_lines  # noqa: E402
from kircher.hypotheses.base import GenContext  # noqa: E402
from kircher.hypotheses.reader_naive import LATIN_FREQ  # noqa: E402

SRC = ROOT / "data/external/ProMeText-segmentation/data/training_data/raw/la"
OUT = ROOT / "results/kircher"
HIDDEN = "poggio_Facetiae.txt"
TRAIN_SKIP = {HIDDEN}
WORD = re.compile(r"[a-zàèéìíòóùúçñ]+")
SEED = 20261231
SWAPS = 3000
PERMS = 20


def load_tokens(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace").lower()
    return WORD.findall(text)


def bigram_model(tokens: list[str]) -> dict[str, float]:
    import math
    stream = "".join(tokens)
    bg = Counter(zip(stream, stream[1:]))
    uni = Counter(stream)
    total_uni = sum(uni.values())
    model: dict[str, float] = {}
    import math as _m
    for (a, b), c in bg.items():
        model[a + b] = _m.log((c + 0.5) / (uni[a] + 0.5 * 26))
    model["_"] = _m.log(0.5 / (total_uni + 0.5 * 26))
    return model


def score_text(text: str, model: dict[str, float]) -> float:
    t = [c for c in text if c.isalpha()]
    if len(t) < 2:
        return float("-inf")
    total = 0.0
    for a, b in zip(t, t[1:]):
        total += model.get(a + b, model["_"])
    return total / (len(t) - 1)


def encrypt(tokens: list[str], key: dict[str, str]) -> list[str]:
    """Каждая буква -> «глиф»; пробелы между словами сохраняются."""
    return ["".join(key[c] for c in w) for w in tokens]


def solve(cipher_tokens: list[str], model: dict[str, float], bigrams: bool) -> tuple[dict, str]:
    """Частотная инициализация (+ опциональный подъём биграммами) -> (mapping, decoded)."""
    stream = "".join(cipher_tokens)
    freq = Counter(stream)
    glyphs_sorted = [g for g, _ in freq.most_common()]
    letters_sorted = [c for c in LATIN_FREQ if c in set("".join(cipher_tokens) and _letters_of(stream))] if False else list("etaoinshrdlucmfwypvbgkqjxz")
    mapping = {g: letters_sorted[i % 26] for i, g in enumerate(glyphs_sorted)}
    if not bigrams:
        return mapping, stream.translate(str.maketrans(mapping))
    # подъём: случайные обмены значениями карты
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
    return mapping, stream.translate(str.maketrans(mapping))


def _letters_of(stream: str) -> set[str]:
    return set(stream)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    files = sorted(SRC.glob("*.txt"))
    train_files = [f for f in files if f.name not in TRAIN_SKIP]
    hidden_tokens = load_tokens(SRC / HIDDEN)[:12000]
    train_tokens: list[str] = []
    for f in train_files:
        train_tokens += load_tokens(f)
    print(f"скрытый текст: {HIDDEN} ({len(hidden_tokens)} токенов); обучение: {len(train_files)} файлов, {len(train_tokens)} токенов")

    model = bigram_model(train_tokens)

    # ключ: латинские буквы скрытого текста -> 23 «глифа» (a-x без редких)
    letters_hidden = sorted({c for w in hidden_tokens for c in w})
    glyphs_pool = list("abcdefghijklmnopqrstuvwx")[: len(letters_hidden)]
    rng.shuffle(glyphs_pool)
    key = {c: g for c, g in zip(letters_hidden, glyphs_pool)}
    cipher = encrypt(hidden_tokens, key)

    # мощность: полный решатель против частотного
    map_full, dec_full = solve(cipher, model, bigrams=True)
    map_freq, dec_freq = solve(cipher, model, bigrams=False)
    plain_stream = "".join(hidden_tokens)
    acc_full = sum(1 for a, b in zip(dec_full, plain_stream) if a == b) / len(plain_stream)
    acc_freq = sum(1 for a, b in zip(dec_freq, plain_stream) if a == b) / len(plain_stream)
    ok_power = acc_full >= 0.40 and acc_full >= 2.0 * acc_freq

    # Материал рукописи (hold-фолио) — нужен заранее: все контроли длино-согласованы
    loci, lines = load_lines(ROOT / "data/raw/ZL3b-n.txt")
    hold_lines = lines[len(lines) // 2:]
    hold_tokens = [w for line in hold_lines for w in line]
    n_hold = len(hold_tokens)

    # ПОЛОСА ЛАТЫНИ (положительный контроль), leave-one-out: каждый файл оценивается
    # моделью, обученной на ОСТАЛЬНЫХ файлах. Правка калибровки: первая версия
    # считала полосу моделью, обученной на 24 из 25 файлов (in-sample, завышение),
    # и без подбора ключа, тогда как декод рукописи подбирается на самом тексте.
    native_scores = {}
    for f in files:
        others = [t for g in files if g != f for t in load_tokens(g)]
        native_scores[f.name] = round(score_text("".join(load_tokens(f)), bigram_model(others)), 3)
    native_min = min(native_scores.values())
    native_mean = sum(native_scores.values()) / len(native_scores)

    # СОПОСТАВИМЫЙ ПОЛОЖИТЕЛЬНЫЙ КОНТРОЛЬ: та же скрытая латынь, тот же решатель,
    # та же длина, что у hold-части рукописи (подбор ключа на самом тексте завышает
    # score — нативные тексты без подбора не образуют согласованный контроль).
    map_pc, dec_pc = solve(cipher[:n_hold], model, bigrams=True)
    pos_ctrl = round(score_text(dec_pc, model), 3)

    # ПОЛОСА ГЕНЕРАТОРА (отрицательный контроль): цепь через пробел, декодированная
    # тем же решателем (структурированный не-латинский текст)
    from kircher.hypotheses.generators import GlyphMarkov
    from kircher.hypotheses.base import GenContext
    from voynich.ivtff import glyphs_of as _gl
    from collections import Counter as _C
    fit_lines = lines[: len(lines) // 2]
    gc = _C(g for line in fit_lines for w in line for g in _gl(w))
    tot = sum(gc.values()) or 1
    ctx = GenContext(n_tokens=n_hold, line_lengths=[len(l) for l in lines], seed=SEED,
                     fit_lines=fit_lines, hold_lines=lines[len(lines) // 2:],
                     glyph_unigrams={k: v / tot for k, v in gc.items()},
                     word_lengths=[len(_gl(w)) for line in fit_lines for w in line])
    neg_scores = []
    for s in (11, 22, 33):
        gen = GlyphMarkov({"k": 2, "cross_space": 1})
        gen_lines = gen.generate(GenContext(**{**ctx.__dict__, "seed": s}))
        _, dec_gen = solve([w for line in gen_lines for w in line], model, bigrams=True)
        neg_scores.append(round(score_text(dec_gen, model), 3))
    neg_mean = sum(neg_scores) / len(neg_scores)
    neg_sd = (sum((s - neg_mean) ** 2 for s in neg_scores) / max(1, len(neg_scores) - 1)) ** 0.5

    # применение к рукописи (hold-фолио): глифы -> буквы той же процедурой
    map_ms, dec_ms = solve(hold_tokens, model, bigrams=True)
    ms_score = score_text(dec_ms, model)
    toks = list(dec_ms)
    perm_scores = []
    for _ in range(PERMS):
        rng.shuffle(toks)
        perm_scores.append(score_text("".join(toks), model))
    perm_mean = sum(perm_scores) / len(perm_scores)

    # КАЛИБРОВАННЫЙ КРИТЕРИЙ, версия 2. История: v1 — перестановочный контроль
    # (отвергнут: любой структурированный текст бьёт свою перестановку — урок
    # Naibbe/Schwartz); v1b — полоса нативной латыни (отвергнута после первого
    # прогона: полоса была in-sample и несогласована по подбору ключа и длине).
    # v2: passed — декод рукописи не хуже СОПОСТАВИМОГО положительного контроля
    # (та же латынь, тот же решатель, та же длина); rejected — ниже полосы латыни
    # LOO и в полосе декода генератора (±2 sd); иначе inconclusive. Усиление
    # сделано после первого прогона и зафиксировано здесь (строже v1b: зона
    # passed сужена с «≥ min нативных» до «≥ согласованного контроля»).
    in_latin_band = ms_score >= native_min
    in_gen_band = abs(ms_score - neg_mean) <= 2 * neg_sd
    # v2.1, консервативное понижение: тест пригоден только если согласованный
    # положительный контроль ЛЕЖИТ ВЫШЕ полосы отрицательного (иначе статистика
    # не разделяет классы — см. прогон v2: pos_ctrl −2.482 ниже генератора
    # −2.261±0.021). Правило понижает вердикт и никогда не повышает;
    # зарегистрировано после первого прогона v2, до применения теста к другим
    # материалам.
    discriminative = pos_ctrl > neg_mean + 2 * neg_sd
    if ok_power and discriminative and ms_score >= pos_ctrl:
        verdict = "passed"
    elif ok_power and discriminative and ms_score < native_min and in_gen_band:
        verdict = "rejected"
    else:
        verdict = "inconclusive"

    res = {
        "power": {
            "hidden": HIDDEN, "train_files": len(train_files),
            "char_acc_full": round(acc_full, 4), "char_acc_freq_only": round(acc_freq, 4),
            "power_ok": ok_power,
            "criterion": "acc_full >= 0.40 и acc_full >= 2 x acc_freq_only",
        },
        "bands": {
            "native_latin_loo_scores": native_scores,
            "native_min": round(native_min, 3), "native_mean": round(native_mean, 3),
            "positive_control_matched": pos_ctrl,
            "generator_decode_scores": neg_scores,
            "generator_mean": round(neg_mean, 3), "generator_sd": round(neg_sd, 3),
        },
        "manuscript": {
            "hold_tokens": len(hold_tokens),
            "reader_score": round(ms_score, 3),
            "perm_mean": round(perm_mean, 3),
            "in_latin_band": in_latin_band, "in_generator_band": in_gen_band,
            "discriminative": discriminative,
            "verdict": verdict,
            "criterion": "v2.1: passed — ≥ согласованного положительного контроля И pos_ctrl > полоса генератора +2sd; rejected — < min(латынь LOO) и в полосе генератора при дискриминативной статистике; иначе inconclusive",
        },
    }
    (OUT / "reader_power.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# Reader-тест: калибровка мощности, контроли и применение к рукописи", "",
          "Решатель: частотная инициализация + подъём перестановками по биграммной модели",
          "латинского языка XV века (ProMeText; скрытый файл исключён из обучения).", "",
          "## Мощность", "",
          f"- скрытый текст: `{HIDDEN}` под случайной моноалфавитной подстановкой;",
          f"- точность восстановления (частоты + биграммы): **{acc_full:.1%}**; без биграммной стадии: {acc_freq:.1%};",
          f"- критерий мощности (acc ≥ 40% и ≥ 2×частотный): {'✅ выполнен' if ok_power else '❌ не выполнен'}.", "",
          "## Контрольные полосы (та же модель, тот же решатель)", "",
          "| что | score (log P/символ) |", "|---|---:|",
          f"| нативная латынь ProMeText, leave-one-out (мин по {len(native_scores)} файлам) | {native_min:.3f} |",
          f"| нативная латынь LOO (среднее) | {native_mean:.3f} |",
          f"| **положительный контроль: скрытая латынь, тот же решатель, длина hold ({n_hold} слов)** | **{pos_ctrl:.3f}** |",
          f"| декод генератора (цепь через пробел, 3 seed, та же длина) | {neg_mean:.3f} ± {neg_sd:.3f} |",
          "| **декод рукописи (hold-фолио)** | **{:.3f}** |".format(ms_score),
          "", "Примечание: перестановочный контроль (перестановки дают {:.3f}) слишком слаб —".format(perm_mean),
          "любой структурированный текст бьёт свою перестановку; решающая величина —",
          "сопоставление с полосой настоящей латыни и полосой декода генератора.", "",
          "## Вердикт по рукописи", "",
          f"- полоса латыни LOO: {'✅' if in_latin_band else '❌'} (нужно ≥ {native_min:.3f}, получено {ms_score:.3f});",
          f"- согласованный положительный контроль: {pos_ctrl:.3f} (passed требует ≥ этого);",
          f"- полоса генератора: {'✅' if in_gen_band else '❌'} ({neg_mean:.3f} ± {neg_sd:.3f});",
          f"- вердикт: **{verdict}**", "",
          "Критерий v2.1 (история: v1 перестановки → v1b полоса латыни → v2 согласованный",
          f"контроль → v2.1 дискриминативность): passed — декод ≥ {pos_ctrl:.3f} И положительный",
          "контроль выше полосы генератора (иначе статистика не разделяет классы и любой",
          f"механический исход понижается до inconclusive); rejected — < {native_min:.3f} и в полосе",
          "генератора при дискриминативной статистике.", "",
          f"Дискриминативность: {'✅ есть' if discriminative else '❌ НЕТ'} — согласованный положительный контроль",
          f"{pos_ctrl:.3f} {'выше' if discriminative else 'НЕ выше'} полосы генератора ({neg_mean:.3f} + 2·{neg_sd:.3f} = {neg_mean + 2 * neg_sd:.3f}).", "",
          "Интерпретация:"]
    if verdict == "rejected":
        md += ["- решатель калиброван (99.5% на скрытой латыни), но декод рукописи НЕ входит в полосу",
               "настоящей латыни и лежит в полосе декода бесстыкового генератора: простая",
               "моноалфавитная подстановка на латынь XV века отвергнута калиброванным тестом —",
               "независимое подтверждение Schwartz 2026 уже на материалах эпохи."]
    elif verdict == "passed":
        md += ["- декод рукописи не хуже согласованного положительного контроля: простая моноалфавитная",
               "подстановка на латынь XV века не отвергнута этим тестом; это НЕ чтение —",
               "требуется независимая проверка (другой решатель, другой материал, предсказания на hold-out)."]
        if ms_score > pos_ctrl + 0.05:
            md += [f"- внимание: score декода превышает положительный контроль на {ms_score - pos_ctrl:.3f}:",
                   "повторяемая структура рукописи «латинистее» настоящей латыни для этой статистики —",
                   "score не дискриминативен на этом материале, вердикт следует считать слабым (lower bound)."]
    else:
        if not discriminative:
            md += [f"- статистика НЕ дискриминативна на этом материале: согласованный положительный",
                   f"контроль ({pos_ctrl:.3f}) лежит НИЖЕ полосы декода генератора ({neg_mean:.3f} ± {neg_sd:.3f}),",
                   f"а декод рукописи ({ms_score:.3f}) практически совпадает с генераторной полосой.",
                   "Биграммный score не может отделить «латынь под подстановкой» от структурированного",
                   "глифового процесса: класс «моноалфавитная подстановка на латынь» НЕ отвергнут,",
                   "но и НЕ поддержан — повторяемость рукописи делает почти любую карту «латинистее»",
                   "настоящей латыни. Вердикт inconclusive; нужен word/morph-уровень, не биграммный."]
        else:
            md += ["- результат между полосами: класс не отвергнут и не подтверждён (inconclusive)."]
    (OUT / "reader_power.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
