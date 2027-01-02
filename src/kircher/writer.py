"""Experimental Voynich Writer scaffold.

Structural mode recombines attested EVA word forms using train-only context
statistics. Hypothesis mode renders explicitly supplied gloss-to-glyph mappings.
Neither mode claims to decode or reproduce the manuscript's meaning.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import random
from typing import Mapping, Sequence

from voynich.ivtff import Locus, glyphs_of, words_of


@dataclass(frozen=True)
class WriterConfig:
    """Sampling controls. Context is previous-word-final-glyph only."""
    use_previous_word_context: bool = True
    min_context_observations: int = 2


@dataclass(frozen=True)
class GeneratedLine:
    words: tuple[str, ...]
    mode: str
    seed: int | None
    provenance: str

    @property
    def text(self) -> str:
        return ".".join(self.words)


class VoynichWriter:
    """A transparent, corpus-statistical recombination baseline.

    Fit this object on training folios only. Structural mode samples whole
    attested word forms; it does not invent translations or unseen vocabulary.
    """

    START = "<LINE_START>"

    def __init__(self, config: WriterConfig | None = None):
        self.config = config or WriterConfig()
        self.vocabulary: tuple[str, ...] = ()
        self.start_counts: Counter[str] = Counter()
        self.context_counts: dict[str, Counter[str]] = defaultdict(Counter)
        self.word_counts: Counter[str] = Counter()
        self.line_lengths: list[int] = []
        self.fitted = False

    @staticmethod
    def _final_glyph(word: str) -> str:
        glyphs = glyphs_of(word)
        return glyphs[-1] if glyphs else "<NO_GLYPH>"

    def fit(self, train_loci: Sequence[Locus]) -> "VoynichWriter":
        vocab: set[str] = set()
        self.start_counts.clear()
        self.context_counts.clear()
        self.word_counts.clear()
        self.line_lengths.clear()

        grouped: dict[tuple[str, str], list[str]] = {}
        for locus in train_loci:
            key = (locus.page, locus.line or locus.locus)
            grouped.setdefault(key, []).extend(words_of(locus.text, "split"))

        for words in grouped.values():
            if not words:
                continue
            self.line_lengths.append(len(words))
            vocab.update(words)
            self.word_counts.update(words)
            self.start_counts[words[0]] += 1
            previous = self.START
            for word in words[1:]:
                self.context_counts[previous].update([word])
                previous = self._final_glyph(word)

        # First word is sampled from the line-start distribution. Internal
        # words are conditioned on the previous word's final glyph.
        self.vocabulary = tuple(sorted(vocab))
        self.fitted = bool(self.vocabulary and self.line_lengths)
        if not self.fitted:
            raise ValueError("No readable words found in training loci")
        return self

    def _sample(self, counts: Mapping[str, int], rng: random.Random) -> str:
        items = [(word, count) for word, count in counts.items() if count > 0]
        if not items:
            items = [(word, self.word_counts[word]) for word in self.vocabulary]
        total = sum(weight for _, weight in items)
        pick = rng.randrange(total)
        for word, weight in items:
            pick -= weight
            if pick < 0:
                return word
        return items[-1][0]

    def generate_line(self, n_words: int | None = None,
                      seed: int | None = None) -> GeneratedLine:
        if not self.fitted:
            raise RuntimeError("fit() must be called before generation")
        rng = random.Random(seed)
        if n_words is None:
            n_words = rng.choice(self.line_lengths)
        if n_words < 1:
            raise ValueError("n_words must be at least 1")

        words = [self._sample(self.start_counts, rng)]
        while len(words) < n_words:
            context = self._final_glyph(words[-1])
            counts = self.context_counts.get(context, {})
            supported = (self.config.use_previous_word_context and
                         sum(counts.values()) >= self.config.min_context_observations)
            if not supported:
                counts = self.word_counts
            words.append(self._sample(counts, rng))

        return GeneratedLine(
            words=tuple(words), mode="structural", seed=seed,
            provenance="attested EVA word forms; train-only word-final context; no semantic decoding",
        )

    def generate_page(self, n_lines: int = 8, seed: int | None = None) -> tuple[GeneratedLine, ...]:
        if n_lines < 1:
            raise ValueError("n_lines must be at least 1")
        rng = random.Random(seed)
        return tuple(self.generate_line(seed=rng.randrange(2**32))
                     for _ in range(n_lines))

    def manifest(self) -> dict:
        if not self.fitted:
            raise RuntimeError("writer has not been fitted")
        return {
            "mode": "structural",
            "vocabulary_size": len(self.vocabulary),
            "training_line_count": len(self.line_lengths),
            "training_word_count": sum(self.word_counts.values()),
            "context": "previous word final glyph",
            "use_previous_word_context": self.config.use_previous_word_context,
            "semantic_decoding": False,
            "novel_word_forms": False,
        }


@dataclass(frozen=True)
class HypothesisLexicon:
    """Explicit, user/researcher-supplied mappings; no inferred meanings."""
    roots: Mapping[str, tuple[str, ...]]
    endings: Mapping[str, tuple[str, ...]]


class HypothesisWriter:
    """Render glosses only when every mapping has been explicitly supplied."""

    def __init__(self, lexicon: HypothesisLexicon):
        self.lexicon = lexicon

    def render_word(self, root_label: str, ending_label: str | None = None) -> str:
        if root_label not in self.lexicon.roots:
            raise KeyError(f"Unknown root label: {root_label}")
        glyphs = list(self.lexicon.roots[root_label])
        if ending_label is not None:
            if ending_label not in self.lexicon.endings:
                raise KeyError(f"Unknown ending label: {ending_label}")
            glyphs.extend(self.lexicon.endings[ending_label])
        if not glyphs:
            raise ValueError("A rendered word must contain at least one glyph")
        return "".join(glyphs)

    def render_sequence(self, items: Sequence[tuple[str, str | None]]) -> str:
        return ".".join(self.render_word(root, ending) for root, ending in items)


class GlyphSequenceWriter:
    """Generate novel EVA-like word forms from train-only glyph transitions.

    This is a character/glyph-level statistical generator, not a decipherment.
    The previous word's final glyph conditions the next word's first glyph;
    within-word transitions are learned separately.
    """

    START = "<LINE_START>"

    def __init__(self, min_context_observations: int = 2):
        if min_context_observations < 1:
            raise ValueError("min_context_observations must be positive")
        self.min_context_observations = min_context_observations
        self.initial_by_context: dict[str, Counter[str]] = defaultdict(Counter)
        self.initial_unigram: Counter[str] = Counter()
        self.transitions: dict[str, Counter[str]] = defaultdict(Counter)
        self.glyph_counts: Counter[str] = Counter()
        self.length_counts: Counter[int] = Counter()
        self.fitted = False

    def fit(self, train_loci: Sequence[Locus]) -> "GlyphSequenceWriter":
        self.initial_by_context.clear()
        self.initial_unigram.clear()
        self.transitions.clear()
        self.glyph_counts.clear()
        self.length_counts.clear()

        grouped: dict[tuple[str, str], list[str]] = {}
        for locus in train_loci:
            key = (locus.page, locus.line or locus.locus)
            grouped.setdefault(key, []).extend(words_of(locus.text, "split"))

        for words in grouped.values():
            previous_final = self.START
            for word in words:
                gs = glyphs_of(word)
                if not gs:
                    continue
                self.initial_by_context[previous_final][gs[0]] += 1
                self.initial_unigram[gs[0]] += 1
                self.length_counts[len(gs)] += 1
                self.glyph_counts.update(gs)
                for left, right in zip(gs, gs[1:]):
                    self.transitions[left][right] += 1
                previous_final = gs[-1]

        self.fitted = bool(self.initial_unigram and self.length_counts)
        if not self.fitted:
            raise ValueError("No readable glyph sequences in training loci")
        return self

    @staticmethod
    def _sample(counts: Mapping, rng: random.Random):
        items = [(item, count) for item, count in counts.items() if count > 0]
        if not items:
            raise ValueError("Cannot sample from an empty distribution")
        pick = rng.randrange(sum(count for _, count in items))
        for item, count in items:
            pick -= count
            if pick < 0:
                return item
        return items[-1][0]

    def generate_word(self, previous_final: str | None = None,
                      length: int | None = None,
                      seed: int | None = None) -> str:
        if not self.fitted:
            raise RuntimeError("fit() must be called before generation")
        rng = random.Random(seed)
        context = previous_final if previous_final is not None else self.START
        if length is None:
            length = self._sample(self.length_counts, rng)
        if length < 1:
            raise ValueError("length must be at least 1")
        starts = self.initial_by_context.get(context, {})
        if sum(starts.values()) < self.min_context_observations:
            starts = self.initial_unigram
        glyphs = [self._sample(starts, rng)]
        while len(glyphs) < length:
            choices = self.transitions.get(glyphs[-1], {})
            if not choices:
                choices = self.glyph_counts
            glyphs.append(self._sample(choices, rng))
        return "".join(glyphs)

    def generate_line(self, n_words: int = 8,
                      seed: int | None = None) -> GeneratedLine:
        if not self.fitted:
            raise RuntimeError("fit() must be called before generation")
        if n_words < 1:
            raise ValueError("n_words must be at least 1")
        rng = random.Random(seed)
        words: list[str] = []
        previous_final = None
        for _ in range(n_words):
            word = self.generate_word(previous_final=previous_final,
                                      seed=rng.randrange(2**32))
            words.append(word)
            gs = glyphs_of(word)
            previous_final = gs[-1] if gs else None
        return GeneratedLine(
            words=tuple(words), mode="glyph-sequence", seed=seed,
            provenance="train-only EVA glyph transitions; previous-final-glyph onset context; synthetic, no semantic decoding",
        )

    def generate_page(self, n_lines: int = 8, words_per_line: int = 8,
                      seed: int | None = None) -> tuple[GeneratedLine, ...]:
        if n_lines < 1 or words_per_line < 1:
            raise ValueError("n_lines and words_per_line must be at least 1")
        rng = random.Random(seed)
        return tuple(self.generate_line(words_per_line, rng.randrange(2**32))
                     for _ in range(n_lines))

    def manifest(self) -> dict:
        if not self.fitted:
            raise RuntimeError("writer has not been fitted")
        return {
            "mode": "glyph-sequence",
            "glyph_inventory_size": len(self.glyph_counts),
            "training_glyph_count": sum(self.glyph_counts.values()),
            "training_word_count": sum(self.length_counts.values()),
            "word_length_distribution": dict(sorted(self.length_counts.items())),
            "initial_context": "previous word final glyph",
            "within_word_model": "first-order glyph transition",
            "semantic_decoding": False,
            "can_generate_unseen_word_forms": True,
        }
