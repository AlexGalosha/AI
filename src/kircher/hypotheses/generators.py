"""Генеративные семейства гипотез (kind=generator).

Каждое семейство — контролируемая реализация известного класса моделей.
Пометка «упрощённая» означает: воспроизводит класс, а не точную публикацию;
это ограничение попадает в область действия (scope) при исключении.

  word_shuffle        — контроль: перемешивание слов (порядок уничтожен)
  glyph_markov        — глифовая цепь k-го порядка; cross_space=1 переносит
                        контекст через пробел (класс, воспроизводящий стык)
  copy_modify         — копирование недавнего слова с мутацией (Timm–Schinner,
                        упрощённо; калибровка по умолчанию из FINDINGS §6)
  rugg_grille         — слова из независимых фрагментов «начало/середина/конец»
                        (решётка Кардано, упрощённо)
  keyless_reuse       — генератор без ключа: повтор словаря + локальные копии +
                        неологизмы по привычкам письма (в духе Schwartz 2026)
  verbose_homophonic  — гомофонный многоалфавитный шифр в духе Naibbe (Greshko
                        2025) с опциональным правилом стыка (coupling) — развитие H1b
  anagram_cipher      — анаграммирование букв источника (класс Kondrak 2018;
                        по Schwartz 2026 тест неинформативен — контроль)
"""
from __future__ import annotations

import math
import random
import re
import unicodedata
from collections import Counter, defaultdict

from voynich.ivtff import glyphs_of
from voynich.metrics import Lines, rechunk

from .base import DataUnavailable, GenContext, Hypothesis
from ..registry import register_family

# маркер пробела в глифовом потоке
SPACE = "|"
PAD = "^"


def _rechunk_like(tokens: list[str], ctx: GenContext) -> Lines:
    return rechunk(tokens, ctx.line_lengths)


@register_family
class WordShuffle(Hypothesis):
    """Слова рукописи перемешаны (та же лексика, порядок уничтожен)."""

    family_id = "word_shuffle"
    summary = "контроль: перемешивание слов, связи между словами уничтожены"

    @classmethod
    def default_params(cls) -> dict:
        return {}

    @classmethod
    def param_space(cls) -> dict:
        return {}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        tokens = [w for line in ctx.fit_lines for w in line]
        rng.shuffle(tokens)
        return _rechunk_like(tokens[: ctx.n_tokens], ctx)


@register_family
class GlyphMarkov(Hypothesis):
    """Глифовая цепь k-го порядка по потоку глифов, где пробел — глиф «|».

    cross_space=0: после пробела контекст сбрасывается (слово независимо) —
    класс, который НЕ воспроизводит стык y|q (FINDINGS §2).
    cross_space=1: контекст проходит через пробел — класс, который
    воспроизводит стык (FINDINGS §9: 1.78–1.80).
    """

    family_id = "glyph_markov"
    summary = "глифовая цепь k-го порядка; cross_space — перенос контекста через пробел"

    @classmethod
    def default_params(cls) -> dict:
        return {"k": 2, "cross_space": 1}

    @classmethod
    def param_space(cls) -> dict:
        return {"k": [1, 2, 3], "cross_space": [0, 1]}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        k = int(self.params.get("k", 2))
        cross = int(self.params.get("cross_space", 1))
        fn = self.glyph_fn()

        trans: dict[tuple, Counter] = defaultdict(Counter)
        start_ctx = (PAD,) * k
        for line in ctx.fit_lines:
            stream: list[str] = [PAD] * k
            for w in line:
                gs = fn(w)
                if not gs:
                    continue
                for g in gs:
                    trans[tuple(stream[-k:])][g] += 1
                    stream.append(g)
                trans[tuple(stream[-k:])][SPACE] += 1
                stream.append(SPACE)
        if len(stream) > k:
            trans[tuple(stream[-k:])]["\n"] += 1

        unigrams = Counter(ctx.glyph_unigrams or {"d": 1})
        glyphs = list(unigrams.keys())

        out: Lines = []
        budget = ctx.n_tokens
        while budget > 0:
            ctx_state = list(start_ctx)
            words: list[str] = []
            cur: list[str] = []
            guard = 0
            while guard < 4000:
                guard += 1
                key = tuple(ctx_state[-k:])
                choices = trans.get(key)
                if not choices:
                    nxt = rng.choice(glyphs)
                else:
                    nxt = rng.choices(list(choices.keys()), weights=list(choices.values()))[0]
                if nxt == "\n":
                    break
                if nxt == SPACE:
                    if cur:
                        words.append("".join(cur))
                        cur = []
                        budget -= 1
                        if budget <= 0:
                            break
                    if not cross:
                        ctx_state = [PAD] * k
                    else:
                        ctx_state.append(SPACE)  # пробел — часть контекста (перенос через пробел)
                    continue
                cur.append(nxt)
                if len(cur) > 30:
                    words.append("".join(cur))
                    cur = []
                    budget -= 1
                    if budget <= 0:
                        break
                    if not cross:
                        ctx_state = [PAD] * k
                    else:
                        ctx_state.append(SPACE)
                    continue
                ctx_state.append(nxt)
            if cur:
                words.append("".join(cur))
                budget -= 1
            if not words:
                words = ["daiin"]
            out.append(words)
        return out


@register_family
class CopyModify(Hypothesis):
    """Копирование недавнего слова с заменой 1–2 глифов (упрощённый Timm–Schinner).

    Параметры по умолчанию — результат калибровки по лексике ZL3b
    (scripts/calibrate_copymod.py, FINDINGS §6).
    """

    family_id = "copy_modify"
    summary = "копия недавнего слова с мутацией глифов (Timm–Schinner, упрощённо)"

    @classmethod
    def default_params(cls) -> dict:
        return {"window": 1000, "p_new": 0.02, "p_exact": 0.7, "p_two": 0.95}

    @classmethod
    def param_space(cls) -> dict:
        return {"window": (50, 3000), "p_new": (0.005, 0.2), "p_exact": (0.0, 1.0), "p_two": (0.0, 1.0)}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        fn = self.glyph_fn()
        window = max(10, int(self.params["window"]))
        p_new = float(self.params["p_new"])
        p_exact = float(self.params["p_exact"])
        p_two = float(self.params["p_two"])

        vocab = Counter(w for line in ctx.fit_lines for w in line)
        vocab_words = list(vocab.keys())
        vocab_w = list(vocab.values())
        glyph_w = list(ctx.glyph_unigrams.values()) or [1.0]
        glyph_keys = list(ctx.glyph_unigrams.keys()) or ["d", "a", "i", "n"]

        recent: list[str] = []
        out: Lines = []
        budget = ctx.n_tokens
        while budget > 0:
            line_len = ctx.line_lengths[len(out) % len(ctx.line_lengths)]
            line: list[str] = []
            for _ in range(min(line_len, budget)):
                r = rng.random()
                if recent and r > p_new:
                    src = recent[-rng.randrange(1, min(window, len(recent)) + 1)]
                    if rng.random() < p_exact:
                        w = src
                    else:
                        gs = fn(src)
                        n_mut = 2 if rng.random() < p_two else 1
                        gs = list(gs)
                        for _ in range(n_mut):
                            i = rng.randrange(len(gs))
                            gs[i] = rng.choices(glyph_keys, weights=glyph_w)[0]
                        w = "".join(gs)
                else:
                    w = rng.choices(vocab_words, weights=vocab_w)[0]
                line.append(w)
                recent.append(w)
                if len(recent) > window:
                    recent.pop(0)
                budget -= 1
                if budget <= 0:
                    break
            out.append(line)
        return out


