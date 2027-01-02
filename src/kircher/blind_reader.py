"""Leakage-resistant exploratory reader for EVA-transcribed Voynich text.

No semantic labels are inferred. Recurring word-final glyph n-grams are
learned from training folios only; unsupported words are left unparsed.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from typing import Iterable, Sequence
from voynich.ivtff import Locus, glyphs_of, words_of

EXCLUDED_FOLIOS = frozenset({"f83v", "f84v"})

@dataclass(frozen=True)
class SuffixEvidence:
    suffix: tuple[str, ...]
    occurrences: int
    distinct_stems: int

@dataclass(frozen=True)
class Parse:
    word: str
    glyphs: tuple[str, ...]
    root: tuple[str, ...] | None
    suffix: tuple[str, ...] | None
    status: str
    confidence: float

def deterministic_folio_split(loci: Sequence[Locus], holdout_share: float = 0.20,
                              salt: str = "voynich-blind-reader-v1",
                              excluded: frozenset[str] = EXCLUDED_FOLIOS
                              ) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """Split whole folios within joint ($I,$L) strata using stable SHA-256 order."""
    if not 0.0 < holdout_share < 1.0:
        raise ValueError("holdout_share must be between 0 and 1")
    page_meta: dict[str, tuple[str, str]] = {}
    for locus in loci:
        if locus.page:
            page_meta.setdefault(locus.page, (locus.illustration or "?",
                                              locus.currier or "?"))
    strata: dict[tuple[str, str], list[str]] = defaultdict(list)
    for page, meta in page_meta.items():
        if page not in excluded:
            strata[meta].append(page)
    train, holdout, notes = [], [], {}
    for (section, currier), pages in sorted(strata.items()):
        ordered = sorted(pages, key=lambda p: sha256(
            f"{salt}|{section}|{currier}|{p}".encode()).hexdigest())
        n_hold = min(len(ordered) - 1, int(round(len(ordered) * holdout_share)))
        if len(ordered) < 2:
            n_hold = 0
        holdout.extend(ordered[:n_hold])
        train.extend(ordered[n_hold:])
        notes[f"I={section};L={currier}"] = [
            f"total={len(ordered)}", f"train={len(ordered)-n_hold}",
            f"holdout={n_hold}"]
    # Excluded pages are kept in training so every source locus remains accounted for.
    train.extend(page for page in page_meta if page in excluded)
    return sorted(train), sorted(holdout), notes

def _words(loci: Iterable[Locus]) -> list[str]:
    return [w for locus in loci for w in words_of(locus.text, "split")]

class BlindReader:
    """Train-only suffix induction with explicit abstention."""
    def __init__(self, min_occurrences: int = 5, min_distinct_stems: int = 2,
                 max_suffix_glyphs: int = 3):
        if min_occurrences < 1 or min_distinct_stems < 1 or max_suffix_glyphs < 1:
            raise ValueError("thresholds must be positive")
        self.min_occurrences = min_occurrences
        self.min_distinct_stems = min_distinct_stems
        self.max_suffix_glyphs = max_suffix_glyphs
        self.suffixes: dict[tuple[str, ...], SuffixEvidence] = {}
        self.train_word_count = 0
        self.fitted = False

    def fit(self, train_loci: Sequence[Locus]) -> "BlindReader":
        counts: Counter[tuple[str, ...]] = Counter()
        stems: dict[tuple[str, ...], set[tuple[str, ...]]] = defaultdict(set)
        words = _words(train_loci)
        self.train_word_count = len(words)
        for word in words:
            gs = tuple(glyphs_of(word))
            for n in range(1, min(self.max_suffix_glyphs, len(gs) - 1) + 1):
                suffix, stem = gs[-n:], gs[:-n]
                counts[suffix] += 1
                stems[suffix].add(stem)
        self.suffixes = {
            s: SuffixEvidence(s, count, len(stems[s]))
            for s, count in counts.items()
            if count >= self.min_occurrences
            and len(stems[s]) >= self.min_distinct_stems
        }
        self.fitted = True
        return self

    def parse_word(self, word: str) -> Parse:
        if not self.fitted:
            raise RuntimeError("fit() must be called before parse_word()")
        gs = tuple(glyphs_of(word))
        if not gs:
            return Parse(word, gs, None, None, "unreadable", 0.0)
        candidates = [s for s in self.suffixes
                      if len(s) < len(gs) and gs[-len(s):] == s]
        if not candidates:
            return Parse(word, gs, None, None, "unparsed", 0.0)
        suffix = max(candidates, key=lambda s: (len(s), self.suffixes[s].occurrences))
        ev = self.suffixes[suffix]
        # Evidence score, explicitly not a calibrated probability.
        confidence = min(1.0, ev.distinct_stems / 10.0) * min(1.0, ev.occurrences / 20.0)
        return Parse(word, gs, gs[:-len(suffix)], suffix, "parsed", confidence)

    def parse_loci(self, loci: Sequence[Locus]) -> list[Parse]:
        return [self.parse_word(w) for w in _words(loci)]

    def manifest(self) -> dict:
        if not self.fitted:
            raise RuntimeError("reader has not been fitted")
        return {
            "method": "train-only frequent final glyph n-grams",
            "train_word_count": self.train_word_count,
            "thresholds": {"min_occurrences": self.min_occurrences,
                           "min_distinct_stems": self.min_distinct_stems,
                           "max_suffix_glyphs": self.max_suffix_glyphs},
            "suffixes": [{"suffix": list(e.suffix), "occurrences": e.occurrences,
                          "distinct_stems": e.distinct_stems}
                         for e in sorted(self.suffixes.values(),
                                         key=lambda x: (x.suffix, x.occurrences))],
            "semantic_labels": None,
        }

def evaluate(reader: BlindReader, holdout_loci: Sequence[Locus]) -> dict:
    """Report coverage and abstention, never semantic accuracy."""
    parses = reader.parse_loci(holdout_loci)
    total = len(parses)
    parsed = sum(p.status == "parsed" for p in parses)
    return {"tokens": total, "parsed": parsed, "unparsed": total - parsed,
            "coverage": parsed / total if total else 0.0,
            "unique_types": len({p.word for p in parses}),
            "parsed_types": len({p.word for p in parses if p.status == "parsed"}),
            "warning": "Coverage is not accuracy; no semantic decoding is performed."}
