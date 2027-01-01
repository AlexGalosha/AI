#!/usr/bin/env python3
"""H17: морфемный слой — стемминг по атласу и языковидность (02.01.2027).

Предсказания зарегистрированы ДО вычислений в docs/HYPOTHESES.md (H17).
"""
import sys, math
from collections import Counter, defaultdict
sys.path.insert(0, "src")

from kircher.config import EngineConfig
from kircher.search.scheduler import Scheduler
from voynich.ivtff import glyphs_of

try:
    import numpy as np
except ImportError:
    np = None

S = 12


def ms_grammar(lines):
    pair = defaultdict(Counter)
    head = Counter()
    for line in lines:
        prev = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            head[gs[0]] += 1
            if prev is not None:
                pair[prev][gs[0]] += 1
            prev = gs[-1]
    return pair, head


def letter_grammar(words):
    """Пары fin→head по буквам естественного языка (слова как токены)."""
    pair = defaultdict(Counter)
    head = Counter()
    for w in words:
        w = "".join(ch for ch in w.lower() if ch.isalpha())
        if not w:
            continue
        for i in range(len(w)):
            if i == 0:
                head[w[0]] += 1
            else:
                pair[w[i - 1]][w[i]] += 1
                head[w[i]] += 1
    return pair, head


def lift_matrix(pair, head, topn=8):
    tot = sum(head.values())
    ph = {g: c / tot for g, c in head.items()}
    fins = [f for f, _ in pair_total(pair).most_common(topn)]
    heads = [g for g, _ in head.most_common(topn)]
    M = [[0.0] * len(heads) for _ in fins]
    for i, f in enumerate(fins):
        n = sum(pair[f].values())
        for j, h in enumerate(heads):
            p = pair[f].get(h, 0) / n if n else 0
            M[i][j] = p / ph.get(h, 1e-9)
    return M, fins, heads


def pair_total(pair):
    return Counter({f: sum(c.values()) for f, c in pair.items()})


def eff_rank(M, energy=0.8):
    if np is None:
        return None
    sv = np.linalg.svd(np.array(M), compute_uv=False)
    e = (sv ** 2).sum()
    cum = 0.0
    r = 0
    for i, s in enumerate(sv):
        cum += s * s
        r = i + 1
        if cum / e >= energy:
            break
    return r


def reader_lift(pair, head, lines_glyphs_fn):
    """Средний log2-lift пары (по носителям с видимым fin)."""
    tot = sum(head.values())
    ph = {g: c / tot for g, c in head.items()}
    pt = {f: sum(c.values()) for f, c in pair.items()}
    bits, n = 0.0, 0
    return bits, n, pt, ph


def count_rules(pair, head, min_lift=2.0, min_sup=8):
    tot = sum(head.values())
    ph = {g: c / tot for g, c in head.items()}
    n_rules = 0
    for f, pcs in pair.items():
        n = sum(pcs.values())
        for h, c in pcs.items():
            if c >= min_sup and (c / n) / ph.get(h, 1e-9) >= min_lift:
                n_rules += 1
    return n_rules


def lang_mean_lift(pair, head, words):
    """Средний lift пары внутри языкового корпуса (по всем внутренним парам слов)."""
    tot = sum(head.values())
    ph = {g: c / tot for g, c in head.items()}
    pt = {f: sum(c.values()) for f, c in pair.items()}
    bits, n = 0.0, 0
    for w in words:
        w = "".join(ch for ch in w.lower() if ch.isalpha())
        if not w:
            continue
        for i in range(1, len(w)):
            f, h = w[i - 1], w[i]
            if f in pt and pt[f] > 30:
                bits += math.log2((pair[f].get(h, 0) / pt[f]) / ph.get(h, 1e-9))
                n += 1
    return bits / max(1, n)


