"""Метрики текста на уровне строк: корпус = список строк, строка = список слов.

Все функции принимают одинаковый формат, поэтому рукопись и контроли сравниваются напрямую.
glyph_fn: функция разбиения слова на глифы (для EVA — glyphs_of, для обычных букв — list).
"""

from __future__ import annotations

import math
import random
from collections import Counter
from typing import Callable

import numpy as np

from .ivtff import glyphs_of

Lines = list[list[str]]


def _entropy(counter: Counter) -> float:
    n = sum(counter.values())
    return -sum((c / n) * math.log2(c / n) for c in counter.values() if c)


def _cond_entropy(pairs: list[tuple]) -> float:
    joint = Counter(pairs)
    left = Counter(a for a, _ in pairs)
    n = len(pairs)
    return -sum((c / n) * math.log2(c / left[a]) for (a, _), c in joint.items())


def _zipf_slope(counts: list[int], top: int = 1000) -> float:
    f = np.array(sorted(counts, reverse=True)[:top], dtype=float)
    r = np.arange(1, len(f) + 1, dtype=float)
    return float(np.polyfit(np.log(r), np.log(f), 1)[0])


def _mattr(tokens: list[str], window: int = 500) -> float:
    """Скользящее отношение типов к токенам: устойчиво к длине текста."""
    if len(tokens) < window:
        return len(set(tokens)) / max(1, len(tokens))
    vals = [len(set(tokens[i:i + window])) / window for i in range(0, len(tokens) - window + 1, window // 2)]
    return float(np.mean(vals))


def metrics(lines: Lines, glyph_fn: Callable[[str], list[str]] = glyphs_of) -> dict:
    tokens = [w for line in lines for w in line]
    n = len(tokens)
    wc = Counter(tokens)
    types = len(wc)
    hapax = sum(1 for v in wc.values() if v == 1)

    # глифы внутри слов
    word_glyphs = [glyph_fn(w) for w in tokens]
    glyph_seq = [g for gs in word_glyphs for g in gs]
    gc = Counter(glyph_seq)
    within = [p for gs in word_glyphs for p in zip(gs, gs[1:])]
    lens = Counter(len(gs) for gs in word_glyphs)

    # соседние слова внутри строки
    bigrams = [(a, b) for line in lines for a, b in zip(line, line[1:])]
    bc = Counter(bigrams)
    yq = end_y = start_q = pairs_n = 0
    for a, b in bigrams:
        pairs_n += 1
        ea = a[-1:]
        sb = b[:1]
        end_y += ea == "y"
        start_q += sb == "q"
        yq += ea == "y" and sb == "q"
    exp_yq = end_y * start_q / pairs_n if pairs_n else 0.0

    # условная версия: P(q-начало | конец y) / P(q-начало | прочие концы), внутри строки (как в S22)
    y_next = [b for a, b in bigrams if a[-1:] == "y"]
    o_next = [b for a, b in bigrams if a[-1:] != "y"]
    if y_next and o_next:
        py = sum(b[:1] == "q" for b in y_next) / len(y_next)
        po = sum(b[:1] == "q" for b in o_next) / len(o_next)
        cond_yq = round(py / po, 3) if po else None
    else:
        cond_yq = None

    return {
        "tokens": n,
        "types": types,
        "ttr": round(types / n, 4),
        "mattr_500": round(_mattr(tokens), 4),
        "hapax_share_of_types": round(hapax / types, 4),
        "zipf_slope_top1000": round(_zipf_slope(list(wc.values())), 3),
        "mean_word_glyphs": round(float(np.mean([len(g) for g in word_glyphs])), 3),
        "word_len_entropy_bits": round(_entropy(lens), 4),
        "word_entropy_bits": round(_entropy(wc), 4),
        "word_cond_entropy_bits_H(w|prev)": round(_cond_entropy(bigrams), 4),
        "glyph_entropy_bits": round(_entropy(gc), 4),
        "glyph_cond_entropy_bits_H(g|prev)": round(_cond_entropy(within), 4),
        "junction_yq_ratio": round(yq / exp_yq, 3) if exp_yq else None,
        "cond_yq_ratio": cond_yq,
        "share_end_y": round(end_y / pairs_n, 4) if pairs_n else None,
        "share_start_q": round(start_q / pairs_n, 4) if pairs_n else None,
        "immediate_repeat_share": round(sum(1 for a, b in bigrams if a == b) / len(bigrams), 4) if bigrams else None,
    }


def rechunk(tokens: list[str], line_lengths: list[int]) -> Lines:
    """Режет поток токенов на строки заданных длин (циклически по эмпирическому распределению)."""
    out: Lines = []
    i = 0
    k = 0
    while i < len(tokens):
        L = line_lengths[k % len(line_lengths)]
        out.append(tokens[i:i + L])
        i += L
        k += 1
    return out


def take_tokens(lines: Lines, n: int) -> Lines:
    """Обрезает корпус до ровно n токенов (сохраняя строки)."""
    out: Lines = []
    total = 0
    for line in lines:
        if total >= n:
            break
        take = line[: n - total]
        out.append(take)
        total += len(take)
    return out
