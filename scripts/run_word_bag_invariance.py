"""Whole-folio holdout test of word-level glyph-multiset recurrence.

A within-word transposition preserves each token's glyph multiset. The primary
null redistributes glyphs among equal-length words WITHIN EACH LINE, preserving
local line inventories as well as word lengths. This is a necessary-condition
probe, not proof of a cipher or a decipherment.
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


def quantiles(values: list[float]) -> dict:
    ordered = sorted(values)
    return {
        "permutations": len(values),
        "mean": sum(values) / len(values),
        "q025": ordered[int(0.025 * (len(ordered) - 1))],
        "median": ordered[len(ordered) // 2],
        "q975": ordered[int(0.975 * (len(ordered) - 1))],
    }


def main() -> None:
    source = Path("data/ZL3b-n.txt")
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, _ = deterministic_folio_split(loci)
    train_set, holdout_set = set(train_pages), set(holdout_pages)

    train_lines = [
        words_of(locus.text, "split")
        for locus in loci if locus.page in train_set and words_of(locus.text, "split")
    ]
    holdout_lines = [
        words_of(locus.text, "split")
        for locus in loci if locus.page in holdout_set and words_of(locus.text, "split")
    ]
    train_words = [w for line in train_lines for w in line]
    holdout_words = [w for line in holdout_lines for w in line]

    train_exact = set(train_words)
    train_bags = {bag(w) for w in train_words}
    train_forms_by_bag: dict[tuple[str, ...], set[str]] = defaultdict(set)
    train_bag_counts = Counter()
    for word in train_words:
        b = bag(word)
        train_forms_by_bag[b].add(word)
        train_bag_counts[b] += 1

    exact_seen = [w in train_exact for w in holdout_words]
    bag_seen = [bag(w) in train_bags for w in holdout_words]
    exact_rate = sum(exact_seen) / len(holdout_words)
    observed_bag_rate = sum(bag_seen) / len(holdout_words)
    unseen_exact_n = sum(not x for x in exact_seen)
    novel_order_n = sum((not e) and b for e, b in zip(exact_seen, bag_seen))
    novel_order_rate_all = novel_order_n / len(holdout_words)
    novel_order_rate_unseen = novel_order_n / unseen_exact_n if unseen_exact_n else 0.0

    holdout_types = set(holdout_words)
    holdout_bag_types = {bag(w) for w in holdout_types}
    type_bag_rate = sum(b in train_bags for b in holdout_bag_types) / len(holdout_bag_types)
    matching_bag_forms = [
        len(train_forms_by_bag[bag(w)]) for w in holdout_words if bag(w) in train_bags
    ]
    variant_bags = sum(len(forms) > 1 for forms in train_forms_by_bag.values())

    # Global length-conditioned null, preserving the total glyph pool per length.
    by_length: dict[int, list[int]] = defaultdict(list)
    for i, word in enumerate(holdout_words):
        by_length[len(glyphs_of(word))].append(i)
    rng = random.Random(20270102)
    global_null = []
    for _ in range(2000):
        randomized = [bag(word) for word in holdout_words]
        for length, indices in by_length.items():
            pool = [g for i in indices for g in glyphs_of(holdout_words[i])]
            rng.shuffle(pool)
            cursor = 0
            for i in indices:
                randomized[i] = tuple(sorted(pool[cursor:cursor + length]))
                cursor += length
        global_null.append(sum(x in train_bags for x in randomized) / len(randomized))

    # Stronger local null: shuffle glyphs only among same-length words in the
    # same holdout line. This preserves every line's glyph inventory.
    local_groups = []
    permutable_slots = 0
    for line in holdout_lines:
        groups: dict[int, list[int]] = defaultdict(list)
        for i, word in enumerate(line):
            groups[len(glyphs_of(word))].append(i)
        local_groups.append(groups)
        permutable_slots += sum(len(ix) for ix in groups.values() if len(ix) > 1)

    local_null = []
    for _ in range(2000):
        randomized_lines = [[bag(w) for w in line] for line in holdout_lines]
        for line_index, line in enumerate(holdout_lines):
            for length, indices in local_groups[line_index].items():
                if len(indices) < 2:
                    continue
                pool = [g for i in indices for g in glyphs_of(line[i])]
                rng.shuffle(pool)
                cursor = 0
                for i in indices:
                    randomized_lines[line_index][i] = tuple(sorted(pool[cursor:cursor + length]))
                    cursor += length
        randomized_rate = sum(
            candidate in train_bags
            for line in randomized_lines for candidate in line
        ) / len(holdout_words)
        local_null.append(randomized_rate)

    local_sorted = sorted(local_null)
    local_ge = sum(x >= observed_bag_rate for x in local_null)
    global_sorted = sorted(global_null)
    global_ge = sum(x >= observed_bag_rate for x in global_null)

    # Targeted null for the genuinely novel-order subset: only holdout tokens
    # whose exact spelling is absent from train. Shuffle their glyphs among
    # equal-length unseen tokens within the same line.
    unseen_by_line = []
    unseen_total = 0
    unseen_permutable = 0
    for line in holdout_lines:
        unseen = [w for w in line if w not in train_exact]
        unseen_by_line.append(unseen)
        unseen_total += len(unseen)
        groups = defaultdict(list)
        for i, word in enumerate(unseen):
            groups[len(glyphs_of(word))].append(i)
        unseen_permutable += sum(len(ix) for ix in groups.values() if len(ix) > 1)
    novel_null = []
    for _ in range(2000):
        hits = 0
        total = 0
        for unseen in unseen_by_line:
            groups = defaultdict(list)
            for i, word in enumerate(unseen):
                groups[len(glyphs_of(word))].append(i)
            randomized_bags = [bag(w) for w in unseen]
            for length, indices in groups.items():
                if len(indices) < 2:
                    continue
                pool = [g for i in indices for g in glyphs_of(unseen[i])]
                rng.shuffle(pool)
                cursor = 0
                for i in indices:
                    randomized_bags[i] = tuple(sorted(pool[cursor:cursor + length]))
                    cursor += length
            hits += sum(candidate in train_bags for candidate in randomized_bags)
            total += len(unseen)
        novel_null.append(hits / total if total else 0.0)
    novel_observed = novel_order_rate_unseen
    novel_sorted = sorted(novel_null)
    novel_ge = sum(x >= novel_observed for x in novel_null)

    report = {
        "experiment": "word_glyph_multiset_recurrence_v2",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "split": "same deterministic whole-folio split as blind-reader-v1",
        "train_pages": len(train_pages),
        "holdout_pages": len(holdout_pages),
        "train_tokens": len(train_words),
        "holdout_tokens": len(holdout_words),
        "exact_word_recurrence_token_rate": exact_rate,
        "glyph_bag_recurrence_token_rate": observed_bag_rate,
        "bag_gain_over_exact_recurrence_pp": 100 * (observed_bag_rate - exact_rate),
        "novel_order_tokens": novel_order_n,
        "novel_order_rate_all_tokens": novel_order_rate_all,
        "novel_order_rate_among_exact_unseen": novel_order_rate_unseen,
        "novel_order_unseen_token_count": unseen_total,
        "novel_order_within_line_null": {
            "permutations": len(novel_null),
            "mean": sum(novel_null) / len(novel_null),
            "q025": novel_sorted[int(0.025 * (len(novel_sorted) - 1))],
            "median": novel_sorted[len(novel_sorted) // 2],
            "q975": novel_sorted[int(0.975 * (len(novel_sorted) - 1))],
            "empirical_upper_tail_p": (novel_ge + 1) / (len(novel_null) + 1),
            "unseen_tokens_in_permutable_groups": unseen_permutable,
        },
        "glyph_bag_recurrence_type_rate": type_bag_rate,
        "train_bag_variant_count": variant_bags,
        "matching_train_forms_per_holdout_token": {
            "median": sorted(matching_bag_forms)[len(matching_bag_forms) // 2],
            "p90": sorted(matching_bag_forms)[int(0.9 * (len(matching_bag_forms) - 1))],
        } if matching_bag_forms else None,
        "global_length_conditioned_null": {
            **quantiles(global_null),
            "empirical_upper_tail_p": (global_ge + 1) / (len(global_null) + 1),
        },
        "within_line_and_length_conditioned_null": {
            **quantiles(local_null),
            "empirical_upper_tail_p": (local_ge + 1) / (len(local_null) + 1),
            "holdout_words_in_permutable_groups": permutable_slots,
            "holdout_words_total": len(holdout_words),
        },
        "excluded_pages_present_in_corpus_but_not_split": sorted(
            {x.page for x in loci} & set(EXCLUDED_FOLIOS)
        ),
        "interpretation": (
            "Bag recurrence is a necessary invariant for a word-internal transposition "
            "cipher with recurring source words. The stronger null preserves line-level "
            "glyph inventories and lengths. Even a strong result cannot recover the "
            "plaintext order, identify the context rule, or prove this cipher generated "
            "the manuscript. Novel-order matches are the critical subset beyond exact "
            "word recurrence."
        ),
    }
    out = Path("results/word-bag-invariance")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
