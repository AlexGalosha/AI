"""Evaluate glyph-sequence Writer against held-out Voynich pages.

The Writer and Reader are fitted on training folios only. Synthetic output is
compared with held-out real text on surface statistics and Reader coverage.
This is a generator diagnostic, not a decipherment or semantic validation.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from voynich.ivtff import Locus, glyphs_of, load_ivtff, words_of
from kircher.blind_reader import BlindReader, deterministic_folio_split, evaluate
from kircher.writer import GlyphSequenceWriter


def grouped_lines(loci):
    groups = {}
    for locus in loci:
        key = (locus.page, locus.line or locus.locus)
        groups.setdefault(key, []).extend(words_of(locus.text, "split"))
    return [words for words in groups.values() if words]


def distribution(values):
    counts = Counter(values)
    total = sum(counts.values())
    return {str(k): v / total for k, v in counts.items()} if total else {}


def total_variation(a, b):
    keys = set(a) | set(b)
    return 0.5 * sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in keys)


def describe(words):
    glyph_sequences = [glyphs_of(w) for w in words]
    all_glyphs = [g for seq in glyph_sequences for g in seq]
    return {
        "tokens": len(words),
        "unique_types": len(set(words)),
        "type_token_ratio": len(set(words)) / len(words) if words else 0.0,
        "mean_glyphs_per_word": sum(map(len, glyph_sequences)) / len(glyph_sequences) if glyph_sequences else 0.0,
        "glyph_distribution": distribution(all_glyphs),
        "word_length_distribution": distribution(map(len, glyph_sequences)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/ZL3b-n.txt")
    parser.add_argument("--output", default="results/writer-glyph-v1")
    parser.add_argument("--seed", type=int, default=20270102)
    args = parser.parse_args()

    source = Path(args.input)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    loci = load_ivtff(source)
    train_pages, holdout_pages, _ = deterministic_folio_split(loci)
    train_set, holdout_set = set(train_pages), set(holdout_pages)
    train_loci = [x for x in loci if x.page in train_set]
    holdout_loci = [x for x in loci if x.page in holdout_set]

    train_lines = grouped_lines(train_loci)
    holdout_lines = grouped_lines(holdout_loci)
    train_words = [w for line in train_lines for w in line]
    holdout_words = [w for line in holdout_lines for w in line]
    train_vocab = set(train_words)

    writer = GlyphSequenceWriter().fit(train_loci)
    reader = BlindReader().fit(train_loci)
    rng = random.Random(args.seed)
    synthetic_loci = []
    synthetic_words = []
    for i in range(len(holdout_lines)):
        n_words = rng.choice([len(line) for line in train_lines])
        generated = writer.generate_line(n_words=n_words, seed=rng.randrange(2**32))
        synthetic_words.extend(generated.words)
        synthetic_loci.append(Locus(
            page="synthetic", locus=f"synthetic.{i+1}", line=str(i+1),
            raw=generated.text, text=generated.text, vars={},
        ))

    real_metrics = describe(holdout_words)
    synthetic_metrics = describe(synthetic_words)
    real_reader = evaluate(reader, holdout_loci)
    synthetic_reader = evaluate(reader, synthetic_loci)
    report = {
        "experiment": "writer-glyph-sequence-v1",
        "seed": args.seed,
        "split": {
            "method": "same deterministic whole-folio split as blind-reader-v1",
            "train_pages": len(train_pages),
            "holdout_pages": len(holdout_pages),
            "train_lines": len(train_lines),
            "holdout_lines": len(holdout_lines),
        },
        "writer": writer.manifest(),
        "reader_roundtrip": {
            "real_holdout": real_reader,
            "synthetic_writer_output": synthetic_reader,
            "coverage_difference_synthetic_minus_real": synthetic_reader["coverage"] - real_reader["coverage"],
            "warning": "Reader coverage is not semantic accuracy. Reader and Writer share training data, so this is a pipeline/surface-form diagnostic, not independent validation.",
        },
        "surface_statistics": {
            "real_holdout": {k: v for k, v in real_metrics.items() if k not in ("glyph_distribution", "word_length_distribution")},
            "synthetic": {k: v for k, v in synthetic_metrics.items() if k not in ("glyph_distribution", "word_length_distribution")},
            "total_variation_glyph_distribution": total_variation(real_metrics["glyph_distribution"], synthetic_metrics["glyph_distribution"]),
            "total_variation_word_length_distribution": total_variation(real_metrics["word_length_distribution"], synthetic_metrics["word_length_distribution"]),
            "synthetic_token_novelty_rate_vs_train": sum(w not in train_vocab for w in synthetic_words) / len(synthetic_words) if synthetic_words else 0.0,
        },
        "interpretation": [
            "The generator samples glyph transitions learned from training folios and can create word forms absent from the training vocabulary.",
            "Surface-statistic similarity is not evidence that generated strings are valid Voynich language.",
            "Reader coverage on synthetic strings is not translation accuracy and is not an independent test because both models share training folios.",
        ],
    }
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (output / "synthetic_sample.txt").open("w", encoding="utf-8") as f:
        for locus in synthetic_loci[:20]:
            f.write(locus.text + "\n")
    print(json.dumps({
        "report": str(output / "report.json"),
        "real_holdout_reader_coverage": real_reader["coverage"],
        "synthetic_reader_coverage": synthetic_reader["coverage"],
        "synthetic_novelty_rate": report["surface_statistics"]["synthetic_token_novelty_rate_vs_train"],
        "glyph_tv": report["surface_statistics"]["total_variation_glyph_distribution"],
        "word_length_tv": report["surface_statistics"]["total_variation_word_length_distribution"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
