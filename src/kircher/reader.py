"""Independent, conservative reader for the Voynich morphology hypotheses.

This module is a *diagnostic lexer*, not a decipherment engine. It applies an
explicit inventory of proposed roots and endings, preserves every valid
segmentation, and leaves unsupported tokens unresolved. It does not infer
meanings, train on the corpus, or use holdout data.

Important: the inventories below are hypotheses already present in the
project's research documents. Their use here is not an independent validation
of those hypotheses.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable


# Structural inventories, transcribed from the project's current protocol.
# These are not claimed to be proven readings.
ROOTS = ("qok", "qot", "lch", "ch", "sh", "ot", "ok")

# (spelling, status): "core" means repeatedly proposed in the protocol;
# "candidate" marks forms whose function or segmentation remains uncertain.
ENDINGS = (
    ("eedy", "core"),
    ("edy", "core"),
    ("ody", "core"),
    ("eey", "core"),
    ("ain", "core"),
    ("aiin", "core"),
    ("eol", "core"),
    ("eor", "core"),
    ("chy", "core"),
    ("ar", "core"),
    ("ol", "core"),
    ("or", "core"),
    ("os", "core"),
    ("ey", "core"),
    ("eody", "candidate"),
    ("al", "candidate"),
    ("am", "candidate"),
    ("dy", "candidate"),
    ("y", "core"),
)

_ROOTS_LONGEST = tuple(sorted(ROOTS, key=lambda x: (-len(x), x)))
_ENDINGS_LONGEST = tuple(sorted(ENDINGS, key=lambda x: (-len(x[0]), x[0])))


@dataclass(frozen=True, order=True)
class Analysis:
    token: str
    roots: tuple[str, ...]
    ending: str
    ending_status: str

    @property
    def segmentation(self) -> str:
        return "+".join((*self.roots, "-" + self.ending))


class VoynichReader:
    """Return all structurally licensed parses; never force a single reading."""

    def __init__(
        self,
        roots: Iterable[str] = ROOTS,
        endings: Iterable[tuple[str, str]] = ENDINGS,
        max_roots: int = 3,
    ) -> None:
        self.roots = tuple(sorted(set(roots), key=lambda x: (-len(x), x)))
        self.endings = tuple(
            sorted(set(endings), key=lambda x: (-len(x[0]), x[0]))
        )
        self.max_roots = max_roots

    def analyze(self, token: str) -> list[Analysis]:
        """Analyse one EVA token, retaining ambiguity and exact token spelling."""
        word = token.strip().lower()
        if not word or not word.isascii():
            return []
        found: set[Analysis] = set()

        def walk(pos: int, chosen: tuple[str, ...]) -> None:
            if chosen:
                rest = word[pos:]
                for ending, status in self.endings:
                    if rest == ending:
                        found.add(Analysis(word, chosen, ending, status))
            if len(chosen) >= self.max_roots:
                return
            for root in self.roots:
                if word.startswith(root, pos):
                    walk(pos + len(root), chosen + (root,))

        walk(0, ())
        return sorted(found)

    def read(self, tokens: Iterable[str]) -> list[dict[str, object]]:
        """Return one row per token, including explicit unresolved rows."""
        rows: list[dict[str, object]] = []
        for token in tokens:
            analyses = self.analyze(token)
            rows.append({
                "token": token,
                "status": "parsed" if analyses else "unresolved",
                "analyses": [
                    {
                        "segmentation": a.segmentation,
                        "roots": list(a.roots),
                        "ending": a.ending,
                        "ending_status": a.ending_status,
                    }
                    for a in analyses
                ],
            })
        return rows

    def evaluate(self, lines: Iterable[Iterable[str]]) -> dict[str, object]:
        """Corpus diagnostics only; no semantic accuracy is implied."""
        total = 0
        parsed = 0
        ambiguous = 0
        root_counts: Counter[str] = Counter()
        ending_counts: Counter[str] = Counter()
        unresolved_examples: list[str] = []

        for line in lines:
            for token in line:
                total += 1
                analyses = self.analyze(token)
                if not analyses:
                    if len(unresolved_examples) < 30:
                        unresolved_examples.append(token)
                    continue
                parsed += 1
                if len(analyses) > 1:
                    ambiguous += 1
                # Count only tokens with a unique parse in lexical summaries.
                if len(analyses) == 1:
                    root_counts.update(analyses[0].roots)
                    ending_counts[analyses[0].ending] += 1

        return {
            "tokens": total,
            "parsed_tokens": parsed,
            "unresolved_tokens": total - parsed,
            "parsed_share": parsed / total if total else 0.0,
            "ambiguous_tokens": ambiguous,
            "ambiguity_share_of_parsed": ambiguous / parsed if parsed else 0.0,
            "unique_parse_root_counts": dict(root_counts),
            "unique_parse_ending_counts": dict(ending_counts),
            "unresolved_examples": unresolved_examples,
        }
