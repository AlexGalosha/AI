"""Базовые классы гипотез.

Два вида гипотез:
  - generator: порождает текст (строки слов) — проверяется батареей сигнатурных тестов;
  - reader: правило чтения (расшифровки) — обучается на fit-половине фолио и
    декодирует hold-половину; проверяется калиброванным тестом читаемости.

Мутации и кроссовер — общие, по param_space() каждого семейства: это то, что
стратегия поиска меняет при неудаче гипотезы.
"""
from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from voynich.metrics import Lines


class DataUnavailable(RuntimeError):
    """Нужные кандидату внешние данные отсутствуют — испытание uninformative."""


@dataclass
class GenContext:
    """Всё, что нужно кандидату для порождения/чтения."""

    n_tokens: int                       # выровненный объём (токенов)
    line_lengths: list[int]             # эмпирические длины строк рукописи
    seed: int
    fit_lines: Lines = field(default_factory=list)   # fit-половина рукописи
    hold_lines: Lines = field(default_factory=list)  # hold-половина
    glyph_fn: Callable[[str], list[str]] = lambda w: list(w)
    raw_dir: Path = Path("data/raw")
    external_dir: Path = Path("data/external")
    glyph_unigrams: dict[str, float] = field(default_factory=dict)  # частоты глифов fit-половины
    word_lengths: list[int] = field(default_factory=list)  # длины слов (в глифах) fit-половины
    line_langs: list[str] | None = None  # H20: диалект ($L) каждой строки fit+hold
    line_genres: list[str] | None = None  # H21: жанр ($I) каждой строки fit+hold

    def glyph_weights(self) -> dict[str, float]:
        return self.glyph_unigrams or {"d": 1.0, "a": 1.0, "i": 1.0, "o": 1.0, "n": 1.0, "y": 1.0}


def glyph_stats_of_lines(lines: Lines, glyph_fn=Callable) -> dict[str, float]:
    from collections import Counter

    from voynich.ivtff import glyphs_of

    fn = glyph_fn or glyphs_of
    c = Counter(g for line in lines for w in line for g in fn(w))
    total = sum(c.values()) or 1
    return {k: v / total for k, v in c.items()}


def word_lengths_of_lines(lines: Lines, glyph_fn=Callable) -> list[int]:
    from voynich.ivtff import glyphs_of

    fn = glyph_fn or glyphs_of
    return [len(fn(w)) for line in lines for w in line]


class Hypothesis:
    """Семейство гипотез. Подклассы задают family_id, summary, default_params, param_space.

    alphabet: "eva" — единица сравнения глиф EVA; "letters" — обычные буквы.
    Для буквенных кандидатов глифовые и стыковые метрики не определены
    (буква ≠ глиф, FINDINGS §4) — батарея честно возвращает uninformative
    по ним, а не отказ.
    """

    family_id: str = "base"
    kind: str = "generator"          # generator | reader
    summary: str = ""
    alphabet: str = "eva"

    def __init__(self, params: dict | None = None):
        self.params: dict = {**self.default_params(), **(params or {})}

    # ---- контракт ----
    @classmethod
    def default_params(cls) -> dict:
        return {}

    @classmethod
    def param_space(cls) -> dict:
        """{параметр: (lo, hi) для чисел | [варианты] для выбора}."""
        return {}

    def generate(self, ctx: GenContext) -> Lines:
        raise NotImplementedError("generator-семейство обязано реализовать generate()")

    def fit(self, ctx: GenContext) -> None:
        if self.kind == "reader":
            raise NotImplementedError("reader-семейство обязано реализовать fit()")
        return None

    def decode(self, lines: Lines) -> list[str]:
        raise NotImplementedError("reader-семейство обязано реализовать decode()")

    def glyph_fn(self):
        """Функция разбиения слова на единицы (глифы EVA или буквы)."""
        from voynich.ivtff import glyphs_of

        return glyphs_of

    # ---- эволюция (общая, по param_space) ----
    def mutate(self, rng: random.Random, scale: float = 1.0) -> dict:
        new = copy.deepcopy(self.params)
        for key, space in self.param_space().items():
            if isinstance(space, tuple) and len(space) == 2 and all(isinstance(v, (int, float)) for v in space):
                lo, hi = space
                width = (hi - lo) * 0.25 * scale
                val = float(new.get(key, (lo + hi) / 2)) + rng.gauss(0, width)
                new[key] = round(min(hi, max(lo, val)), 6)
            elif isinstance(space, (list, tuple)):
                if rng.random() < 0.5 and space:
                    new[key] = rng.choice(list(space))
        return new

    def uniform_params(self, rng: random.Random) -> dict:
        """Равномерная случайная точка пространства параметров.

        Локальные мутации застревают в окрестности отвергнутых конфигураций;
        равномерный сэмпл даёт повторным попыткам настоящую новизну.
        """
        new: dict = {}
        for key, space in self.param_space().items():
            if isinstance(space, tuple) and len(space) == 2 and all(isinstance(v, (int, float)) for v in space):
                lo, hi = space
                new[key] = round(rng.uniform(lo, hi), 6)
            elif isinstance(space, (list, tuple)) and space:
                new[key] = rng.choice(list(space))
        for k, v in self.default_params().items():
            new.setdefault(k, v)
        return new

    def crossover(self, other_params: dict, rng: random.Random) -> dict:
        child = copy.deepcopy(self.params)
        for key in list(child.keys()):
            if key in other_params and rng.random() < 0.5:
                child[key] = copy.deepcopy(other_params[key])
        return child

    def feature_vector(self) -> dict[str, float]:
        """Числовые признаки параметров для суррогатной модели."""
        feats: dict[str, float] = {}
        for key, space in self.param_space().items():
            v = self.params.get(key)
            if isinstance(space, tuple) and len(space) == 2 and all(isinstance(x, (int, float)) for x in space):
                lo, hi = space
                try:
                    feats[f"{self.family_id}:{key}"] = (float(v) - lo) / (hi - lo) if hi > lo else 0.0
                except (TypeError, ValueError):
                    continue
            elif isinstance(space, (list, tuple)) and space:
                try:
                    feats[f"{self.family_id}:{key}"] = list(space).index(v) / len(space)
                except ValueError:
                    continue
        return feats

    def describe(self) -> str:
        ps = ", ".join(f"{k}={v}" for k, v in self.params.items())
        return f"{self.family_id}({ps})"