@register_family
class ChainHybrid(Hypothesis):
    """Развитие перспективного направления №2 (база знаний): цепь через пробел
    с лексическим контролем.

    База — глифовая цепь k-го порядка с переносом контекста через пробел
    (единственный класс, воспроизводящий стык y|q; FINDINGS §9). Добавлены
    параметры, управляющие тем, что у чистой цепи расходится (FINDINGS §13):
      - min_len     — минимальная длина слова в глифах (пробел запрещён, пока
                      слово короче; у чистой цепи средняя длина 2.9 против 4.5);
      - space_temp  — «температура» пробела: множитель веса P(SPACE|контекст);
      - p_vocab     — доля слов, взятых частотно-взвешенно из словаря рукописи
                      (влияает на TTR/hapax);
      - p_repeat    — вероятность немедленного повтора предыдущего слова.
    """

    family_id = "chain_hybrid"
    summary = "цепь через пробел + минимальная длина слова, температура пробела, словарные вставки"

    @classmethod
    def default_params(cls) -> dict:
        return {"k": 2, "min_len": 4.0, "space_temp": 1.0, "p_vocab": 0.15, "p_repeat": 0.01}

    @classmethod
    def param_space(cls) -> dict:
        return {"k": [2, 3], "min_len": (2.0, 6.0), "space_temp": (0.4, 2.5),
                "p_vocab": (0.0, 0.6), "p_repeat": (0.0, 0.06)}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        k = int(self.params.get("k", 2))
        min_len = max(1, int(round(float(self.params.get("min_len", 4)))))
        space_temp = float(self.params.get("space_temp", 1.0))
        p_vocab = float(self.params.get("p_vocab", 0.0))
        p_repeat = float(self.params.get("p_repeat", 0.0))
        fn = self.glyph_fn()

        trans: dict[tuple, Counter] = defaultdict(Counter)
        for line in ctx.fit_lines:
            stream: list[str] = [PAD] * k
            for w in line:
                gs = fn(w)
                if not gs:
                    continue
                for g in gs:
                    trans[tuple(stream[-k:])][g] += 1
                    stream.append(g)
                trans[tuple(stream[-k:])][SPACE] += 1
                stream.append(SPACE)

        vocab = Counter(w for line in ctx.fit_lines for w in line)
        vocab_words, vocab_w = list(vocab.keys()), list(vocab.values())

        out: Lines = []
        budget = ctx.n_tokens
        prev_word = ""
        while budget > 0:
            line: list[str] = []
            line_len = ctx.line_lengths[len(out) % len(ctx.line_lengths)]
            for _ in range(min(line_len, budget)):
                if vocab_words and rng.random() < p_vocab:
                    word = rng.choices(vocab_words, weights=vocab_w)[0]
                elif prev_word and rng.random() < p_repeat:
                    word = prev_word
                else:
                    ctx_state: list[str] = [PAD] * k
                    cur: list[str] = []
                    guard = 0
                    while guard < 200:
                        guard += 1
                        choices = trans.get(tuple(ctx_state[-k:]))
                        if not choices:
                            break
                        items = list(choices.items())
                        if len(cur) < min_len:
                            items = [(g, w) for g, w in items if g != SPACE] or items
                        elif len(cur) >= min_len + 8:
                            items = [(g, w) for g, w in items if g == SPACE] or items
                        else:
                            items = [(g, w * (space_temp if g == SPACE else 1.0)) for g, w in items]
                        total = sum(w for _, w in items)
                        if not total:
                            break
                        r = rng.random() * total
                        acc = 0.0
                        nxt = items[-1][0]
                        for g, w in items:
                            acc += w
                            if r <= acc:
                                nxt = g
                                break
                        if nxt == SPACE:
                            break
                        cur.append(nxt)
                        ctx_state.append(nxt)
                    word = "".join(cur) if cur else "daiin"
                line.append(word)
                prev_word = word
                budget -= 1
                if budget <= 0:
                    break
            out.append(line)
        return out


@register_family
class ChainPositional(Hypothesis):
    """Пункт 1 из итогов прогона: цепь через пробел + ПОЗИЦИОННАЯ длина слова.

    У лучшей модели прогона (glyph_markov, cross_space=1) одна главная дыра —
    длина слова 4.00 против 4.48 и её перенос fit→hold. Механизм: температура
    пробела (множитель веса P(SPACE|контекст)) подбирается ОТДЕЛЬНО для третей
    строки методом моментного согласования — симулируем слова с множителем,
    сравниваем среднюю длину с эмпирической по этой трети, корректируем.
    Естественные окончания цепи (в т.ч. на «y») сохраняются — в отличие от
    принудительного задания длины, которое ломает стык y|q (проверено:
    даёт obe 1.08 против 1.6 у чистой цепи).

    gain — сила коррекции: 0 = чистая цепь (как glyph_markov), 1 = полное
    согласование средней длины по третям строки.
    """

    family_id = "chain_positional"
    summary = "цепь через пробел; температура пробела по третям строки, моментное согласование длины"

    @classmethod
    def default_params(cls) -> dict:
        return {"k": 2, "gain": 1.0, "n_sim": 300}

    @classmethod
    def param_space(cls) -> dict:
        return {"k": [2, 3], "gain": (0.0, 1.0), "n_sim": (100, 800)}

    def _train(self, ctx: GenContext, fn) -> dict:
        k = int(self.params.get("k", 2))
        trans: dict[tuple, Counter] = defaultdict(Counter)
        for line in ctx.fit_lines:
            stream: list[str] = [PAD] * k
            for w in line:
                gs = fn(w)
                if not gs:
                    continue
                for g in gs:
                    trans[tuple(stream[-k:])][g] += 1
                    stream.append(g)
                trans[tuple(stream[-k:])][SPACE] += 1
                stream.append(SPACE)
        return trans

    def _sim_mean_len(self, trans, k, mult, rng, n_sim) -> float:
        """Средняя длина слова при множителе mult на вес пробела."""
        rng_local = random.Random(rng.randrange(10**9))
        lens = []
        for _ in range(max(50, int(n_sim))):
            ctx_state: list[str] = [PAD] * k
            cur = 0
            guard = 0
            while guard < 30:
                guard += 1
                choices = trans.get(tuple(ctx_state[-k:]))
                if not choices:
                    break
                items = [(g, w * (mult if g == SPACE else 1.0)) for g, w in choices.items() if g != "\n"]
                total = sum(w for _, w in items)
                if not total:
                    break
                r = rng_local.random() * total
                acc = 0.0
                nxt = items[-1][0]
                for g, w in items:
                    acc += w
                    if r <= acc:
                        nxt = g
                        break
                if nxt == SPACE:
                    break
                cur += 1
                ctx_state.append(nxt)
            lens.append(max(cur, 1))
        return sum(lens) / len(lens)

    def _bucket_multipliers(self, ctx: GenContext, fn, trans, k, rng) -> list[float]:
        """Моментное согласование: множитель температуры пробела по третям строки."""
        n_sim = int(self.params.get("n_sim", 300))
        gain = float(self.params.get("gain", 1.0))
        buckets: list[Counter] = [Counter(), Counter(), Counter()]
        for line in ctx.fit_lines:
            n = max(1, len(line))
            for i, w in enumerate(line):
                b = min(2, int(3 * i / n))
                buckets[b][len(fn(w))] += 1
        mults = []
        for b in range(3):
            data = buckets[b]
            total = sum(data.values())
            if not total:
                mults.append(1.0)
                continue
            target = sum(L * c for L, c in data.items()) / total
            m = 1.0
            for _ in range(3):  # пропорциональный контроль
                obs = self._sim_mean_len(trans, k, m, rng, n_sim)
                if obs <= 0.3:
                    break
                m *= target / obs
                m = max(0.2, min(6.0, m))
            mults.append(1.0 + gain * (m - 1.0))
        return mults

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        k = int(self.params.get("k", 2))
        fn = self.glyph_fn()
        trans = self._train(ctx, fn)
        mults = self._bucket_multipliers(ctx, fn, trans, k, random.Random(ctx.seed ^ 0xBEEF))

        out: Lines = []
        budget = ctx.n_tokens
        vocab = Counter(w for line in ctx.fit_lines for w in line)
        vocab_words, vocab_w = list(vocab.keys()), list(vocab.values())
        glyph_keys = list(ctx.glyph_unigrams.keys()) or ["d", "a", "i", "n"]
        glyph_w = list(ctx.glyph_unigrams.values()) or [1.0]

        def fallback_word() -> str:
            return rng.choices(vocab_words, weights=vocab_w)[0] if vocab_words else "daiin"

        while budget > 0:
            line_len = ctx.line_lengths[len(out) % len(ctx.line_lengths)]
            line: list[str] = []
            ctx_state: list[str] = [PAD] * k  # сброс на границе строки (стык через строку не работает)
            for i in range(min(line_len, budget)):
                b = min(2, int(3 * i / max(1, line_len - 1)))
                mult = mults[b]
                cur: list[str] = []
                guard = 0
                ended = False
                while guard < 30:
                    guard += 1
                    choices = trans.get(tuple(ctx_state[-k:]))
                    if not choices:
                        # невиданный контекст: добираем глиф из униграмм (прогресс состояния)
                        nxt = rng.choices(glyph_keys, weights=glyph_w)[0]
                        cur.append(nxt)
                        ctx_state.append(nxt)
                        continue
                    items = [(g, w * (mult if g == SPACE else 1.0)) for g, w in choices.items() if g != "\n"]
                    total = sum(w for _, w in items)
                    if not total:
                        break
                    r = rng.random() * total
                    acc = 0.0
                    nxt = items[-1][0]
                    for g, w in items:
                        acc += w
                        if r <= acc:
                            nxt = g
                            break
                    if nxt == SPACE:
                        ctx_state.append(SPACE)  # перенос контекста через пробел — ядро класса
                        ended = True
                        break
                    cur.append(nxt)
                    ctx_state.append(nxt)
                if not cur or not ended:
                    # слово не сложилось или оборвалось по guard — берём слово из словаря fit-половины
                    line.append(fallback_word())
                    ctx_state = [PAD, *ctx_state[-(k - 1):]] if k > 1 else [PAD]
                    ctx_state.append(SPACE)
                else:
                    line.append("".join(cur))
                budget -= 1
                if budget <= 0:
                    break
            out.append(line)
        return out


