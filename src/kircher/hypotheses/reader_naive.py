"""Reader-плагин: наивная моноалфавитная подстановка (класс, исключённый в 2026).

Демонстрирует reader-путь движка: fit на fit-половине (жадное сопоставление
частот глифов и латинских букв), декодирование hold-половины, тест читаемости
с проверкой мощности. Засев базы знаний исключает это семейство — движок не
предлагает его сам; включение обратно (удалением записи в knowledge.json)
позволяет воспроизвести его отказ механически.
"""
from __future__ import annotations

from collections import Counter

from voynich.metrics import Lines

from .base import GenContext, Hypothesis
from ..registry import register_family

LATIN_FREQ = "etaoinshrdlucmfwypvbgkqjxz"


@register_family
class NaiveMonoalphabetic(Hypothesis):
    family_id = "naive_monoalphabetic"
    kind = "reader"
    summary = "жадная частотная моноалфавитная подстановка на латинский (контроль reader-конвейера)"

    @classmethod
    def default_params(cls) -> dict:
        return {"target": "latin"}

    @classmethod
    def param_space(cls) -> dict:
        return {"target": ["latin"]}

    def fit(self, ctx: GenContext) -> None:
        glyph_freq = Counter()
        for line in ctx.fit_lines:
            for w in line:
                glyph_freq.update(self.glyph_fn()(w))
        self.mapping = {g: LATIN_FREQ[i] for i, (g, _) in enumerate(glyph_freq.most_common(len(LATIN_FREQ)))}

    def decode(self, lines: Lines) -> list[list[str]]:
        out: Lines = []
        for line in lines:
            out.append(["".join(self.mapping.get(g, "?") for g in self.glyph_fn()(w)) for w in line])
        return out
