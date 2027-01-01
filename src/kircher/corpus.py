"""Корпус: загрузка транскрипции, срезы (Currier, разделы), отложенные наборы, окна.

Переиспользует парсер voynich.ivtff. Правила выравнивания объёма — как в
scripts/length_matched.py: строки кандидата режутся по эмпирическим длинам строк
рукописи (rechunk), чтобы стыки слов считались в одинаковых условиях.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path

from voynich.ivtff import Locus, glyphs_of, load_ivtff, words_of
from voynich.metrics import Lines, rechunk, take_tokens

from .config import EngineConfig


def load_lines(path: Path, variant: int = 0) -> tuple[list[Locus], Lines]:
    """Транскрипция → (локусы, строки слов)."""
    loci = load_ivtff(path, variant=variant)
    lines: Lines = [words_of(l.text, "split") for l in loci]
    lines = [l for l in lines if l]
    return loci, lines


@dataclass
class Slice:
    """Срез корпуса: подмножество строк с именем и метаданными."""

    name: str
    lines: Lines
    currier: str | None = None     # A / B / None (весь корпус)
    section: str | None = None     # тег $I (гербарий, рецепты, ...)


@dataclass
class TargetStats:
    """Целевые сигнатуры среза: среднее и разброс по бутстрэп-окнам."""

    slice_name: str
    n_tokens: int
    metrics: dict[str, float] = field(default_factory=dict)   # среднее по окнам
    spread: dict[str, float] = field(default_factory=dict)    # sd по окнам (выборочная)
    defined: list[str] = field(default_factory=list)          # метрики, определённые во всех окнах


def window_lines(lines: Lines, n_tokens: int, rng: random.Random) -> Lines:
    """Случайное окно из n токенов; строки режутся по эмпирическим длинам строк."""
    total = sum(len(l) for l in lines)
    if total <= n_tokens:
        return [list(l) for l in lines]
    start_words = rng.randrange(0, total - n_tokens)
    # идём по строкам, отрезая поток с позиции start_words
    flat: list[str] = []
    pos = 0
    taken = False
    for l in lines:
        if not taken:
            if pos + len(l) <= start_words:
                pos += len(l)
                continue
            # первая строка, из которой берём
            head = l[start_words - pos:] if start_words > pos else list(l)
            flat.extend(head)
            pos += len(l)
            taken = True
        else:
            flat.extend(l)
        if len(flat) >= n_tokens:
            break
    tokens = flat[:n_tokens]
    line_lengths = [len(l) for l in lines]
    return rechunk(tokens, line_lengths)


def bootstrap_windows(lines: Lines, n_tokens: int, windows: int, seed: int) -> list[Lines]:
    rng = random.Random(seed)
    return [window_lines(lines, n_tokens, rng) for _ in range(windows)]


def folio_split(loci: list[Locus], holdout_share: float = 0.5,
                stratify: bool = False) -> tuple[list[str], list[str]]:
    """Делит фолио на fit/hold: подряд (по умолчанию) или по жанрам ($I).

    Подряд: первая половина фолио → fit, вторая → hold. Так как рукопись
    группирует жанры, подряд даёт жанрово смещённый сплит (H21): fit =
    гербарий, hold = рецепты. stratify=True делит ВНУТРИ каждого жанра
    пропорционально по порядку фолио — половины жанрово сбалансированы.
    Возвращает (fit_pages, hold_pages).
    """
    pages: list[str] = []
    seen: set[str] = set()
    genre_of_page: dict[str, str] = {}
    for l in loci:
        if l.page not in seen:
            seen.add(l.page)
            pages.append(l.page)
        if l.page and getattr(l, "illustration", None):
            genre_of_page.setdefault(l.page, l.illustration)
    if stratify:
        by_genre: dict[str, list[str]] = {}
        for p in pages:
            by_genre.setdefault(genre_of_page.get(p, "?"), []).append(p)
        fit, hold = [], []
        for g, ps in by_genre.items():
            kf = int(len(ps) * (1 - holdout_share))
            fit.extend(ps[:kf])
            hold.extend(ps[kf:])
        return sorted(fit), sorted(hold)
    k = int(len(pages) * (1 - holdout_share))
    return sorted(pages[:k]), sorted(pages[k:])


def pages_of(loci: list[Locus], pages: set[str]) -> list[Locus]:
    return [l for l in loci if l.page in pages]


def currier_of(loci: list[Locus], lang: str) -> list[Locus]:
    return [l for l in loci if l.currier == lang]


def corpus_slices(loci: list[Locus], lines: Lines) -> list[Slice]:
    """Срезы: весь корпус, Currier A, Currier B. Разделы ($I) добавляются при prepare."""
    out = [Slice("full", lines)]
    # сопоставление строк локусам по порядку (строки без слов пропущены)
    it = iter(lines)
    by_currier: dict[str, list[list[str]]] = {"A": [], "B": []}
    matched = 0
    for l in loci:
        ws = words_of(l.text, "split")
        if not ws:
            continue
        matched += 1
        if l.currier in by_currier:
            by_currier[l.currier].append(ws)
    for lang in ("A", "B"):
        if by_currier[lang]:
            out.append(Slice(f"currier_{lang}", by_currier[lang], currier=lang))
    return out


class Corpus:
    """Загруженная транскрипция + производные наборы."""

    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg
        self.path = cfg.raw_dir / f"{cfg.transcription}.txt"
        if not self.path.exists():
            raise FileNotFoundError(
                f"{self.path} не найден; сначала запустите scripts/fetch_data.py"
            )
        self.loci, self.lines = load_lines(self.path, variant=cfg.variant)
        self.slices = corpus_slices(self.loci, self.lines)
        self.fit_pages, self.hold_pages = folio_split(self.loci, cfg.holdout_share,
                                                      stratify=getattr(cfg, "stratify_split", False))

    def slice(self, name: str) -> Slice:
        for s in self.slices:
            if s.name == name:
                return s
        raise KeyError(name)

    def windows(self, slice_name: str = "full") -> list[Lines]:
        s = self.slice(slice_name)
        return bootstrap_windows(s.lines, self.cfg.volume, self.cfg.windows, self.cfg.seed)

    def fit_hold_lines(self) -> tuple[Lines, Lines]:
        """Строки слов fit/hold половин (для проверки переноса)."""
        fit_pages, hold_pages = set(self.fit_pages), set(self.hold_pages)
        fit, hold, langs, genres = [], [], [], []
        genre_of_page = {}
        for l in self.loci:
            if l.page and getattr(l, "illustration", None):
                genre_of_page[l.page] = l.illustration
        for l in self.loci:
            ws = words_of(l.text, "split")
            if not ws:
                continue
            if l.page in fit_pages:
                fit.append(ws)
                langs.append(l.currier or "?")
                genres.append(genre_of_page.get(l.page, "?"))
            elif l.page in hold_pages:
                hold.append(ws)
                langs.append(l.currier or "?")
                genres.append(genre_of_page.get(l.page, "?"))
        self.line_langs = langs
        self.line_genres = genres
        return fit, hold