@register_family
class VerboseGrown(Hypothesis):
    """Пункт 2 из итогов прогона: гомофонный шифр с инвентарём, РАСТУЩИМ из источника.

    Дыра официального Naibbe-класса (лучшие verbose-конфигурации): hapax 0.03
    против 0.756 у рукописи — фиксированный инвентарь форм слишком беден.
    Здесь инвентарь начинается маленьким и ПОПОЛНЯЕТСЯ по ходу шифрования
    (с вероятностью p_new_form изобретается новая форма и привязывается к
    текущему куску источника), вес формы падает с числом повторов
    (reuse_exp). Ожидание: доля гапаксов растёт к рукописной, стык —
    через coupling как в verbose_homophonic.
    """

    family_id = "verbose_grown"
    summary = "гомофонный шифр с растущим из источника инвентарём форм (hapax как у рукописи)"

    @classmethod
    def default_params(cls) -> dict:
        return {"source": "it", "p2": 0.55, "coupling": 0.0, "p_new_form": 0.25,
                "reuse_exp": 0.5, "n_initial": 40}

    @classmethod
    def param_space(cls) -> dict:
        return {"source": ["la", "it"], "p2": (0.2, 0.9), "coupling": (0.0, 1.0),
                "p_new_form": (0.02, 0.7), "reuse_exp": (0.0, 3.0), "n_initial": (10, 120)}

    def _coin_form(self, rng: random.Random, ctx: GenContext) -> str:
        gw = ctx.glyph_unigrams or {"d": 1.0, "a": 1.0, "i": 1.0, "o": 1.0, "n": 1.0, "y": 1.0}
        keys = list(gw.keys())
        weights = list(gw.values())
        lengths = ctx.word_lengths or [4] * 10
        target = max(2, min(10, rng.choice(lengths[:4000]) + rng.choice([-1, 0, 0, 1])))
        gs: list[str] = []
        for j in range(target):
            if j == 0:
                # q допустим в начале (рукопись: ~14% слов начинаются с q); y в начале не бывает
                pool = [(g, w) for g, w in zip(keys, weights) if g != "y"]
            elif j == target - 1:
                pool = [(g, w) for g, w in zip(keys, weights) if g in ("y", "n", "d", "s", "m", "r", "in", "aiin", "o", "a")] or list(zip(keys, weights))
            else:
                pool = list(zip(keys, weights))
            gs.append(rng.choices([g for g, _ in pool], weights=[w for _, w in pool])[0])
        return "".join(gs)

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        source_words = _source_words(ctx.external_dir, str(self.params["source"]))
        p2 = float(self.params["p2"])
        coupling = float(self.params["coupling"])
        p_new = float(self.params["p_new_form"])
        reuse_exp = float(self.params["reuse_exp"])

        # инвентарь: form -> [базовый вес, число использований]
        inventory: dict[str, list[float]] = {}
        for _ in range(int(self.params["n_initial"])):
            f = self._coin_form(rng, ctx)
            inventory.setdefault(f, [1.0, 0.0])
        # стартовые q-формы для coupling
        q_pool = [f for f in inventory if f.startswith("q")]

        chunk_alphabet = sorted({c for w in source_words[:20000] for c in w})
        chunk_tables: dict[str, list[str]] = defaultdict(list)  # кусок -> формы, привязанные к нему

        stream = "".join(source_words)
        pos = 0
        words: list[str] = []
        prev_ends_y = False
        while pos < len(stream):
            size = 2 if rng.random() < p2 else 1
            chunk = stream[pos : pos + size]
            pos += size
            if len(chunk) < size or not all(c.isalpha() for c in chunk):
                prev_ends_y = False
                continue
            if prev_ends_y and coupling > 0 and q_pool and rng.random() < coupling:
                word = rng.choice(q_pool)
            else:
                if rng.random() < p_new or chunk not in chunk_tables:
                    word = self._coin_form(rng, ctx)
                    inventory.setdefault(word, [1.0, 0.0])
                    chunk_tables[chunk].append(word)
                    if word.startswith("q") and word not in q_pool:
                        q_pool.append(word)
                else:
                    bound = chunk_tables[chunk][-20:] or list(inventory.keys())
                    w_list = []
                    for f in bound:
                        base, uses = inventory[f]
                        w_list.append(max(base / (1.0 + uses * reuse_exp), 1e-4))
                    word = rng.choices(bound, weights=w_list)[0]
            inventory[word][1] += 1
            words.append(word)
            prev_ends_y = word.endswith("y")
            if len(words) >= ctx.n_tokens + ctx.n_tokens // 10:
                break
        if len(words) < ctx.n_tokens:
            raise DataUnavailable("verbose_grown: источник короче объёма пробы")
        return _rechunk_like(words[: ctx.n_tokens], ctx)


@register_family
class RuggGrille(Hypothesis):
    """Слово = независимые фрагменты «начало + середина + конец» из рукописи.

    Упрощённая решётка Кардано (Rugg 2004): никакой зависимости между словами.
    """

    family_id = "rugg_grille"
    summary = "фрагменты начало/середина/конец, слова независимы (решётка Кардано, упрощённо)"

    @classmethod
    def default_params(cls) -> dict:
        return {"n_start": 40, "n_mid": 40, "n_end": 40}

    @classmethod
    def param_space(cls) -> dict:
        return {"n_start": (5, 100), "n_mid": (5, 100), "n_end": (5, 100)}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        fn = self.glyph_fn()
        starts, mids, ends = Counter(), Counter(), Counter()
        for line in ctx.fit_lines:
            for w in line:
                gs = fn(w)
                if len(gs) >= 3:
                    starts["".join(gs[:1])] += 1
                    mids["".join(gs[1:-1])] += 1
                    ends["".join(gs[-1:])] += 1
        if not (starts and mids and ends):
            raise DataUnavailable("rugg_grille: пустые пулы фрагментов")
        pools = []
        for pool, n in ((starts, self.params["n_start"]), (mids, self.params["n_mid"]), (ends, self.params["n_end"])):
            common = pool.most_common(max(1, int(n)))
            pools.append([w for w, _ in common])

        out: Lines = []
        budget = ctx.n_tokens
        while budget > 0:
            line_len = ctx.line_lengths[len(out) % len(ctx.line_lengths)]
            line = ["".join((rng.choice(pools[0]), rng.choice(pools[1]), rng.choice(pools[2]))) for _ in range(min(line_len, budget))]
            budget -= len(line)
            out.append(line)
        return out


@register_family
class KeylessReuse(Hypothesis):
    """Генератор без ключа (в духе Schwartz 2026, «How the VMS was written»):

    каждое слово — выбор одной из трёх ветвей: повтор из собственного словаря
    (частотно-взвешенный), копия недавнего слова, неологизм по позиционным
    привычкам глифов; привычка длины слова подтягивает длину к предыдущей.
    """

    family_id = "keyless_reuse"
    summary = "повтор словаря + локальные копии + неологизмы (генератор без ключа, Schwartz-стиль)"

    @classmethod
    def default_params(cls) -> dict:
        return {"p_reuse": 0.75, "p_copy": 0.03, "length_adjust": 0.3}

    @classmethod
    def param_space(cls) -> dict:
        return {"p_reuse": (0.3, 0.95), "p_copy": (0.0, 0.3), "length_adjust": (0.0, 0.9)}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        fn = self.glyph_fn()
        p_reuse = float(self.params["p_reuse"])
        p_copy = float(self.params["p_copy"])

        vocab = Counter(w for line in ctx.fit_lines for w in line)
        vocab_words, vocab_w = list(vocab.keys()), list(vocab.values())
        if not vocab_words:
            raise DataUnavailable("keyless_reuse: пустая fit-половина")

        initial, medial, final = Counter(), Counter(), Counter()
        for line in ctx.fit_lines:
            for w in line:
                gs = fn(w)
                if not gs:
                    continue
                initial[gs[0]] += 1
                final[gs[-1]] += 1
                for g in gs[1:-1]:
                    medial[g] += 1
        if not initial:
            initial, medial, final = Counter({"d": 1}), Counter({"a": 1}), Counter({"y": 1})

        def coin(length: int) -> str:
            length = max(2, min(12, length))
            gs = [rng.choices(list(initial.keys()), weights=list(initial.values()))[0]]
            gs += [rng.choices(list(medial.keys()), weights=list(medial.values()) or [1])[0] for _ in range(max(0, length - 2))]
            gs.append(rng.choices(list(final.keys()), weights=list(final.values()))[0])
            return "".join(gs)

        out: Lines = []
        budget = ctx.n_tokens
        prev_len = 4
        while budget > 0:
            line_len = ctx.line_lengths[len(out) % len(ctx.line_lengths)]
            line: list[str] = []
            for _ in range(min(line_len, budget)):
                r = rng.random()
                if r < p_copy and len(line) + len(out) > 0:
                    src = rng.choice((line + (out[-1] if out else []))[-20:] or vocab_words)
                    w = src
                elif r < p_copy + p_reuse:
                    w = rng.choices(vocab_words, weights=vocab_w)[0]
                else:
                    target_len = prev_len if rng.random() < float(self.params["length_adjust"]) else rng.choice(ctx.word_lengths or [4])
                    w = coin(int(target_len) + rng.choice([-1, 0, 0, 1]))
                line.append(w)
                prev_len = len(fn(w))
                budget -= 1
                if budget <= 0:
                    break
            out.append(line)
        return out


# ---- гомофонный шифр в духе Naibbe ----

_INITIAL = ["q", "o", "c", "d", "s", "p", "t", "k", "f", "r", "ch", "sh"]
_MEDIAL = ["a", "i", "e", "o", "d", "ch", "sh", "c", "t", "k", "s", "l", "r"]
_FINAL = ["y", "n", "in", "aiin", "d", "s", "o", "a", "r", "l", "m", "g"]


_SOURCE_CACHE: dict[tuple, list[str]] = {}