def main():
    sched = Scheduler(EngineConfig())
    fit, hold = sched.ctx.fit_lines, sched.ctx.hold_lines
    seg = max(1, len(fit) // S)
    pair, head = ms_grammar(fit)
    tot = sum(head.values())
    ph = {g: c / tot for g, c in head.items()}
    pt = {f: sum(c.values()) for f, c in pair.items()}

    out = []
    out.append("# H17: морфемный слой — стемминг и языковидность (02.01.2027)\n")

    # --- П1: морфемность топ-5 правил ---
    rules = []
    for f, pcs in pair.items():
        n = pt[f]
        for h, c in pcs.items():
            if c >= 8 and (c / n) / ph.get(h, 1e-9) >= 2.0:
                rules.append((f, h, (c / n) / ph.get(h, 1e-9), c))
    rules.sort(key=lambda r: -(r[2] * math.log2(max(2, r[3]))))
    top5 = rules[:5]

    # слова-носители по окончанию
    carriers = defaultdict(Counter)  # fin -> Counter(стем)
    next_after = defaultdict(Counter)  # (стем) -> Counter(head) — только для нужных fin
    for line in fit:
        prev_w = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            if prev_w is not None:
                pgs = glyphs_of(prev_w)
                if pgs and pgs[-1] in {f for f, _, _, _ in top5}:
                    next_after[prev_w][gs[0]] += 1
            prev_w = w
    for w in fit and [w for line in fit for w in line]:
        gs = glyphs_of(w)
        if gs and gs[-1] in {f for f, _, _, _ in top5} and len(gs) >= 1:
            carriers[gs[-1]][w[:-1] if len(w) > 1 else w] += 1

    out.append("\n## П1. Морфемность: стем vs окончание (топ-5 правил)\n")
    gaps = []
    for f, h, lift, sup in top5:
        stem_list = [(st, c) for st, c in carriers[f].most_common(3) if sum(next_after[st].values()) >= 15]
        d_list = []
        for st, c in stem_list:
            na = sum(next_after[st].values())
            p_stem = next_after[st].get(h, 0) / na
            p_glob = pair[f].get(h, 0) / pt[f]
            if p_glob > 0:
                d_list.append(abs(math.log2(max(1e-4, p_stem / p_glob))))
        m = sum(d_list) / len(d_list) if d_list else None
        if m is not None:
            gaps.append(m)
            out.append(f"  {f}→{h}: стемы {[st for st, _ in stem_list]}, "
                       f"средн. |log2 разрыв| = {m:.2f} бит")
    g1 = sum(gaps) / len(gaps) if gaps else 9
    out.append(f"**Средний разрыв {g1:.2f} бит (<1: {'ВЫПОЛНЕН' if g1 < 1 else 'ОПРОВЕРГНУТ'})**")

    # --- П2: плотность носителей o vs сила o→k по секциям ---
    shares, lifts = [], []
    for k in range(S):
        chunk = fit[k * seg:(k + 1) * seg if k < S - 1 else None]
        words_k = [w for line in chunk for w in line if glyphs_of(w)]
        n_o = sum(1 for w in words_k if glyphs_of(w)[-1] == "o")
        shares.append(n_o / max(1, len(words_k)))
        hh = Counter(glyphs_of(w)[0] for w in words_k)
        th = sum(hh.values())
        po = Counter()
        den = 0
        prev = None
        for w in words_k:
            gs = glyphs_of(w)
            if prev is not None and prev == "o":
                den += 1
                po[gs[0]] += 1
            prev = gs[-1]
        pk_o = po.get("k", 0) / den if den else 0
        lifts.append(pk_o / (hh.get("k", 0) / th) if th else 0)
    rho = spearman(shares, lifts)
    out.append("\n## П2. Носитель модуляции: плотность o-слов vs lift o→k\n")
    out.append(f"  доли o по секциям: {[round(x, 3) for x in shares]}")
    out.append(f"  lift o→k по секциям: {[round(x, 2) for x in lifts]}")
    out.append(f"**Spearman ρ = {rho:+.3f} (порог ≥+0.5: {'ВЫПОЛНЕН' if rho >= 0.5 else 'ОПРОВЕРГНУТ'})**")

    # --- П3: языковидность ---
    out.append("\n## П3. Сравнение с естественными языками (буквы как глифы)\n")
    from kircher.hypotheses.generators import _source_words
    stats = {}
    for name, lang in (("MS (fit)", None), ("Латынь (UD)", "la"), ("Итальянский (UD)", "it")):
        if lang is None:
            pr, hd = pair, head
            words = None
        else:
            try:
                words = _source_words(sched.cfg.external_dir, lang, min_words=8000)
            except Exception as e:
                out.append(f"  {name}: недоступен ({e})")
                continue
            pr, hd = letter_grammar(words)
        rank = eff_rank(*lift_matrix(pr, hd)[:1])
        n_rules = count_rules(pr, hd)
        ml = 0.0
        if words is not None:
            ml = lang_mean_lift(pr, hd, words)
        else:
            ml = mean_ms_lift(fit, pair, ph, pt)
        stats[name] = (rank, n_rules, ml)
        out.append(f"  {name}: ранг матрицы {rank}, правил lift≥2/sup≥8: {n_rules}, "
                   f"средний lift пар {ml:+.3f} бит")
    r_ms, r_lat = stats.get("MS (fit)"), stats.get("Латынь (UD)")
    ok_a = r_ms and r_lat and r_lat[0] is not None and r_lat[0] <= 4 and \
        stats.get("Итальянский (UD)", (None,))[0] is not None and stats["Итальянский (UD)"][0] <= 4
    ok_b = r_ms and r_lat and r_lat[2] > 0 and stats.get("Итальянский (UD)", (0, 0, -1))[2] > 0
    ok_c = r_ms and r_lat and 0.33 <= r_ms[1] / max(1, r_lat[1]) <= 3.0
    out.append(f"  (а) ранг ≤4 у языков: {'да' if ok_a else 'нет'} | "
               f"(б) lift пар >0 у языков: {'да' if ok_b else 'нет'} | "
               f"(в) число правил MS/латынь = {r_ms[1]/max(1,r_lat[1]):.2f}: {'да' if ok_c else 'нет'}")
    out.append(f"**П3 {'ВЫПОЛНЕН' if (ok_a and ok_b) else 'ОПРОВЕРГНУТ'}**")

    out.append("\n## Вердикт H17\n")
    marks = [("П1", g1 < 1), ("П2", rho >= 0.5), ("П3", ok_a and ok_b)]
    out.append(" | ".join(f"{n} {'✅' if v else '❌'}" for n, v in marks))
    out.append(f"Выполнено {sum(1 for _, v in marks if v)}/3")

    report = "\n".join(out)
    with open("results/kircher/h17_morphemes.md", "w") as f:
        f.write(report + "\n")
    print(report)


def mean_ms_lift(fit, pair, ph, pt):
    bits, n = 0.0, 0
    for line in fit:
        prev = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            if prev is not None and prev in pt:
                bits += math.log2(max(1e-4, (pair[prev].get(gs[0], 0) / pt[prev]) / ph.get(gs[0], 1e-9)))
                n += 1
            prev = gs[-1]
    return bits / max(1, n)


def spearman(xs, ys):
    n = len(xs)

    def ranks(v):
        s = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[s[j + 1]] == v[s[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[s[k]] = avg
            i = j + 1
        return r

    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


if __name__ == "__main__":
    main()
