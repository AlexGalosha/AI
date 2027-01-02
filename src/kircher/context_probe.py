"""Out-of-sample probe of word-onset glyph predictability from local context.

This tests a necessary observable consequence of contextual dependence, not a
full decipherment and not, by itself, proof of a permutation cipher.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import math
from typing import Sequence

from voynich.ivtff import Locus, glyphs_of, words_of


@dataclass(frozen=True)
class Event:
    page: str
    line: str
    index: int
    word: str
    target: str
    previous_word_final: str
    previous_line_final: str


def extract_events(loci: Sequence[Locus]) -> list[Event]:
    """Extract ordered word-onset events with strictly local, observable context."""
    pages: dict[str, list[Locus]] = defaultdict(list)
    for locus in loci:
        pages[locus.page].append(locus)

    events: list[Event] = []
    bos = "<BOS>"
    for page, page_loci in pages.items():
        lines: dict[str, list[Locus]] = {}
        for locus in page_loci:
            key = locus.line or locus.locus
            lines.setdefault(key, []).append(locus)

        previous_word_final = bos
        previous_line_final = bos
        for line_key, line_loci in lines.items():
            line_words = [word for locus in line_loci
                          for word in words_of(locus.text, "split")]
            line_glyphs = [glyphs_of(word) for word in line_words]
            line_glyphs = [glyphs for glyphs in line_glyphs if glyphs]
            for index, (word, glyphs) in enumerate(
                (pair for locus in line_loci
                 for word in words_of(locus.text, "split")
                 for pair in [(word, glyphs_of(word))])
            ):
                if not glyphs:
                    continue
                events.append(Event(
                    page=page,
                    line=line_key,
                    index=index,
                    word=word,
                    target=glyphs[0],
                    previous_word_final=previous_word_final,
                    previous_line_final=previous_line_final,
                ))
                previous_word_final = glyphs[-1]
            if line_glyphs:
                previous_line_final = line_glyphs[-1][-1]
    return events


def _permute_line_context(events: Sequence[Event]) -> list[Event]:
    """Deterministically break alignment between events and previous-line context."""
    if len(events) < 2:
        return list(events)
    order = sorted(range(len(events)), key=lambda i: sha256(
        f"voynich-context-null|{events[i].page}|{events[i].line}|{events[i].index}|{i}".encode()
    ).hexdigest())
    values = [events[i].previous_line_final for i in order]
    shifted = values[1:] + values[:1]
    replacement = [e.previous_line_final for e in events]
    for position, event_index in enumerate(order):
        replacement[event_index] = shifted[position]
    return [Event(e.page, e.line, e.index, e.word, e.target,
                  e.previous_word_final, replacement[i])
            for i, e in enumerate(events)]


class ContextOnsetModel:
    """Smoothed unigram -> previous-word Markov -> joint two-context model."""
    def __init__(self, alpha: float = 1.0):
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        self.alpha = alpha
        self.vocab: set[str] = set()
        self.global_counts: Counter[str] = Counter()
        self.markov: Counter[tuple[str, str]] = Counter()
        self.markov_totals: Counter[str] = Counter()
        self.joint: Counter[tuple[str, str, str]] = Counter()
        self.joint_totals: Counter[tuple[str, str]] = Counter()

    def fit(self, events: Sequence[Event]) -> "ContextOnsetModel":
        self.vocab = {e.target for e in events}
        self.vocab.add("<UNK>")
        for event in events:
            target = event.target if event.target in self.vocab else "<UNK>"
            self.global_counts[target] += 1
            self.markov[(event.previous_word_final, target)] += 1
            self.markov_totals[event.previous_word_final] += 1
            key = (event.previous_word_final, event.previous_line_final)
            self.joint[(key[0], key[1], target)] += 1
            self.joint_totals[key] += 1
        return self

    def _target(self, target: str) -> str:
        return target if target in self.vocab else "<UNK>"

    def p_unigram(self, target: str) -> float:
        y = self._target(target)
        total = sum(self.global_counts.values())
        k = len(self.vocab)
        return (self.global_counts[y] + self.alpha) / (total + self.alpha * k)

    def p_markov(self, prev_word: str, target: str) -> float:
        y = self._target(target)
        total = self.markov_totals[prev_word]
        return (self.markov[(prev_word, y)] + self.alpha * self.p_unigram(y)) / (total + self.alpha)

    def p_joint(self, prev_word: str, prev_line: str, target: str) -> float:
        y = self._target(target)
        key = (prev_word, prev_line)
        total = self.joint_totals[key]
        return (self.joint[(prev_word, prev_line, y)]
                + self.alpha * self.p_markov(prev_word, y)) / (total + self.alpha)


def score_model(model: ContextOnsetModel, events: Sequence[Event], mode: str) -> dict:
    losses: list[float] = []
    correct = 0
    for event in events:
        y = model._target(event.target)
        if mode == "unigram":
            probabilities = {g: model.p_unigram(g) for g in model.vocab}
            probability = model.p_unigram(y)
        elif mode == "markov":
            probabilities = {g: model.p_markov(event.previous_word_final, g)
                             for g in model.vocab}
            probability = model.p_markov(event.previous_word_final, y)
        elif mode == "joint":
            probabilities = {g: model.p_joint(event.previous_word_final,
                                              event.previous_line_final, g)
                             for g in model.vocab}
            probability = model.p_joint(event.previous_word_final,
                                        event.previous_line_final, y)
        else:
            raise ValueError(f"unknown mode: {mode}")
        losses.append(-math.log2(max(probability, 1e-15)))
        if max(probabilities, key=probabilities.get) == y:
            correct += 1
    n = len(events)
    mean_loss = sum(losses) / n if n else 0.0
    return {
        "events": n,
        "mean_log_loss_bits": mean_loss,
        "perplexity": 2 ** mean_loss if n else 0.0,
        "top1_accuracy": correct / n if n else 0.0,
    }


def run_context_probe(train_events: Sequence[Event],
                      holdout_events: Sequence[Event],
                      alpha: float = 1.0) -> dict:
    """Fit on train only; compare context levels and a shuffled-line null control."""
    model = ContextOnsetModel(alpha).fit(train_events)
    result = {
        "unigram": score_model(model, holdout_events, "unigram"),
        "previous_word_markov": score_model(model, holdout_events, "markov"),
        "previous_word_plus_previous_line": score_model(model, holdout_events, "joint"),
    }
    shuffled_train = _permute_line_context(train_events)
    shuffled_holdout = _permute_line_context(holdout_events)
    null_model = ContextOnsetModel(alpha).fit(shuffled_train)
    result["shuffled_previous_line_control"] = score_model(
        null_model, shuffled_holdout, "joint"
    )
    markov_loss = result["previous_word_markov"]["mean_log_loss_bits"]
    joint_loss = result["previous_word_plus_previous_line"]["mean_log_loss_bits"]
    null_loss = result["shuffled_previous_line_control"]["mean_log_loss_bits"]
    result["delta_bits_vs_markov"] = markov_loss - joint_loss
    result["delta_bits_vs_shuffled_line"] = null_loss - joint_loss
    result["interpretation_guardrail"] = (
        "This evaluates prediction of the first glyph of each word. A positive "
        "gain is evidence of contextual predictability, not proof of a shared "
        "source inventory or a permutation cipher."
    )
    return result