def _source_words(external_dir, lang: str, min_words: int = 40000) -> list[str]:
    """Естественный текст источника (UD CoNLL-U, # text = ...) — как в make_controls."""
    import glob

    key = (str(external_dir), lang, min_words)
    if key in _SOURCE_CACHE:
        return _SOURCE_CACHE[key]
    sub = {"la": "UD_Latin-PROIEL", "it": "UD_Italian-ISDT"}.get(lang)
    if sub is None:
        raise DataUnavailable(f"verbose_homophonic: неизвестный язык источника {lang!r}")
    paths = sorted(glob.glob(str(external_dir / sub / "*.conllu")))
    if not paths:
        raise DataUnavailable(f"verbose/anagram: корпус {sub} не найден в {external_dir}; запустите клонирование из docs/DATA.md")
    words: list[str] = []
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if line.startswith("# text ="):
                sent = line.split("=", 1)[1].strip()
                for w in re.findall(r"\w+", sent):
                    w2 = unicodedata.normalize("NFD", w.lower())
                    w2 = "".join(c for c in w2 if unicodedata.category(c) != "Mn" and c.isalpha())
                    if w2:
                        words.append(w2)
        if len(words) >= min_words:
            break
    if not words:
        raise DataUnavailable(f"verbose_homophonic: в {sub} не найдено предложений")
    _SOURCE_CACHE[key] = words
    return words


@register_family
class VerboseHomophonic(Hypothesis):
    """Гомофонный шифр в духе Naibbe: пробелы источника уничтожаются, поток букв
    режется на куски 1–2 букв (кубик), каждый кусок — гомофонная таблица
    (карты задают веса), кусок → «слово» из глифов EVA-подобного инвентаря.

    coupling — опциональное правило стыка (развитие H1b из docs/HYPOTHESES.md):
    после слова, кончающегося на «y», с вероятностью coupling следующее слово
    начинается на «q». Это единственный в семействе механизм, который переносит
    контекст через пробел; coupling=0 — базовый класс, не воспроизводящий стык.
    """

    family_id = "verbose_homophonic"
    summary = "гомофонный шифр (Naibbe-стиль) с опциональным правилом стыка y→q"

    @classmethod
    def default_params(cls) -> dict:
        return {"source": "it", "p2": 0.55, "coupling": 0.0, "n_homophones": 90}

    @classmethod
    def param_space(cls) -> dict:
        return {"source": ["la", "it"], "p2": (0.2, 0.9), "coupling": (0.0, 1.0), "n_homophones": (30, 160)}

    def _inventory(self, rng: random.Random, ctx: GenContext, n: int) -> list[tuple[str, float]]:
        gw = ctx.glyph_unigrams or {"d": 1.0, "a": 1.0, "i": 1.0, "o": 1.0, "n": 1.0, "y": 1.0}
        uni_w = [gw.get(g, 0.05) for g in _MEDIAL]
        uni_keys = _MEDIAL
        forms: Counter = Counter()
        attempts = 0
        while len(forms) < n and attempts < n * 30:
            attempts += 1
            length = rng.choices([2, 3, 4, 5, 6, 7, 8], weights=[2, 4, 6, 5, 3, 2, 1])[0]
            gs = [rng.choice(_INITIAL)]
            gs += rng.choices(uni_keys, weights=uni_w, k=max(0, length - 2))
            gs.append(rng.choice(_FINAL))
            forms["".join(gs)] += 1
        out = list(forms.keys())
        # веса форм: среднее геометрическое частот глифов (частые глифы → частые формы),
        # с полом 0.15 — иначе распределение схлопывается на несколько форм
        raw = []
        for f in out:
            glyphs_f = list(fn_iter(f))
            w = 1.0
            for g in glyphs_f:
                w *= max(gw.get(g, 0.05), 0.01)
            raw.append(max(w, 1e-6) ** (1.0 / max(1, len(glyphs_f))))
        top = max(raw) or 1.0
        weights = [0.15 + 0.85 * (w / top) for w in raw]
        return list(zip(out, weights))

    def _tables(self, rng: random.Random, ctx: GenContext):
        source_words = _source_words(ctx.external_dir, str(self.params["source"]))
        inventory = self._inventory(rng, ctx, int(self.params["n_homophones"]))
        chunk_alphabet = sorted({c for w in source_words[:20000] for c in w})
        chunks: list[str] = list(chunk_alphabet) + [
            a + b for a in chunk_alphabet for b in chunk_alphabet
        ]
        rng.shuffle(chunks)
        card_weights = [1, 1, 1, 2, 2, 3]
        tables: dict[str, list[tuple[str, float]]] = {}
        for ch in chunks:
            entries: list[tuple[str, float]] = []
            for card_w in card_weights:
                f, w = rng.choices(inventory, weights=[w for _, w in inventory])[0]
                entries.append((f, w * card_w))
            tables[ch] = entries
        return source_words, tables, inventory

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        source_words, tables, inventory = self._tables(rng, ctx)
        p2 = float(self.params["p2"])
        coupling = float(self.params["coupling"])

        stream = "".join(source_words)
        pos = 0
        words: list[str] = []
        prev_ends_y = False
        q_initials = [f for f, _ in inventory if f.startswith("q")]
        while pos < len(stream):
            size = 2 if rng.random() < p2 else 1
            chunk = stream[pos : pos + size]
            pos += size
            if chunk not in tables:
                continue
            if prev_ends_y and coupling > 0 and q_initials and rng.random() < coupling:
                word = rng.choice(q_initials)
            else:
                forms, weights = zip(*tables[chunk])
                word = rng.choices(forms, weights=weights)[0]
            words.append(word)
            prev_ends_y = word.endswith("y")
            if len(words) >= ctx.n_tokens + ctx.n_tokens // 10:
                break
        if len(words) < ctx.n_tokens:
            raise DataUnavailable("verbose_homophonic: источник короче объёма пробы")
        return _rechunk_like(words[: ctx.n_tokens], ctx)


def fn_iter(form: str):
    """Разбиение формы на глифы EVA-подобного инвентаря (для веса формы)."""
    i = 0
    while i < len(form):
        for g in ("ch", "sh", "aiin", "in", "th"):
            if form.startswith(g, i):
                yield g
                i += len(g)
                break
        else:
            yield form[i]
            i += 1


@register_family
class AnagramCipher(Hypothesis):
    """Анаграммирование букв источника (класс Kondrak–Hauer 2018).

    Буквы текста перестаются в обратном порядке, поток перегруппировывается
    в «слова» длиной из распределения рукописи. Единица сравнения — буква,
    поэтому глифовые и стыковые метрики y|q не определены (честный исход —
    uninformative, как у Schwartz 2026 для иврита/арабского).
    """

    family_id = "anagram_cipher"
    alphabet = "letters"
    summary = "обратный порядок букв источника + перегруппировка в слова (анаграммы)"

    @classmethod
    def default_params(cls) -> dict:
        return {"source": "la", "reverse": 1}

    @classmethod
    def param_space(cls) -> dict:
        return {"source": ["la", "it"], "reverse": [0, 1]}

    def glyph_fn(self):
        return lambda w: list(w)

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        words = _source_words(ctx.external_dir, str(self.params["source"]))
        stream = "".join(words)
        if int(self.params.get("reverse", 1)):
            stream = stream[::-1]
        lengths = [max(1, L) for L in (ctx.word_lengths or [4])]
        out_words: list[str] = []
        pos = 0
        while len(out_words) < ctx.n_tokens and pos < len(stream):
            L = rng.choice(lengths[:2000]) if lengths else 4
            out_words.append(stream[pos : pos + L])
            pos += L
        return _rechunk_like(out_words[: ctx.n_tokens], ctx)


