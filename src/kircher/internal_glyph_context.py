"""Does previous-word context predict glyphs INSIDE the next word?

Targets are glyph positions 2+; each model conditions on the exact observed
prefix of the current word and its coarse position. The enhanced model also
conditions on the previous word's final glyph. Whole-page nested CV prevents
page leakage. Permutation controls shuffle previous-word labels among words
in the same line and same word-position bucket.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from hashlib import sha256
import math
import random
from typing import Sequence

from kircher.context_probe_cv import DEFAULT_ALPHAS, _five_fold_assignment, _inner_validation_pages
from voynich.ivtff import Locus, glyphs_of, words_of

EXCLUDED_FOLIOS = {"f83v", "f84v"}

@dataclass(frozen=True)
class InternalGlyphEvent:
    page: str
    line: str
    word_index: int
    position: int
    prefix: tuple[str, ...]
    target: str
    previous_final: str

@dataclass(frozen=True)
class WordContext:
    page: str
    line: str
    word_index: int
    previous_final: str
    position_bucket: int


def extract_internal_glyph_events(loci: Sequence[Locus]):
    pages: dict[str, list[Locus]] = defaultdict(list)
    for locus in loci:
        if locus.page not in EXCLUDED_FOLIOS:
            pages[locus.page].append(locus)
    events: list[InternalGlyphEvent] = []
    words: list[WordContext] = []
    for page, page_loci in pages.items():
        lines: dict[str, list[Locus]] = defaultdict(list)
        for locus in page_loci:
            lines[locus.line or locus.locus].append(locus)
        for line, line_loci in lines.items():
            seq: list[list[str]] = []
            for locus in line_loci:
                for word in words_of(locus.text, "split"):
                    gs = glyphs_of(word)
                    if gs:
                        seq.append(gs)
            previous_final = "<BOS>"
            for wi, gs in enumerate(seq):
                if wi > 0:
                    bucket = min(wi, 4)
                    words.append(WordContext(page, line, wi, previous_final, bucket))
                    for pos in range(1, len(gs)):
                        events.append(InternalGlyphEvent(
                            page, line, wi, min(pos, 4), tuple(gs[:pos]), gs[pos],
                            previous_final
                        ))
                previous_final = gs[-1]
    return events, words

class InternalGlyphModel:
    def __init__(self, alpha: float, use_context: bool):
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        self.alpha, self.use_context = alpha, use_context
        self.vocab: set[str] = set()
        self.global_counts: Counter[str] = Counter()
        self.pos_counts: Counter[tuple[int, str]] = Counter()
        self.pos_totals: Counter[int] = Counter()
        self.prefix_counts: Counter[tuple[int, tuple[str, ...], str]] = Counter()
        self.prefix_totals: Counter[tuple[int, tuple[str, ...]]] = Counter()
        self.ctx_counts: Counter[tuple[int, tuple[str, ...], str, str]] = Counter()
        self.ctx_totals: Counter[tuple[int, tuple[str, ...], str]] = Counter()

    def fit(self, events: Sequence[InternalGlyphEvent]):
        self.vocab = {e.target for e in events} | {"<UNK>"}
        for e in events:
            y = e.target
            self.global_counts[y] += 1
            self.pos_counts[(e.position, y)] += 1
            self.pos_totals[e.position] += 1
            pk = (e.position, e.prefix)
            self.prefix_counts[(e.position, e.prefix, y)] += 1
            self.prefix_totals[pk] += 1
            if self.use_context:
                ck = (e.position, e.prefix, e.previous_final)
                self.ctx_counts[(e.position, e.prefix, e.previous_final, y)] += 1
                self.ctx_totals[ck] += 1
        return self

    def _y(self, y):
        return y if y in self.vocab else "<UNK>"

    def p_global(self, y):
        y = self._y(y)
        return (self.global_counts[y] + self.alpha) / (
            sum(self.global_counts.values()) + self.alpha * len(self.vocab))

    def p_position(self, pos, y):
        y = self._y(y)
        return (self.pos_counts[(pos, y)] + self.alpha * self.p_global(y)) / (
            self.pos_totals[pos] + self.alpha)

    def p_prefix(self, pos, prefix, y):
        y = self._y(y)
        key = (pos, prefix)
        return (self.prefix_counts[(pos, prefix, y)] +
                self.alpha * self.p_position(pos, y)) / (
                self.prefix_totals[key] + self.alpha)

    def probability(self, e):
        base = self.p_prefix(e.position, e.prefix, e.target)
        if not self.use_context:
            return base
        key = (e.position, e.prefix, e.previous_final)
        y = self._y(e.target)
        return (self.ctx_counts[(key[0], key[1], key[2], y)] +
                self.alpha * base) / (self.ctx_totals[key] + self.alpha)

def _losses(model, events):
    return [-math.log2(max(model.probability(e), 1e-15)) for e in events]

def _mean(xs):
    return sum(xs) / len(xs) if xs else 0.0

def _tune(train, val, use_context, alphas):
    best = (float(alphas[0]), float("inf"))
    for alpha in alphas:
        m = InternalGlyphModel(float(alpha), use_context).fit(train)
        loss = _mean(_losses(m, val))
        if loss < best[1]:
            best = (float(alpha), loss)
    return best

def _permute_word_contexts(events, seed):
    # Shuffle one label per word, then apply it to all glyph positions in that word.
    word_keys = sorted({(e.page, e.line, e.word_index) for e in events})
    labels = {}
    groups = defaultdict(list)
    first = {}
    for e in events:
        k = (e.page, e.line, e.word_index)
        first.setdefault(k, e)
    for k in word_keys:
        e = first[k]
        groups[(e.page, e.line, min(e.word_index, 4))].append(k)
    for (page, line, bucket), keys in groups.items():
        vals = [first[k].previous_final for k in keys]
        local_seed = int(sha256(f"{seed}|{page}|{line}|{bucket}".encode()).hexdigest()[:16], 16)
        shuffled = vals[:]
        random.Random(local_seed).shuffle(shuffled)
        if len(shuffled) > 1 and len(set(shuffled)) > 1 and shuffled == vals:
            shuffled = vals[1:] + vals[:1]
        labels.update(zip(keys, shuffled))
    return [InternalGlyphEvent(e.page, e.line, e.word_index, e.position,
             e.prefix, e.target, labels[(e.page,e.line,e.word_index)]) for e in events]

def _bootstrap(page_losses, iterations=2000, seed=1701):
    pages = sorted(page_losses)
    if not pages:
        return [None, None]
    rng = random.Random(seed)
    vals = []
    for _ in range(iterations):
        sample = [rng.choice(pages) for _ in pages]
        n = gain = 0
        for p in sample:
            b, c = page_losses[p]
            n += len(b)
            gain += sum(b) - sum(c)
        if n:
            vals.append(gain / n)
    vals.sort()
    return [vals[int(.025*(len(vals)-1))], vals[int(.975*(len(vals)-1))]]

def run_internal_glyph_probe(loci: Sequence[Locus], n_folds=5, permutations=100,
                             alphas=DEFAULT_ALPHAS, bootstrap_iterations=2000):
    if permutations < 20:
        raise ValueError("Use at least 20 permutations")
    eligible = [x for x in loci if x.page not in EXCLUDED_FOLIOS]
    events, words = extract_internal_glyph_events(eligible)
    assignment = _five_fold_assignment(eligible, n_folds, "voynich-word-context-v1")
    page_losses = {}
    total_base = total_ctx = total_n = 0
    null_num = [0.0] * permutations
    null_den = [0] * permutations
    folds = []
    for fold in range(n_folds):
        train_pages = {p for p, f in assignment.items() if f != fold}
        test_pages = {p for p, f in assignment.items() if f == fold}
        train = [e for e in events if e.page in train_pages]
        test = [e for e in events if e.page in test_pages]
        inner_loci = [replace(x, illustration=x.illustration or "?",
                              currier=x.currier or "?")
                      for x in eligible if x.page in train_pages]
        fit_pages, val_pages = _inner_validation_pages(
            inner_loci, .20, f"internal-glyph-inner-{fold}")
        fit = [e for e in train if e.page in fit_pages]
        val = [e for e in train if e.page in val_pages]
        if not fit or not test:
            continue
        ab, _ = _tune(fit, val, False, alphas)
        ac, _ = _tune(fit, val, True, alphas)
        mb = InternalGlyphModel(ab, False).fit(train)
        mc = InternalGlyphModel(ac, True).fit(train)
        lb, lc = _losses(mb, test), _losses(mc, test)
        total_base += sum(lb); total_ctx += sum(lc); total_n += len(test)
        for e, b, c in zip(test, lb, lc):
            pair = page_losses.setdefault(e.page, [[], []])
            pair[0].append(b); pair[1].append(c)
        combined = train + test
        fold_null = []
        for rep in range(permutations):
            shuffled = _permute_word_contexts(combined, 830000 + fold*10000 + rep)
            pt = [e for e in shuffled if e.page in train_pages]
            px = [e for e in shuffled if e.page in test_pages]
            pf = [e for e in pt if e.page in fit_pages]
            pv = [e for e in pt if e.page in val_pages]
            ap, _ = _tune(pf, pv, True, alphas)
            mp = InternalGlyphModel(ap, True).fit(pt)
            pl = _losses(mp, px)
            gain = sum(lb) - sum(pl)
            null_num[rep] += gain; null_den[rep] += len(px)
            fold_null.append(gain / len(px))
        folds.append({"fold": fold, "train_events": len(train), "test_events": len(test),
                      "alpha_baseline": ab, "alpha_context": ac,
                      "gain_bits": (sum(lb)-sum(lc))/len(test),
                      "permutation_null_mean_gain_bits": _mean(fold_null)})
    observed = (total_base-total_ctx)/total_n if total_n else 0.0
    null = [null_num[i]/null_den[i] for i in range(permutations) if null_den[i]]
    null_sorted = sorted(null)
    mean_null = _mean(null)
    p = (sum(x >= observed for x in null)+1)/(len(null)+1) if null else None
    return {
        "experiment": "internal-glyph-prefix-plus-previous-word-v1",
        "method": "nested whole-page CV; predict every glyph from position 2 onward given exact current-word prefix and position; compare prefix-only with prefix plus previous-word-final; permute word-level context within line and word-position bucket",
        "counts": {"eligible_pages": len(assignment), "internal_glyph_events": len(events),
                   "out_of_fold_events": total_n, "out_of_fold_pages": len(page_losses),
                   "distinct_words_with_internal_events": len({(e.page,e.line,e.word_index) for e in events})},
        "observed_gain_bits_prefix_only_vs_plus_previous_word": observed,
        "page_cluster_bootstrap_95ci_bits": {"iterations": bootstrap_iterations,
                                               "ci95_bits": _bootstrap(page_losses, bootstrap_iterations)},
        "permutation_null": {"replicates": len(null), "mean_bits": mean_null,
                             "sd_bits": (sum((x-mean_null)**2 for x in null)/(len(null)-1))**.5 if len(null)>1 else 0.0,
                             "q025_bits": null_sorted[int(.025*(len(null_sorted)-1))] if null else None,
                             "median_bits": null_sorted[len(null_sorted)//2] if null else None,
                             "q975_bits": null_sorted[int(.975*(len(null_sorted)-1))] if null else None,
                             "empirical_one_sided_p": p},
        "folds": folds,
        "guardrails": [
            "Only whole pages are held out; all reported events are out-of-fold.",
            "The baseline conditions on the exact observed prefix of the current word and glyph position.",
            "The enhanced model additionally conditions on the previous word's final glyph.",
            "Permutation shuffles one context label per word within the same line and same coarse word-position bucket.",
            "This is a test of predictive dependence inside words, not a decipherment or proof of a permutation cipher."
        ]
    }
