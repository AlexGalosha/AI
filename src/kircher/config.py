"""Конфигурация движка: пути, объёмы, воспроизводимость."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


def default_root() -> Path:
    return Path(__file__).resolve().parents[2]


@dataclass
class EngineConfig:
    root: Path = field(default_factory=default_root)
    transcription: str = "ZL3b-n"       # основная транскрипция (docs/DATA.md)
    transcription_alt: str = "IT2a-n"   # для проверки устойчивости батареи
    variant: int = 0                    # какой вариант чтения [a:b] брать
    volume: int = 5000                  # токенов на пробу (выровненный объём)
    windows: int = 5                    # число бутстрэп-окон на сигнатуру
    holdout_share: float = 0.5          # доля фолио для обучения (Schwartz 2026)
    seed: int = 20261231
    generations: int = 3
    trials_per_generation: int = 6
    z_reject: float = 3.0               # порог |z| для отказа по метрике
    bh_q: float = 0.05                  # поправка Бенджамини–Хохберга
    results_dir_override: Path | None = None  # для тестов и альтернативных прогонов
    stratify_split: bool = False         # H22: жанрово-стратифицированный сплит

    @property
    def raw_dir(self) -> Path:
        return self.root / "data" / "raw"

    @property
    def external_dir(self) -> Path:
        return self.root / "data" / "external"

    @property
    def results_dir(self) -> Path:
        return self.results_dir_override or (self.root / "results" / "kircher")

    @property
    def ledger_path(self) -> Path:
        return self.results_dir / "ledger.jsonl"

    @property
    def knowledge_path(self) -> Path:
        return self.results_dir / "knowledge.json"

    @property
    def targets_path(self) -> Path:
        return self.results_dir / "targets.json"

    @property
    def state_path(self) -> Path:
        return self.results_dir / "state.json"

    @property
    def report_path(self) -> Path:
        return self.results_dir / "report.md"

    @property
    def plugins_dir(self) -> Path:
        return self.root / "plugins"

    def ensure_dirs(self) -> None:
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
