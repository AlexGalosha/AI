"""Whole-folio holdout test of word-level glyph-multiset recurrence.

A within-word transposition preserves each token's glyph multiset. This probe
tests whether holdout bags recur in train more often than a length-conditioned
random redistribution of glyphs. It is a necessary-condition probe, not proof
of a cipher or a decipherment.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from voynich.ivtff import glyphs_of, load_ivtff, words_of
from kircher.blind_reader import EXCLUDED_FOLIOS, deterministic_folio_split


def bag(word: str) -> tuple[str, ...]:
    return tuple(sorted(glyphs_of(word)))


def token_rate(words: list[str], vocab: set[tuple[str, ...]]) -> float:
    return sum(bag(word) in vocab for word in words) / len(words) if words else 0.0


def main() -> None:
    source = Path("data/ZL3b-n.txt")
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, _ = deterministic_folio_split(loci)
    train_set, holdout_set = set(train_pages), set(holdout_pages)

    train_words = [w for locus in loci if locus.page in train_set
                   for w in words_of(locus.text, "split")]
    holdout_words = [w for locus in loci if locus.page in holdout_set
                     for w in words_of(locus.text, "split")]
    train_exact = set(train_words)
    train_bags = {bag(w) for w in train_words}

    exact_rate = sum(w in train_exact for w in holdout_words) / len(holdout_words)
    observed_bag_rate = token_rate(holdout_words, train_bags)
    train_bag_counts = Counter(bag(w) for w in train_words)
    bag_candidate_counts = [train_bag_counts[bag(w)] for w in holdout_words]
    holdout_bag_types = {bag(w) for w in holdout_words}
    type_bag_rate = sum(b in train_bags for b in holdout_bag_types) / len(holdout_bag_types)

    # Null: preserve each holdout word length and the glyph frequency pool
    # within each length, but randomize which glyphs co-occur in a word.
    by_length: dict[int, list[int]] = defaultdict(list)
    for i, word in enumerate(holdout_words):
        by_length[len(glyphs_of(word))].append(i)
    rng = random.Random(20270102)
    null_rates = []
    for _ in range(500):
        randomized = [bag(word) for word in holdout_words]
        for length, indices in by_length.items():
            pool = [g for i in indices for g in glyphs_of(holdout_words[i])]
            rng.shuffle(pool)
            cursor = 0
            for i in indices:
                n = length
                randomized[i] = tuple(sorted(pool[cursor:cursor + n]))
                cursor += n
        null_rates.append(
            sum(tuple(word) in train_bags for word in randomized) / len(randomized)
        )

    null_sorted = sorted(null_rates)
    ge = sum(x >= observed_bag_rate for x in null_rates)
    report = {
        "experiment": "word_glyph_multiset_recurrence",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "split": "same deterministic whole-folio split as blind-reader-v1",
        "train_pages": len(train_pages),
        "holdout_pages": len(holdout_pages),
        "train_tokens": len(train_words),
        "holdout_tokens": len(holdout_words),
        "exact_word_recurrence_token_rate": exact_rate,
        "glyph_bag_recurrence_token_rate": observed_bag_rate,
        "glyph_bag_recurrence_type_rate": type_bag_rate,
        "bag_candidate_count_median": sorted(bag_candidate_counts)[len(bag_candidate_counts) // 2],
        "bag_candidate_count_p90": sorted(bag_candidate_counts)[int(0.9 * (len(bag_candidate_counts) - 1))],
        "length_conditioned_random_null": {
            "permutations": len(null_rates),
            "mean": sum(null_rates) / len(null_rates),
            "q025": null_sorted[int(0.025 * (len(null_sorted) - 1))],
            "median": null_sorted[len(null_sorted) // 2],
            "q975": null_sorted[int(0.975 * (len(null_sorted) - 1))],
            "empirical_upper_tail_p": (ge + 1) / (len(null_rates) + 1),
        },
        "excluded_pages_present": sorted({x.page for x in loci} & set(EXCLUDED_FOLIOS)),
        "interpretation": (
            "Bag recurrence tests a necessary invariant of within-word transposition "
            "under a shared recurring lexicon. It cannot identify plaintext order, "
            "the context rule, or prove that this cipher generated the manuscript."
        ),
    }
    out = Path("results/word-bag-invariance")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