@register_family
class LexicalAdapter(Hypothesis):
    """H9 (01.01.2027): лексический переходник tail→head.

    Следствие H8 (results/kircher/edge_coupling.json): межсловное сцепление
    имеет «морфемный» профиль окончание→начало (o|r 2.13, o|l 1.86, s|a 1.73;
    хвост пар «запрещённых» глифовой цепи), и ни один из 9 классов его не
    воспроизводит. Минимальный механизм: слова берутся ИЗ СЛОВАРЯ fit-данных,
    следующее слово выбирается с весом, зависящим от КОНЦА предыдущего слова
    (tail_len глифов), с перемычкой p_new на глобальный частотный словарь,
    опциональным немедленным повтором p_repeat и сбросом контекста на
    границе строки (line_reset).
    """

    family_id = "lexical_adapter"
    summary = "словарь fit + выбор следующего слова по концу предыдущего (tail→head)"

    @classmethod
    def default_params(cls) -> dict:
        return {"tail_len": 2, "p_new": 0.15, "p_repeat": 0.05, "w_temp": 1.0,
                "p_rare": 0.1, "len_gain": 0.0,
                "p_topic": 0.0, "n_topics": 8, "p_phrase": 0.0,
                "bonus_k": 5.0, "drift_len": 0.0}

    @classmethod
    def param_space(cls) -> dict:
        # w_temp, p_rare добавлены 01.01.2027 ДО прогона 4 (см. H9-примечание):
        # частотно-пропорциональный сэмплинг систематически занижает hapax
        # (0.48 vs 0.70) и длину слова (4.01 vs 4.55), p_repeat ломает
        # immediate_repeat_share; w_temp выравнивает распределение частот,
        # p_rare вставляет однократные формы fit-данных (нонс-слова автора).
        # len_gain добавлен ДО прогона 5 (H9-расширение): моментное
        # согласование длины слова по третям строки (после прогона 4:
        # профиль решён - 0.406 < 0.463, осталась длина z -2.1).
        # p_topic, topic_k добавлены 01.01.2027 ДО прогона 7 (H10):
        # тематическая память употреблений (остаточный фронт v4:
        # zipf +7.8, mattr +4.5, H(w|prev) -4.2)
        return {"tail_len": [0, 1, 2, 3], "p_new": (0.0, 0.6),
                "p_repeat": (0.0, 0.3), "line_reset": [True, False],
                "w_temp": (0.5, 3.0), "p_rare": (0.0, 0.5),
                "len_gain": (0.0, 1.0),
                "p_topic": (0.0, 0.8), "n_topics": [4, 8, 16, 32], "p_phrase": (0.0, 0.5),
                "bonus_k": (0.0, 30.0), "drift_len": (0.0, 1.0)}

    def _train(self, ctx: GenContext) -> dict:
        tail_len = int(self.params.get("tail_len", 2))
        trans: dict[tuple, Counter] = defaultdict(Counter)
        vocab: Counter = Counter()
        for line in ctx.fit_lines:
            tail: tuple[str, ...] = ()
            for w in line:
                gs = glyphs_of(w)
                if not gs:
                    continue
                vocab[w] += 1
                trans[tail][w] += 1
                tail = tuple(gs[-tail_len:]) if tail_len > 0 else ()
        return {"trans": trans, "vocab": vocab}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        p_new = float(self.params.get("p_new", 0.15))
        p_repeat = float(self.params.get("p_repeat", 0.05))
        p_rare = float(self.params.get("p_rare", 0.1))
        w_temp = float(self.params.get("w_temp", 1.0))
        len_gain = float(self.params.get("len_gain", 0.0))
        p_topic = float(self.params.get("p_topic", 0.0))
        n_topics = int(self.params.get("n_topics", 8))
        line_reset = bool(self.params.get("line_reset", True))
        model = self._train(ctx)
        trans, vocab = model["trans"], model["vocab"]
        words = list(vocab)
        weights = [max(vocab[w], 0.02) ** w_temp for w in words]
        rare_words = [w for w in words if vocab[w] == 1]
        # nonce без возвращения (v3, H9): нонс-форма по определению
        # используется в тексте один раз. v4 (H9, до прогона 6): нонс
        # ГРАММАТИЧЕН — его начальный глиф подчиняется переходу tail→head
        # (иначе высокое p_rare разбавляет сильные пары профиля);
        # индекс по старт-глифу, потребление без возвращения.
        rng.shuffle(rare_words)
        rare_by_start: dict[str, list[str]] = defaultdict(list)
        for rw in rare_words:
            rgs = glyphs_of(rw)
            if rgs:
                rare_by_start[rgs[0]].append(rw)
        # H10 (до прогона 7): темы = последовательные сегменты fit-строк
        # (суррогат тематических блоков рукописи); word_topics[w] — сегменты,
        # где встречено; выбор слова темы = uniform по словам сегмента.
        seg = max(1, len(ctx.fit_lines) // max(1, n_topics))
        word_topics: dict[str, set[int]] = defaultdict(set)
        topic_words: dict[int, list[str]] = defaultdict(list)
        for si, line in enumerate(ctx.fit_lines):
            ti = min(n_topics - 1, si // seg)
            for w in line:
                if glyphs_of(w):
                    word_topics[w].add(ti)
                    topic_words[ti].append(w)
        topic_lists = {ti: sorted(set(ws), key=words.index) for ti, ws in topic_words.items()}
        # H10-v5 (до прогона 7): фразы = 2-4-граммы слов fit-строк с count>=2
        # (формульность рукописи: повторяющиеся последовательности рецептов);
        # вставка фразы с вероятностью p_phrase, вес по count.
        phrases: list[list[str]] = []
        ph_w: list[float] = []
        ph_seen: dict[tuple, int] = {}
        for line in ctx.fit_lines:
            for i in range(len(line) - 1):
                for L in (2, 3, 4):
                    if i + L > len(line):
                        continue
                    tpl = tuple(line[i:i + L])
                    ph_seen[tpl] = ph_seen.get(tpl, 0) + 1
        for tpl, c in ph_seen.items():
            if c >= 2 and all(glyphs_of(x) for x in tpl):
                phrases.append(list(tpl))
                ph_w.append(float(c))

        def start_probs(tail_: tuple) -> dict[str, float]:
            """P(первый глиф следующего слова | tail) из trans (или глоб.)."""
            bucket = trans.get(tail_) if tail_ else None
            if bucket:
                bsum = sum(bucket.values()) or 1
                agg: Counter = Counter()
                for wd, c in bucket.items():
                    rgs = glyphs_of(wd)
                    if rgs:
                        agg[rgs[0]] += c
                return {g: c / bsum for g, c in agg.items()}
            gs_all = Counter()
            for w2 in words:
                rgs = glyphs_of(w2)
                if rgs:
                    gs_all[rgs[0]] += vocab[w2]
            tsum = sum(gs_all.values()) or 1
            return {g: c / tsum for g, c in gs_all.items()}
        lens = [len(glyphs_of(w)) for w in words]
        # эмпирические длины слов по третям строки (fit-данные): для len_gain
        # длина сэмплируется из распределения трети (моментное согласование,
        # как в chain_positional), слово выбирается внутри бакета длины
        third_lens: list[list[int]] = [[], [], []]
        for line in ctx.fit_lines:
            n = len(line)
            for i, w in enumerate(line):
                t3 = min(2, int(3 * i / max(1, n)))
                third_lens[t3].append(len(glyphs_of(w)))
        len_by: dict[int, list[str]] = defaultdict(list)
        len_w: dict[int, list[float]] = defaultdict(list)
        for w, L in zip(words, lens):
            len_by[L].append(w)
            len_w[L].append(max(vocab[w], 0.02))

        # H11 (v6): дрейф длины слова — наклон регрессии бин-средних wlen
        # по 8 бинам fit (измерен ВНУТРИ fit), виртуальная позиция = gtok,
        # отображённая на полный объём рукописи (39000 токенов — внешний
        # размер артефакта, не содержимое hold).
        VIRTUAL_SPAN = 39000
        fit_tok_total = sum(len(l) for l in ctx.fit_lines) or 1
        fit_center_tok = fit_tok_total / 2
        nb = 8
        bin_wl: list[float] = []
        for b in range(nb):
            chunk = ctx.fit_lines[b * len(ctx.fit_lines) // nb:(b + 1) * len(ctx.fit_lines) // nb]
            tw = [len(glyphs_of(w)) for line in chunk for w in line]
            bin_wl.append(sum(tw) / max(1, len(tw)))
        bx = list(range(nb))
        bmean = sum(bin_wl) / nb
        slope_per_bin = (sum((x - (nb - 1) / 2) * (y - bmean) for x, y in zip(bx, bin_wl))
                         / max(1e-9, sum((x - (nb - 1) / 2) ** 2 for x in bx)))
        len_slope = slope_per_bin / max(1.0, fit_tok_total / nb)
        max_len_avail = max(len_by.keys()) if len_by else 12

        out: list[str] = []
        tail: tuple[str, ...] = ()
        prev: str | None = None
        gtok = 0
        line_pos = 0
        line_len = max(1, rng.choice(ctx.line_lengths) if ctx.line_lengths else 12)
        cur_topic = rng.randrange(max(1, n_topics))
        p_phrase = float(self.params.get("p_phrase", 0.0))
        bonus_k = float(self.params.get("bonus_k", 5.0))
        drift_len = float(self.params.get("drift_len", 0.0))
        budget = ctx.n_tokens
        guard = 0
        while len(out) < budget and guard < budget * 4:
            guard += 1
            if line_reset and prev is None:
                tail = ()
            w: str | None = None
            # эмпирической трети, СДВИГ дрейфом длины (виртуальная позиция
            # рукописи, наклон измерен внутри fit); внутри бакета вес =
            # freq^w_temp * (1 + bonus_k·P(w|tail)), P НОРМАЛИЗОВАНА
            # (до v6 было 5·raw-count — коллапс при len_gain=1).
            if len_gain > 0 and rng.random() < len_gain:
                t3 = min(2, int(3 * line_pos / max(1, line_len)))
                Ls = third_lens[t3]
                if Ls:
                    L = rng.choice(Ls)
                    shift = drift_len * len_slope * (gtok * VIRTUAL_SPAN / max(1, ctx.n_tokens) - fit_center_tok)
                    L2 = min(max(1, int(round(L + shift))), max_len_avail)
                    while L2 > 1 and not len_by.get(L2):
                        L2 -= 1
                    if len_by.get(L2):
                        bucket = trans.get(tail) if tail else None
                        bsum2 = (sum(bucket.values()) or 1) if bucket else 1
                        ws_ = len_by[L2]
                        ws_w_ = [len_w[L2][i] * (1 + bonus_k * ((bucket.get(w_, 0) / bsum2) if bucket else 0.0))
                                 for i, w_ in enumerate(ws_)]
                        w = rng.choices(ws_, weights=ws_w_)[0]
            if w is None:
                # H10-v5: фразовая вставка (формульность): с вероятностью
                # p_phrase вставить 2-4-грамму fit-данных; tail обновляется
                # по последнему слову фразы — грамматика сохраняется.
                if phrases and rng.random() < p_phrase:
                    ph = rng.choices(phrases, weights=ph_w)[0]
                    for pw in ph:
                        if len(out) >= budget:
                            break
                        out.append(pw)
                        prev = pw
                        gtok += 1
                        gs2 = glyphs_of(pw)
                        line_pos += 1
                        tl2 = int(self.params.get("tail_len", 2))
                        tail = tuple(gs2[-tl2:]) if tl2 > 0 else ()
                    continue
                # H10: тематический пучок — с вероятностью p_topic слово
                # ИЗ ТЕКУЩЕЙ ТЕМЫ (uniform); тема = сегмент fit-строк,
                # смена темы — на границе строки (случайный соседний сегмент);
                # грамматика перехода не нарушается (tail сохраняется).
                # ИСПРАВЛЕНИЕ v6 (01.01.2027): тема была МЕРТВА — отдельный if
                # не защищал выбранное слово от перезаписи цепочкой
                # if w is None.../elif rare/elif p_new/else (все «эффекты» pt
                # до этого фикса были артефактами сдвига rng-потока). Теперь
                # тема — голова elif-цепочки выбора источника.
                if p_topic > 0 and cur_topic is not None and topic_lists.get(cur_topic) \
                        and rng.random() < p_topic:
                    w = rng.choice(topic_lists[cur_topic])
                elif prev is not None and rng.random() < p_repeat:
                    w = prev
                elif rare_words and rng.random() < p_rare:
                    sp = start_probs(tail)
                    gs_list = list(sp)
                    w = None
                    for _ in range(6):
                        g = rng.choices(gs_list, weights=[sp[x] for x in gs_list])[0]
                        if rare_by_start.get(g):
                            w = rare_by_start[g].pop()
                            break
                    if w is None:
                        w = rare_words[0] if rare_words else None
                    # v3 (H9, до прогона 6): нонс-слово — лексическая вставка:
                    # его концовка не предсказывает начало следующего слова
                    # (в MS гапаксы ≈5% пар и не структурируют переходы),
                    # поэтому tail сбрасывается — глобальное распределение.
                    tail = ()
                elif rng.random() < p_new:
                    w = rng.choices(words, weights=weights)[0]
                else:
                    bucket = trans.get(tail)
                    if bucket:
                        ws = list(bucket)
                        # v6 (H11): концентрационный бонус переходов —
                        # weight = count · (1 + bonus_k·P(w|tail)), P
                        # нормализована по бакету; поднимает obe (стыковая
                        # дисциплина) без изменения других веток.
                        bsum3 = sum(bucket.values()) or 1
                        ws_w = [bucket[x] * (1 + bonus_k * bucket[x] / bsum3) for x in ws]
                        w = rng.choices(ws, weights=ws_w)[0]
                    else:
                        w = rng.choices(words, weights=weights)[0]
            out.append(w)
            prev = w
            gtok += 1
            gs = glyphs_of(w)
            line_pos += 1
            tl = int(self.params.get("tail_len", 2))
            tail = tuple(gs[-tl:]) if tl > 0 else ()
            if line_pos >= line_len:
                line_len = max(1, rng.choice(ctx.line_lengths) if ctx.line_lengths else 12)
                line_pos = 0
                # смена темы на границе строки: соседний сегмент (блуждание)
                if p_topic > 0 and n_topics > 1:
                    step = rng.choice((-1, 0, 0, 1))
                    cur_topic = max(0, min(n_topics - 1, cur_topic + step))
        return _rechunk_like(out[:budget], ctx)


@register_family
class SectionAdapter(LexicalAdapter):
    """H12 (v7): секционный генератор. Переходник tail→head, фразы, редкие
    и словарь — глобально, но переходы ПОСЕКЦИОННО: fit разбит на S
    последовательных сегментов (порядок фолио сохранён); секция строки
    выбирается по составу w_s(t), где t — виртуальная позиция документа
    (span 39000 токенов). Дрейф состава = линейный тренд долей секций
    внутри fit, экстраполированный с силой comp_drift. Объясняет
    obe-различие fit/hold и wlen-дрейф композицией разделов A→B
    (H11-П2) без отдельных механизмов дрейфа.
    """

    family_id = "section_adapter"
    summary = "секционный lexical_adapter: переходы по секциям, состав по позиции документа"

    @classmethod
    def default_params(cls) -> dict:
        return {"tail_len": 2, "p_new": 0.15, "p_repeat": 0.0, "w_temp": 1.0,
                "p_rare": 0.1, "len_gain": 0.0, "p_topic": 0.0, "n_topics": 8,
                "p_phrase": 0.1, "bonus_k": 5.0, "drift_len": 0.0,
                "n_sections": 6, "comp_drift": 1.0, "line_reset": False,
                "len_pull": 0.0, "rep_avoid": 0.0, "p_glob": 0.0, "q_boost": 1.0,
                "dialect_gain": 0.0}

    @classmethod
    def param_space(cls) -> dict:
        return {"tail_len": [1, 2, 3], "p_new": (0.0, 0.4), "p_repeat": (0.0, 0.1),
                "line_reset": [False], "w_temp": (0.5, 2.5), "p_rare": (0.0, 0.5),
                "p_phrase": (0.0, 0.4), "bonus_k": (0.0, 30.0),
                "len_gain": (0.0, 0.0), "p_topic": (0.0, 0.0),
                "n_sections": [4, 6, 8, 12], "comp_drift": (0.0, 2.0),
                "len_pull": (0.0, 1.5), "rep_avoid": (0.0, 1.0),
                "p_glob": (0.0, 0.6), "q_boost": (0.0, 4.0),
                "dialect_gain": (0.0, 1.0)}

    def _train(self, ctx: GenContext) -> dict:
        S = max(1, int(self.params.get("n_sections", 6)))
        tail_len = int(self.params.get("tail_len", 2))
        line_reset = bool(self.params.get("line_reset", False))
        lines = ctx.fit_lines
        seg = max(1, len(lines) // S)
        sec_trans: list[dict] = []
        sec_n: list[int] = []
        for si in range(S):
            chunk = lines[si * seg: (si + 1) * seg] if si < S - 1 else lines[si * seg:]
            trans: dict[tuple, Counter] = defaultdict(Counter)
            tail: tuple[str, ...] = ()
            for line in chunk:
                if line_reset:
                    tail = ()
                for w in line:
                    gs = glyphs_of(w)
                    if not gs:
                        continue
                    trans[tail][w] += 1
                    tail = tuple(gs[-tail_len:]) if tail_len > 0 else ()
            sec_trans.append(dict(trans))
            sec_n.append(max(1, len(chunk)))
        # тренд долей секций по позиции внутри fit (K бинов строк)
        K = 6
        bin_sec = [[0] * S for _ in range(K)]
        for si, line in enumerate(lines):
            k = min(K - 1, int(K * si / max(1, len(lines))))
            bin_sec[k][min(S - 1, si // seg)] += 1
        slopes = []
        for s in range(S):
            ys = [bin_sec[k][s] / max(1, sum(bin_sec[k])) for k in range(K)]
            xs = [(K - 1) / 2] * K
            xs = list(range(K))
            xm = (K - 1) / 2
            ym = sum(ys) / K
            denom = sum((x - xm) ** 2 for x in xs) or 1.0
            slopes.append(sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / denom)
        glob_trans: dict[tuple, Counter] = defaultdict(Counter)
        tail_g: tuple[str, ...] = ()
        for line in ctx.fit_lines:
            for w in line:
                gs = glyphs_of(w)
                if not gs:
                    continue
                glob_trans[tail_g][w] += 1
                tail_g = tuple(gs[-tail_len:]) if tail_len > 0 else ()
        # H19: авто-детект маркерных суффикс-классов (последние 2 глифа)
        # с экстремальным контрастом частоты по секциям; z = (rate_sec -
        # rate_glob)/sd_sec — подавление/усиление лексем по диалекту секции
        glob_suf = Counter()
        sec_suf = [Counter() for _ in range(S)]
        for si, line in enumerate(ctx.fit_lines):
            k = min(S - 1, si // seg)
            for w in line:
                gs = glyphs_of(w)
                if gs and len(gs) >= 2:
                    glob_suf["".join(gs[-2:])] += 1
                    sec_suf[k]["".join(gs[-2:])] += 1
        tot_glob_suf = sum(glob_suf.values()) or 1
        sec_tok = [sum(sec_suf[k].values()) or 1 for k in range(S)]
        rates = []
        for k in range(S):
            rates.append({s: c / sec_tok[k] for s, c in sec_suf[k].items()})
        all_suf = list(glob_suf)
        marker_z = {}
        for s in all_suf:
            if glob_suf[s] < 20:
                continue
            vals = [rates[k].get(s, 0.0) for k in range(S)]
            m = sum(vals) / S
            sd = (sum((v - m) ** 2 for v in vals) / S) ** 0.5 or 1e-9
            rg = glob_suf[s] / tot_glob_suf
            zs = [max(-3.0, min(3.0, (rates[k].get(s, 0.0) - rg) / sd)) for k in range(S)]
            if max(abs(z) for z in zs) >= 2.0:
                marker_z[s] = zs
        top_markers = sorted(marker_z.items(), key=lambda kv: -max(abs(z) for z in kv[1]))[:8]
        marker_z = dict(top_markers)
        # H20: диалектная таблица P(суффикс|диалект) из $L-лейблов строк fit;
        # тренд B-доли по секциям (виртуальная позиция продолжает его)
        dialect_rate: dict[str, tuple[float, float]] = {}
        b_shares: list[float] = [0.0] * S
        langs = list(getattr(ctx, "line_langs", None) or [])
        if langs and len(langs) >= len(ctx.fit_lines):
            fit_langs = langs[: len(ctx.fit_lines)]
            dia_tok = {"A": 0, "B": 0}
            dia_suf = {"A": Counter(), "B": Counter()}
            for line, lg in zip(ctx.fit_lines, fit_langs):
                if lg not in ("A", "B"):
                    continue
                for w in line:
                    gs = glyphs_of(w)
                    if gs and len(gs) >= 2:
                        dia_tok[lg] += 1
                        dia_suf[lg]["".join(gs[-2:])] += 1
            tot_mix = dia_tok["A"] + dia_tok["B"] or 1
            for s, cG in glob_suf.items():
                if cG < 20:
                    continue
                ra = dia_suf["A"].get(s, 0) / max(1, dia_tok["A"])
                rb = dia_suf["B"].get(s, 0) / max(1, dia_tok["B"])
                mix = (dia_tok["A"] * ra + dia_tok["B"] * rb) / tot_mix
                if max(ra, rb) / max(1e-6, min(ra, rb)) >= 2.0:
                    dialect_rate[s] = (ra, rb, mix)
            for k in range(S):
                chunk = ctx.fit_lines[k * seg:(k + 1) * seg if k < S - 1 else None]
                lg_k = fit_langs[k * seg:(k + 1) * seg if k < S - 1 else None]
                tk = sum(len(l) for l in chunk)
                b_shares[k] = (sum(len(l) for l, g in zip(chunk, lg_k) if g == "B") / tk) if tk else 0.0
        # H21: жанровые таблицы ($I) — списки слов по жанрам fit +
        # доли жанров по секциям (виртуальная позиция сэмплирует жанр)
        genre_layer: dict = {}
        genres_all = list(getattr(ctx, "line_genres", None) or [])
        if genres_all and len(genres_all) >= len(ctx.fit_lines):
            fit_genres = genres_all[: len(ctx.fit_lines)]
            g_cnt: dict[str, Counter] = {}
            g_tok: Counter = Counter()
            sec_g: list = [Counter() for _ in range(S)]
            sec_g_tok = [0] * S
            for si, (line, gg) in enumerate(zip(ctx.fit_lines, fit_genres)):
                k = min(S - 1, si // seg)
                if gg and gg != "?":
                    for w2 in line:
                        g_tok[gg] += 1
                        if gg not in g_cnt:
                            g_cnt[gg] = Counter()
                        g_cnt[gg][w2] += 1
                    sec_g[k][gg] += len(line)
                    sec_g_tok[k] += len(line)
            if len(g_tok) >= 2:
                g_lists = {g: [w2 for w2, c in cnt.most_common(150) for _ in range(min(4, c))]
                           for g, cnt in g_cnt.items()}
                sec_share = []
                for k in range(S):
                    tot_k = sec_g_tok[k] or 1
                    sec_share.append({g: c / tot_k for g, c in sec_g[k].items()})
                genre_layer = {"names": sorted(g_tok), "sec_share": sec_share, "lists": g_lists}
        # H24: совместные ячейки (жанр, диалект) по секциям fit —
        # сэмпл строки = (жанр, диалект) из состава секции
        joint_cells: list = []
        langs_h24 = list(getattr(ctx, "line_langs", None) or [])
        if (genre_layer and genres_all and langs_h24
                and len(langs_h24) >= len(ctx.fit_lines)
                and len(genres_all) >= len(ctx.fit_lines)):
            sec_jc = [Counter() for _ in range(S)]
            for si, (line, gg, lg) in enumerate(zip(
                    ctx.fit_lines, genres_all[: len(ctx.fit_lines)],
                    langs_h24[: len(ctx.fit_lines)])):
                if gg and gg != "?" and lg in ("A", "B"):
                    k = min(S - 1, si // seg)
                    sec_jc[k][(gg, lg)] += len(line)
            for k in range(S):
                tot_k = sum(sec_jc[k].values()) or 1
                joint_cells.append({cd: c / tot_k for cd, c in sec_jc[k].items()})
        return {"sec_trans": sec_trans, "sec_n": sec_n, "sec_slopes": slopes,
                "glob_trans": dict(glob_trans), "marker_z": marker_z,
                "dialect_rate": dialect_rate, "b_shares": b_shares,
                "genre_layer": genre_layer, "joint_cells": joint_cells}

    def generate(self, ctx: GenContext) -> Lines:
        rng = random.Random(ctx.seed)
        p_new = float(self.params.get("p_new", 0.15))
        p_rare = float(self.params.get("p_rare", 0.1))
        w_temp = float(self.params.get("w_temp", 1.0))
        p_phrase = float(self.params.get("p_phrase", 0.0))
        bonus_k = float(self.params.get("bonus_k", 5.0))
        comp_drift = float(self.params.get("comp_drift", 1.0))
        len_pull = float(self.params.get("len_pull", 0.0))
        rep_avoid = float(self.params.get("rep_avoid", 0.0))
        p_glob = float(self.params.get("p_glob", 0.0))
        q_boost = float(self.params.get("q_boost", 0.0))
        dialect_gain = float(self.params.get("dialect_gain", 0.0))

        def suf_z(w: str, sec: int) -> float:
            gs = glyphs_of(w)
            if not gs or len(gs) < 2:
                return 0.0
            zs = marker_z.get("".join(gs[-2:]))
            return zs[sec] if zs else 0.0
        line_reset = bool(self.params.get("line_reset", False))

        model = self._train(ctx)
        sec_trans = model["sec_trans"]
        glob_trans = model["glob_trans"]
        marker_z = model["marker_z"]
        dialect_rate = model.get("dialect_rate", {})
        b_shares = model.get("b_shares", [])
        genre_layer = model.get("genre_layer") or {}
        genre_names: list[str] = genre_layer.get("names", [])
        genre_lists: dict = genre_layer.get("lists", {})
        genre_sec: list = genre_layer.get("sec_share", [])
        joint_cells = model.get("joint_cells") or []
        cur_dia_line: str | None = None
        p_topic = float(self.params.get("p_topic", 0.0))
        track_genres = bool(genre_names) and p_topic > 0
        out_genres: list[str] = []

        def dialect_mult(w: str, dialect: str) -> float:
            """H20: множитель веса лексемы по согласию суффикса с диалектом."""
            if not dialect_rate:
                return 1.0
            gs = glyphs_of(w)
            if not gs or len(gs) < 2:
                return 1.0
            entry = dialect_rate.get("".join(gs[-2:]))
            if not entry:
                return 1.0
            ra, rb, mix = entry
            m = (rb if dialect == "B" else ra) / max(1e-9, mix)
            m = min(30.0, max(0.02, m)) ** min(1.5, max(0.0, dialect_gain))
            return min(30.0, max(0.02, m))

        def cur_dialect() -> str:
            if cur_dia_line is not None:
                return cur_dia_line
            if not b_shares:
                return "A"
            x = gtok * span_scale / fit_tok_total * S
            k0 = max(0, min(len(b_shares) - 1, int(x)))
            k1 = min(len(b_shares) - 1, k0 + 1)
            f = min(1.0, x - k0)
            b = b_shares[k0] + (b_shares[k1] - b_shares[k0]) * f
            return "B" if rng.random() < min(1.0, max(0.0, b)) else "A"
        sec_n = model["sec_n"]
        slopes = model["sec_slopes"]
        S = len(sec_trans)

        vocab = Counter(w for line in ctx.fit_lines for w in line)
        words = list(vocab.keys())
        weights = [max(vocab[w], 0.02) ** w_temp for w in words]
        rare_words = [w for w in words if vocab[w] == 1]
        rng.shuffle(rare_words)
        rare_by_start: dict[str, list[str]] = defaultdict(list)
        for rw in rare_words:
            rgs = glyphs_of(rw)
            if rgs:
                rare_by_start[rgs[0]].append(rw)
        phrases: list[list[str]] = []
        ph_w: list[float] = []
        ph_seen: dict[tuple, int] = {}
        for line in ctx.fit_lines:
            for i in range(len(line) - 1):
                for L in (2, 3, 4):
                    if i + L > len(line):
                        continue
                    tpl = tuple(line[i:i + L])
                    ph_seen[tpl] = ph_seen.get(tpl, 0) + 1
        for tpl, c in ph_seen.items():
            if c >= 2 and all(glyphs_of(x) for x in tpl):
                phrases.append(list(tpl))
                # len_pull на фразах: предпочтение более длинных фраз —
                # согласует wlen с zipf-требованиями при высоком pp
                ml = sum(len(glyphs_of(x)) for x in tpl) / len(tpl)
                ph_w.append(float(c) * max(0.05, 1.0 + len_pull * (ml - 4.0) / 4.0))

        # виртуальная позиция: кандидат покрывает span 39000 токенов
        VIRTUAL_SPAN = 39000
        fit_tok_total = sum(len(l) for l in ctx.fit_lines) or 1
        span_scale = VIRTUAL_SPAN / max(1, ctx.n_tokens)
        share_fit = [n / sum(sec_n) for n in sec_n]

        def sec_weights(t_virt: float) -> list[float]:
            # H12: композиция = (1−cd)·fit-состав + cd·позиционная
            # («документ продолжает состав в направлении тренда»: секция
            # x·S доминирует); cd=comp_drift, 0 — чистый fit-состав.
            x = t_virt / fit_tok_total
            pos = min(S - 1, int(x * S))
            ws = [(1.0 - comp_drift) * share_fit[s] + comp_drift * (1.0 if s == pos else 0.0)
                  for s in range(S)]
            tot = sum(ws) or 1.0
            return [w / tot for w in ws]

        # v8b: детерминистическая ЧИСТАЯ секция по позиции (без смешения —
        # интерполяция гибридизует хвосты и теряет концентрацию obe)
        def mixed_bucket(t_virt: float, tl_key: tuple):
            x = t_virt / fit_tok_total * S
            s0 = max(0, min(S - 1, int(x)))
            a = sec_trans[s0].get(tl_key)
            return dict(a) if a else None

        out: list[str] = []
        tail: tuple[str, ...] = ()
        prev: str | None = None
        gtok = 0
        line_pos = 0
        line_len = max(1, rng.choice(ctx.line_lengths) if ctx.line_lengths else 12)
        cur_sec = min(S - 1, max(0, int(gtok * span_scale / fit_tok_total * S)))
        if track_genres and joint_cells:
            _k0 = min(len(joint_cells) - 1, int(gtok * span_scale / fit_tok_total * S))
            _cds0 = list(joint_cells[_k0])
            if _cds0:
                cur_topic, cur_dia_line = rng.choices(
                    _cds0, weights=[joint_cells[_k0][cd] for cd in _cds0])[0]
        elif track_genres:
            _k0 = min(len(genre_sec) - 1, int(gtok * span_scale / fit_tok_total * S))
            _ws0 = [genre_sec[_k0].get(g, 0.0) for g in genre_names]
            if sum(_ws0) > 0:
                cur_topic = rng.choices(genre_names, weights=_ws0)[0]
        budget = ctx.n_tokens
        guard = 0
        while len(out) < budget and guard < budget * 4:
            guard += 1
            if line_reset and prev is None:
                tail = ()
            w: str | None = None
            # H21: жанровая ветка — ГОЛОВА цепочки выбора (защита от
            # перезаписи, урок H11); слово из жанрового списка секции
            if (track_genres and p_topic > 0 and cur_topic is not None
                    and rng.random() < p_topic and genre_lists.get(cur_topic)):
                w = rng.choice(genre_lists[cur_topic])
            if phrases and rng.random() < p_phrase:
                ph = rng.choices(phrases, weights=ph_w)[0]
                for pw in ph:
                    if len(out) >= budget:
                        break
                    # rep_avoid внутри фраз: пропуск слова, совпадающего
                    # с предыдущим токеном выхода
                    if pw == prev and rng.random() < rep_avoid:
                        continue
                    out.append(pw)
                    if track_genres:
                        out_genres.append(cur_topic)
                    prev = pw
                    gtok += 1
                    gs2 = glyphs_of(pw)
                    line_pos += 1
                    tl2 = int(self.params.get("tail_len", 2))
                    tail = tuple(gs2[-tl2:]) if tl2 > 0 else ()
                continue
            if w is None and prev is not None and rng.random() < self.params.get("p_repeat", 0.0):
                w = prev
            elif w is None and rare_words and rng.random() < p_rare:
                # грамматичный нонс (v4): старт-глиф подчиняется P(начало|tail)
                # ТЕКУЩЕЙ СЕКЦИИ
                bucket = mixed_bucket(gtok * span_scale, tail) if tail else None
                sp: dict[str, float] = {}
                if bucket:
                    bsum = sum(bucket.values()) or 1
                    agg: Counter = Counter()
                    for wd, c in bucket.items():
                        rgs = glyphs_of(wd)
                        if rgs:
                            agg[rgs[0]] += c
                    sp = {g: c / bsum for g, c in agg.items()}
                if not sp:
                    gs_all = Counter()
                    for w2 in words:
                        rgs = glyphs_of(w2)
                        if rgs:
                            gs_all[rgs[0]] += vocab[w2]
                    tsum = sum(gs_all.values()) or 1
                    sp = {g: c / tsum for g, c in gs_all.items()}
                gs_list = list(sp)
                for _ in range(6):
                    g = rng.choices(gs_list, weights=[sp[x] for x in gs_list])[0]
                    if rare_by_start.get(g):
                        w = rare_by_start[g].pop()
                        break
                if w is None:
                    w = rare_words[0] if rare_words else None
                # H20: диалектный фильтр редких — accept/reject по согласию
                if w is not None and dialect_rate and dialect_gain > 0:
                    for _ in range(3):
                        if rng.random() < min(1.0, dialect_mult(w, cur_dialect())):
                            break
                        w = None
                        for _ in range(6):
                            g = rng.choices(gs_list, weights=[sp[x] for x in gs_list])[0]
                            if rare_by_start.get(g):
                                w = rare_by_start[g].pop()
                                break
                        if w is None:
                            w = rare_words[0] if rare_words else None
                tail = ()
            elif w is None and rng.random() < p_new:
                if dialect_rate and dialect_gain > 0:
                    dia = cur_dialect()
                    w_pn = [max(0.02, wt * (1.0 + len_pull * (len(glyphs_of(x)) - 4) / 4.0)
                                * dialect_mult(x, dia))
                            for x, wt in zip(words, weights)]
                    w = rng.choices(words, weights=w_pn)[0]
                else:
                    w_pn = [max(0.05, wt * (1.0 + len_pull * (len(glyphs_of(x)) - 4) / 4.0)
                                * math.exp(dialect_gain * suf_z(x, cur_sec)))
                            for x, wt in zip(words, weights)]
                    w = rng.choices(words, weights=w_pn)[0]
            elif w is None:
                # v8: детерминистическая интерполяция секций по позиции
                bucket = mixed_bucket(gtok * span_scale, tail) if tail else None
                # p_glob (H12): подмес глобального переходника — секционное
                # смешение сплющивает голову Ципфа, глобальный восстанавливает
                if p_glob > 0 and rng.random() < p_glob:
                    bucket = glob_trans.get(tail) if tail else None
                if bucket:
                    ws = list(bucket)
                    bsum3 = sum(bucket.values()) or 1
                    # v9 (H12): адресный усилитель стыка — q-старт после
                    # y-концовки (явление из fit, сила = параметр)
                    y_end = bool(tail) and tail[-1] == "y"
                    dia = cur_dialect() if (dialect_rate and dialect_gain > 0) else None
                    ws_w = [bucket[x] * (1 + bonus_k * bucket[x] / bsum3)
                            * max(0.05, 1.0 + len_pull * (len(glyphs_of(x)) - 4) / 4.0)
                            * max(0.05, q_boost if (y_end and glyphs_of(x)[:1] == ["q"]) else 1.0)
                            * (dialect_mult(x, dia) if dia else 1.0)
                            for x in ws]
                    w = rng.choices(ws, weights=ws_w)[0]
                else:
                    w = rng.choices(words, weights=weights)[0]
            # rep_avoid (H12): язык избегает немедленных повторов
            # (в MS доля 0.008): с вероятностью rep_avoid выбирается другое слово из того же бакета
            if w == prev and w is not None and rng.random() < rep_avoid:
                bucket2 = mixed_bucket(gtok * span_scale, tail) if tail else None
                if bucket2:
                    ws2 = [x for x in bucket2 if x != w]
                    if ws2:
                        bsum4 = sum(bucket2.values()) or 1
                        ws_w2 = [bucket2[x] * (1 + bonus_k * bucket2[x] / bsum4)
                                 * max(0.05, 1.0 + len_pull * (len(glyphs_of(x)) - 4) / 4.0)
                                 for x in ws2]
                        w = rng.choices(ws2, weights=ws_w2)[0]
            out.append(w)
            if track_genres:
                out_genres.append(cur_topic)
            prev = w
            gtok += 1
            gs = glyphs_of(w)
            line_pos += 1
            tl = int(self.params.get("tail_len", 2))
            tail = tuple(gs[-tl:]) if tl > 0 else ()
            if line_pos >= line_len:
                line_len = max(1, rng.choice(ctx.line_lengths) if ctx.line_lengths else 12)
                line_pos = 0
                if line_reset:
                    tail = ()
                # H12: секция строки по составу w_s(t) — тренд долей,
                # экстраполированный на виртуальную позицию (comp_drift)
                wts = sec_weights(gtok * span_scale)
                cur_sec = rng.choices(range(S), weights=wts)[0]
                # H24: совместная ячейка (жанр, диалект) секции; иначе жанр
                if track_genres and joint_cells:
                    _k = min(len(joint_cells) - 1, int(gtok * span_scale / fit_tok_total * S))
                    _cds = list(joint_cells[_k])
                    if _cds:
                        cur_topic, cur_dia_line = rng.choices(
                            _cds, weights=[joint_cells[_k][cd] for cd in _cds])[0]
                elif track_genres:
                    _k = min(len(genre_sec) - 1, int(gtok * span_scale / fit_tok_total * S))
                    _ws = [genre_sec[_k].get(g, 0.0) for g in genre_names]
                    if sum(_ws) > 0:
                        cur_topic = rng.choices(genre_names, weights=_ws)[0]
        if track_genres:
            self.last_genres = out_genres
        return _rechunk_like(out[:budget], ctx)
