"""Базовые статистики текста: частоты, Zipf, энтропия, Currier A/B, стыки слов."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Iterable

import numpy as np

from .ivtff import Locus, glyphs_of, words_of


def word_tokens(loci: Iterable[Locus], uncertain_spaces: str = "split", currier: str | None = None) -> list[str]:
    out: list[str] = []
    for l in loci:
        if currier is not None and l.currier != currier:
            continue
        out.extend(words_of(l.text, uncertain_spaces))
    return out


def entropy(counts: Counter) -> float:
    total = sum(counts.values())
    return -sum((c / total) * math.log2(c / total) for c in counts.values() if c)


def cond_entropy(pairs: Iterable[tuple[str, str]]) -> float:
    """H(Y|X) по парам (x, y)."""
    pair_c: Counter = Counter()
    x_c: Counter = Counter()
    for x, y in pairs:
        pair_c[(x, y)] += 1
        x_c[x] += 1
    n = sum(pair_c.values())
    return -sum((c / n) * math.log2(c / x_c[x]) for (x, _), c in pair_c.items())


def zipf_slope(freqs: list[int], top: int = 1000) -> float:
    """Наклон log(f) ~ log(rank) по первым top рангам (ожидается около -1 для естественного текста)."""
    f = np.array(sorted(freqs, reverse=True)[:top], dtype=float)
    r = np.arange(1, len(f) + 1, dtype=float)
    slope, _ = np.polyfit(np.log(r), np.log(f), 1)
    return float(slope)


def summarize(words: list[str]) -> dict:
    c = Counter(words)
    n = len(words)
    lengths = Counter(len(glyphs_of(w)) for w in words)
    glyphs = [g for w in words for g in glyphs_of(w)]
    gc = Counter(glyphs)
    within_pairs = []
    for w in words:
        g = glyphs_of(w)
        within_pairs += list(zip(g, g[1:]))
    hapax = sum(1 for v in c.values() if v == 1)
    return {
        "tokens": n,
        "types": len(c),
        "hapax_types": hapax,
        "hapax_share_of_types": round(hapax / len(c), 4) if c else None,
        "ttr": round(len(c) / n, 4) if n else None,
        "zipf_slope_top1000": round(zipf_slope(list(c.values())), 3),
        "mean_word_glyphs": round(sum(len(glyphs_of(w)) for w in words) / n, 3),
        "glyph_entropy_bits": round(entropy(gc), 4),
        "glyph_cond_entropy_bits_H(next|prev)": round(cond_entropy(within_pairs), 4),
        "top20": c.most_common(20),
        "length_distribution_glyphs": dict(sorted(lengths.items())),
    }


def junction_stats(loci: Iterable[Locus], uncertain_spaces: str = "split") -> dict:
    """Соседние слова внутри одной строки: как часто «…y» + «q…» по сравнению с прочими концами.

    Проверяет заявление репозитория incrediblecrab (S22): y|q на границе слов.
    """
    pairs = 0
    yq = 0
    end_y = 0
    start_q = 0
    for l in loci:
        ws = words_of(l.text, uncertain_spaces)
        for a, b in zip(ws, ws[1:]):
            pairs += 1
            ea, sb = a[-1:], b[:1]
            if ea == "y":
                end_y += 1
            if sb == "q":
                start_q += 1
            if ea == "y" and sb == "q":
                yq += 1
    exp = end_y * start_q / pairs if pairs else 0
    return {
        "adjacent_pairs": pairs,
        "pairs_y_then_q": yq,
        "expected_if_independent": round(exp, 1),
        "ratio_observed_over_expected": round(yq / exp, 3) if exp else None,
    }


def currier_split(loci: list[Locus]) -> dict:
    out = {}
    for lang in ("A", "B"):
        out[lang] = summarize(word_tokens(loci, currier=lang))
    shared = set(word_tokens(loci, currier="A")) & set(word_tokens(loci, currier="B"))
    all_a = set(word_tokens(loci, currier="A"))
    all_b = set(word_tokens(loci, currier="B"))
    out["type_jaccard_A_B"] = round(len(all_a & all_b) / len(all_a | all_b), 4)
    out["shared_types"] = len(shared)
    return out
