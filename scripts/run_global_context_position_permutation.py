"""Can a compact context state select a shared positional permutation?

This is a deliberately narrow operationalization of the user's hypothesis:
each word is a permutation of its sorted glyph bag; the positional permutation
depends on the final glyph of the previous word and the final glyph of the
previous line. A permutation is learned across different word bags on train
folios, then applied to held-out folios. This is not a plaintext decoder.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from voynich.ivtff import glyphs_of, load_ivtff, words_of
from kircher.blind_reader import deterministic_folio_split, EXCLUDED_FOLIOS

UNKNOWN = {"?", "*", "!", "'"}


def extract(loci, pages):
    rows = []
    prev_page = None
    prev_line_last = None
    for locus in loci:
        if locus.page not in pages:
            continue
        if locus.page != prev_page:
            prev_page = locus.page
            prev_line_last = None
        words = [tuple(g for g in glyphs_of(w) if g not in UNKNOWN)
                 for w in words_of(locus.text, "split")]
        words = [w for w in words if w]
        prev_word = None
        line_id = f"{locus.page}:{locus.locus}"
        for word in words:
            rows.append({
                "page": locus.page, "line": line_id,
                "bag": tuple(sorted(word)), "form": word,
                "prev_word_end": prev_word[-1] if prev_word else "^",
                "prev_line_end": prev_line_last[-1] if prev_line_last else "^",
            })
            prev_word = word
        if words:
            prev_line_last = words[-1]
    return rows


def context(row, mode):
    if mode == "none":
        return ()
    if mode == "previous_word":
        return (row["prev_word_end"],)
    return (row["prev_word_end"], row["prev_line_end"])


def unique_position_map(observations, length):
    """Return unique output-position -> sorted-bag-position bijection, else None."""
    candidates = []
    for out_pos in range(length):
        possible = {
            in_pos for in_pos in range(length)
            if all(row["form"][out_pos] == row["bag"][in_pos]
                   for row in observations)
        }
        candidates.append(possible)
    solutions = []

    def search(pos, used, assignment):
        if len(solutions) > 1:
            return
        if pos == length:
            solutions.append(tuple(assignment))
            return
        for source_pos in sorted(candidates[pos] - used):
            search(pos + 1, used | {source_pos}, assignment + [source_pos])

    search(0, set(), [])
    return solutions[0] if len(solutions) == 1 else None


def learn(rows, mode, min_support=4):
    groups = defaultdict(list)
    for row in rows:
        groups[(context(row, mode), len(row["form"]))].append(row)
    model = {}
    supports = []
    for key, observations in groups.items():
        if len(observations) < min_support:
            continue
        mapping = unique_position_map(observations, key[1])
        if mapping is not None:
            model[key] = mapping
            supports.append(len(observations))
    return model, supports


def evaluate(train, test, mode):
    model, supports = learn(train, mode)
    eligible = [r for r in test if len(r["form"]) > 1]
    covered = []
    for row in eligible:
        mapping = model.get((context(row, mode), len(row["form"])))
        if mapping is None:
            continue
        predicted = tuple(row["bag"][i] for i in mapping)
        covered.append(predicted == row["form"])
    return {
        "eligible_multiglyph_words": len(eligible),
        "covered": len(covered),
        "coverage": len(covered) / len(eligible) if eligible else None,
        "exact_order_accuracy": sum(covered) / len(covered) if covered else None,
        "learned_context_length_maps": len(model),
        "median_training_support": sorted(supports)[len(supports)//2] if supports else None,
    }


def main():
    source = Path("data/ZL3b-n.txt")
    raw = source.read_bytes()
    loci = load_ivtff(source)
    train_pages, holdout_pages, split_meta = deterministic_folio_split(loci)
    train = extract(loci, set(train_pages))
    holdout = extract(loci, set(holdout_pages))
    results = {mode: evaluate(train, holdout, mode)
               for mode in ("none", "previous_word", "previous_word_and_previous_line")}
    report = {
        "experiment": "global_context_position_permutation_holdout",
        "corpus_sha256": hashlib.sha256(raw).hexdigest(),
        "train_folios": len(train_pages), "holdout_folios": len(holdout_pages),
        "excluded_folios": sorted(EXCLUDED_FOLIOS),
        "train_words": len(train), "holdout_words": len(holdout),
        "canonical_order": "sorted EVA glyph multiset; a fixed position map is learned per context and word length",
        "context_state": "previous word final glyph; optionally previous line final word final glyph",
        "minimum_context_support": 4,
        "models": results,
        "interpretation_limits": [
            "This tests one compact positional-permutation family, not every possible context algorithm.",
            "Sorted glyph order is an explicit canonicalization assumption, not known plaintext.",
            "A successful result would show a reusable order rule, not identify the plaintext.",
            "Low coverage means the exact context state is too sparse to test reliably.",
        ],
    }
    out = Path("results/global-context-position-permutation/report.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
