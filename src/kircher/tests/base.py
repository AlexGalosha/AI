"""Базовые классы тестовой батареи.

Вердикты:
  passed        — предсказания гипотезы воспроизведены в рамках правила решения;
  rejected      — правило решения нарушено; в реестр пишется область действия;
  uninformative — у теста нет мощности против этого класса кандидатов (или нет
                  данных): отказ НЕ засчитывается (урок Schwartz 2026);
  inconclusive  — разброс слишком велик при доступном объёме: нужен другой
                  эксперимент, а не отказ.

Правило решения фиксируется в тесте ДО запуска (docs/HYPOTHESES.md §3).
Каждый тест несёт power_check(): доказательство, что тест отличает заведомо
известные контроли; тест без мощности не имеет права отвергать гипотезу.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..corpus import Corpus
    from ..hypotheses.base import GenContext, Hypothesis
    from ..signatures import TargetStats

VERDICTS = ("passed", "rejected", "uninformative", "inconclusive")


@dataclass
class TestResult:
    test_id: str
    verdict: str
    detail: dict = field(default_factory=dict)
    scope: str = ""        # что именно исключено (для rejected)
    note: str = ""         # пояснение для отчёта

    def to_json(self) -> dict:
        return {"test": self.test_id, "verdict": self.verdict, "detail": self.detail,
                "scope": self.scope, "note": self.note}


@dataclass
class PowerCheck:
    discriminates: bool
    note: str


class Test:
    """Тест батареи. Подклассы задают test_id и реализуют run()/power_check()."""

    test_id: str = "base"
    description: str = ""

    def power_check(self, ctx: "GenContext", corpus: "Corpus") -> PowerCheck:
        return PowerCheck(True, "power_check не определён: тест считается информативным по умолчанию")

    def run(self, hypothesis: "Hypothesis", cand_lines: list, cand_sig: dict,
            zs: dict, targets: dict, ctx: "GenContext", corpus: "Corpus") -> TestResult:
        raise NotImplementedError
