"""Test exact-form context for within-word glyph ordering on held-out folios.

Unlike the bag-context probe, this preserves the exact EVA order of the previous
word and the complete previous line. It remains a predictability probe, not a
cipher solver or plaintext recovery.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from voynich.ivtff import glyphs_of, load_ivtff, words_of
from kircher.blind_reader import deterministic_folio_split


def bag(form):
    return tuple(sorted(form))


def bucket(position):
    return str(position) if position < 4 else "4+"


def extract(loci, pages):
    records = []
    previous_page = None
    previous_line_form = None
    for locus in loci:
        if locus.page not in pages:
            continue
        if locus.page != previous_page:
            previous_page = locus.page
            previous_line_form = None
        words = words_of(locus.text, "split")
        forms = [tuple(glyphs_of(w)) for w in words]
        forms = [f for f in forms if f]
        previous_word = None
        line_id = f"{locus.page}:{locus.locus}"
        for i, form in enumerate(forms):
            records.append({
                "page": locus.page,
                "line": line_id,
                "position": bucket(i + 1),
                "bag": bag(form),
                "form": form,
                "prev_word_exact": previous_word,
                "prev_line_exact": previous_line_form,
                "prev_line_last_exact": previous_line_form[-1] if previous_line_form else None,
            })
            previous_word = form
        previous_line_form = tuple(forms) if forms else previous_line_form
    return records


def base_key(r):
    return (r["bag"], r["position"])


def word_key(r):
    return (r["bag"], r["position"], r["prev_word_exact"])


def word_line_end_key(r):
    return (r["bag"], r["position"], r["prev_word_exact"], r["prev_line_last_exact"])


def word_full_line_key(r):
    return (r["bag"], r["position"], r["prev_word_exact"], r["prev_line_exact"])


def fit(records, key_fn):
    counts = defaultdict(Counter)
    for r in records:
        counts[key_fn(r)][r["form"]] += 1
    return counts


def top(counts, key):
    c = counts.get(key)
    return c.most_common(1)[0][0] if c else None


def score(test, base, context, context_key):
    eligible = [r for r in test if base_key(r) in base]
    covered = [r for r in eligible if context_key(r) in context]
    if not covered:
        return {"eligible": len(eligible), "covered": 0, "coverage": 0.0,
                "base_accuracy": None, "context_accuracy": None, "gain": None}
    b = sum(top(base, base_key(r)) == r["form"] for r in covered) / len(covered)
    c = sum(top(context, context_key(r)) == r["form"] for r in covered) / len(covered)
    return {"eligible": len(eligible), "covered": len(covered),
            "coverage": len(covered) / len(eligible) if eligible else 0.0,
            "base_accuracy": b, "context_accuracy": c, "gain": c - b}


def shuffle_prev_word(records, rng):
    out = [dict(r) for r in records]
    groups = defaultdict(list)
    for i, r in enumerate(out):
        if r["position"] != "1":
            groups[r["line"]].append(i)
    for ids in groups.values():
        vals = [out[i]["prev_word_exact"] for i in ids]
        rng.shuffle(vals)
        for i, val in zip(ids, vals):
            out[i]["prev_word_exact"] = val
    return out


def main():
    source = Path("data/ZL3b-n.txt")
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, _ = deterministic_folio_split(loci)
    train = extract(loci, set(train_pages))
    holdout = extract(loci, set(holdout_pages))
    base = fit(train, base_key)
    word = fit(train, word_key)
    word_line_end = fit(train, word_line_end_key)
    word_full_line = fit(train, word_full_line_key)

    observed = score(holdout, base, word, word_key)
    end_line = score(holdout, base, word_line_end, word_line_end_key)
    full_line = score(holdout, base, word_full_line, word_full_line_key)

    rng = random.Random(20270103)
    null = []
    null_cov = []
    for _ in range(500):
        shuffled_train = shuffle_prev_word(train, rng)
        shuffled_holdout = shuffle_prev_word(holdout, rng)
        shuffled_model = fit(shuffled_train, word_key)
        result = score(shuffled_holdout, base, shuffled_model, word_key)
        if result["gain"] is not None:
            null.append(result["gain"])
        null_cov.append(result["coverage"])
    ordered = sorted(null)
    p = ((sum(x >= observed["gain"] for x in null) + 1) / (len(null) + 1)
         if observed["gain"] is not None and null else None)

    report = {
        "experiment": "exact_form_word_order_context",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "train_pages": len(train_pages), "holdout_pages": len(holdout_pages),
        "train_tokens": len(train), "holdout_tokens": len(holdout),
        "target": "ordered glyph form conditional on invariant glyph bag",
        "previous_word_exact_form": {
            **observed,
            "context": "exact ordered glyph sequence of previous word",
            "within_line_shuffle_null": {
                "permutations": len(null),
                "mean_gain": sum(null) / len(null) if null else None,
                "q025": ordered[int(.025 * (len(ordered)-1))] if ordered else None,
                "median": ordered[len(ordered)//2] if ordered else None,
                "q975": ordered[int(.975 * (len(ordered)-1))] if ordered else None,
                "mean_coverage": sum(null_cov) / len(null_cov) if null_cov else None,
                "empirical_one_sided_p": p,
            },
        },
        "previous_word_exact_plus_previous_line_final_word_exact": {
            **end_line,
            "context": "exact previous word + exact final word of preceding line",
        },
        "previous_word_exact_plus_full_previous_line": {
            **full_line,
            "context": "exact previous word + complete ordered preceding line",
        },
        "interpretation": (
            "Higher held-out order prediction would indicate repeated exact-context "
            "regularity, not decipherment. Sparse coverage is a limitation; no key "
            "or plaintext is recovered."
        ),
    }
    out = Path("results/exact-form-word-order-context")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
