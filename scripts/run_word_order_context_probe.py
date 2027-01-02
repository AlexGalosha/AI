"""Does invariant glyph-bag context predict the observed order of a word?

Train/test split is by whole folio. The target is the observed ordered glyph
sequence, conditioned on its order-invariant glyph multiset. Context uses the
previous word's glyph bag and, as a conservative operational proxy for
"previous line", the previous line's final word bag. This tests contextual
order predictability; it is not a decryption.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from voynich.ivtff import glyphs_of, load_ivtff, words_of
from kircher.blind_reader import deterministic_folio_split


def bag(word: str) -> tuple[str, ...]:
    return tuple(sorted(glyphs_of(word)))


def bucket(position: int) -> str:
    return str(position) if position < 4 else "4+"


def extract_records(loci, pages: set[str]):
    records = []
    previous_page = None
    previous_line_last = None
    for locus in loci:
        if locus.page not in pages:
            continue
        if locus.page != previous_page:
            previous_page = locus.page
            previous_line_last = None
        words = words_of(locus.text, "split")
        if not words:
            continue
        previous_word = None
        line_id = f"{locus.page}:{locus.locus}"
        for i, word in enumerate(words):
            gs = tuple(glyphs_of(word))
            if not gs:
                continue
            records.append({
                "page": locus.page,
                "line": line_id,
                "position": bucket(i + 1),
                "bag": tuple(sorted(gs)),
                "form": gs,
                "prev_word": previous_word,
                "prev_line": previous_line_last,
            })
            previous_word = tuple(sorted(gs))
        previous_line_last = tuple(sorted(glyphs_of(words[-1]))) if words else None
    return records


def key_base(r):
    return (r["bag"], r["position"])


def key_prev(r):
    return (r["bag"], r["position"], r["prev_word"])


def key_both(r):
    return (r["bag"], r["position"], r["prev_word"], r["prev_line"])


def fit(records, key_fn):
    counts = defaultdict(Counter)
    for r in records:
        counts[key_fn(r)][r["form"]] += 1
    return counts


def predict(counts, key):
    c = counts.get(key)
    return c.most_common(1)[0][0] if c else None


def score(test, base_counts, context_counts, context_key, eligible_filter=None):
    eligible = [
        r for r in test
        if key_base(r) in base_counts
        and (eligible_filter is None or eligible_filter(r))
    ]
    covered = [r for r in eligible if context_key(r) in context_counts]
    if not covered:
        return {"eligible": len(eligible), "covered": 0, "coverage": 0.0,
                "base_accuracy": 0.0, "context_accuracy": 0.0, "gain": 0.0}
    base_acc = sum(predict(base_counts, key_base(r)) == r["form"] for r in covered) / len(covered)
    ctx_acc = sum(predict(context_counts, context_key(r)) == r["form"] for r in covered) / len(covered)
    return {
        "eligible": len(eligible),
        "covered": len(covered),
        "coverage": len(covered) / len(eligible) if eligible else 0.0,
        "base_accuracy": base_acc,
        "context_accuracy": ctx_acc,
        "gain": ctx_acc - base_acc,
    }


def shuffle_contexts(records, rng):
    copied = [dict(r) for r in records]
    groups = defaultdict(list)
    for i, r in enumerate(copied):
        if r["position"] != "1":
            groups[r["line"]].append(i)
    for indices in groups.values():
        values = [copied[i]["prev_word"] for i in indices]
        rng.shuffle(values)
        for i, value in zip(indices, values):
            copied[i]["prev_word"] = value
    return copied


def main():
    source = Path("data/ZL3b-n.txt")
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, _ = deterministic_folio_split(loci)
    train = extract_records(loci, set(train_pages))
    holdout = extract_records(loci, set(holdout_pages))

    base_counts = fit(train, key_base)
    prev_counts = fit(train, key_prev)
    both_counts = fit(train, key_both)
    train_forms_by_bag = defaultdict(set)
    for r in train:
        train_forms_by_bag[r["bag"]].add(r["form"])
    multiform_bags = {b for b, forms in train_forms_by_bag.items() if len(forms) > 1}
    multiform_filter = lambda r: r["bag"] in multiform_bags

    prev_score = score(holdout, base_counts, prev_counts, key_prev)
    both_score = score(holdout, base_counts, both_counts, key_both)
    prev_multiform_score = score(
        holdout, base_counts, prev_counts, key_prev, multiform_filter
    )
    both_multiform_score = score(
        holdout, base_counts, both_counts, key_both, multiform_filter
    )

    rng = random.Random(20270102)
    null_gains = []
    null_coverages = []
    null_multiform_gains = []
    null_multiform_coverages = []
    for _ in range(500):
        shuffled_train = shuffle_contexts(train, rng)
        shuffled_holdout = shuffle_contexts(holdout, rng)
        shuffled_counts = fit(shuffled_train, key_prev)
        result = score(shuffled_holdout, base_counts, shuffled_counts, key_prev)
        result_multi = score(
            shuffled_holdout, base_counts, shuffled_counts, key_prev, multiform_filter
        )
        null_gains.append(result["gain"])
        null_coverages.append(result["coverage"])
        null_multiform_gains.append(result_multi["gain"])
        null_multiform_coverages.append(result_multi["coverage"])
    null_sorted = sorted(null_gains)
    p = (sum(x >= prev_score["gain"] for x in null_gains) + 1) / (len(null_gains) + 1)
    multi_sorted = sorted(null_multiform_gains)
    multi_p = (
        sum(x >= prev_multiform_score["gain"] for x in null_multiform_gains) + 1
    ) / (len(null_multiform_gains) + 1)

    report = {
        "experiment": "word_order_context_prediction",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "train_pages": len(train_pages),
        "holdout_pages": len(holdout_pages),
        "train_tokens": len(train),
        "holdout_tokens": len(holdout),
        "target": "ordered glyph sequence, conditional on order-invariant glyph bag",
        "baseline": "glyph bag + current within-line word-position bucket",
        "training_bag_groups_with_multiple_orderings": len(multiform_bags),
        "previous_word_context": {
            **prev_score,
            "context": "previous word glyph bag",
            "within_line_shuffle_null": {
                "permutations": len(null_gains),
                "mean_gain": sum(null_gains) / len(null_gains),
                "q025": null_sorted[int(0.025 * (len(null_sorted) - 1))],
                "median": null_sorted[len(null_sorted) // 2],
                "q975": null_sorted[int(0.975 * (len(null_sorted) - 1))],
                "mean_coverage": sum(null_coverages) / len(null_coverages),
                "empirical_one_sided_p": p,
            },
        },
        "previous_word_context_on_multiform_bags_only": {
            **prev_multiform_score,
            "within_line_shuffle_null": {
                "permutations": len(null_multiform_gains),
                "mean_gain": sum(null_multiform_gains) / len(null_multiform_gains),
                "q025": multi_sorted[int(0.025 * (len(multi_sorted) - 1))],
                "median": multi_sorted[len(multi_sorted) // 2],
                "q975": multi_sorted[int(0.975 * (len(multi_sorted) - 1))],
                "mean_coverage": sum(null_multiform_coverages) / len(null_multiform_coverages),
                "empirical_one_sided_p": multi_p,
            },
        },
        "previous_word_plus_previous_line_context": {
            **both_score,
            "context": "previous word glyph bag + previous line final-word glyph bag",
            "note": "Previous-line context is represented by its final word's invariant glyph bag, not the full line.",
        },
        "previous_word_plus_previous_line_on_multiform_bags_only": {
            **both_multiform_score,
            "note": "Same restricted subset: bags with at least two distinct orderings in training.",
        },
        "interpretation": (
            "If context improves held-out prediction of order among words with the same "
            "glyph multiset, that is evidence of contextual ordering regularity. Natural "
            "language dependencies and transcription conventions can also create such "
            "regularity. This is not a plaintext recovery and does not establish a cipher."
        ),
    }
    out = Path("results/word-order-context")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
