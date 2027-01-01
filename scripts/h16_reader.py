#!/usr/bin/env python3
"""H16: морсемный reader + согласование алфавита f1r (01.01.2027).

Предсказания зарегистрированы ДО вычислений в docs/HYPOTHESES.md (H16).
"""
import sys, math, json, random
from collections import Counter, defaultdict
sys.path.insert(0, "src")

from kircher.config import EngineConfig
from kircher.search.scheduler import Scheduler
from kircher.hypotheses.generators import WordShuffle, GlyphMarkov, SectionAdapter
from kircher.hypotheses.base import GenContext
from voynich.ivtff import glyphs_of


def grammar_of(lines):
    """fit-грамматика: P(head|fin), P(head)."""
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
    tot = sum(head.values())
    ph = {g: c / tot for g, c in head.items()}
    pt = {f: sum(c.values()) for f, c in pair.items()}
    return pair, ph, pt


def grammaticality(lines, pair, ph, pt):
    """Средний log2-lift пары под грамматикой; lift невидимого fin = 1."""
    bits = []
    for line in lines:
        prev = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            h = gs[0]
            if prev is not None and prev in pair:
                n = pt[prev]
                p_c = pair[prev].get(h, 0) / n
                bits.append(math.log2(p_c / ph[h]) if p_c > 0 else -6.0)
            else:
                bits.append(0.0)
            prev = gs[-1]
    return sum(bits) / len(bits)


def spearman(xs, ys):
    n = len(xs)
    rx = Counter(xs); ry = Counter(ys)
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


def main():
    sched = Scheduler(EngineConfig())
    fit, hold = sched.ctx.fit_lines, sched.ctx.hold_lines
    pair, ph, pt = grammar_of(fit)

    # --- образцы ---
    samples = {}
    samples["hold (реальная рукопись)"] = hold
    P_DOUBLE = {"tail_len": 1, "p_new": 0.221, "p_repeat": 0.0, "w_temp": 1.423,
                "p_rare": 0.293, "len_gain": 0.0, "p_topic": 0.0, "n_topics": 8,
                "p_phrase": 0.253, "bonus_k": 28.298, "drift_len": 0.0,
                "n_sections": 12, "comp_drift": 0.999, "line_reset": False,
                "len_pull": 1.1, "rep_avoid": 0.574, "p_glob": 0.352, "q_boost": 2.2}
    fam = SectionAdapter(P_DOUBLE)
    out = fam.generate(GenContext(**{**sched.ctx.__dict__, "seed": 101}))
    samples["section_adapter (двойник)"] = out
    ws = WordShuffle({})
    samples["WordShuffle (контроль)"] = ws.generate(sched.ctx)
    gm = GlyphMarkov({"k": 2, "cross_space": 0})
    samples["GlyphMarkov (контроль)"] = gm.generate(sched.ctx)

    out = []
    out.append("# H16: морсемный reader + алфавит f1r (01.01.2027)\n")
    out.append("Мера: средний log2-lift пары fin→head под fit-грамматикой (бит/пару)\n")
    vals = {}
    for name, lines in samples.items():
        g = grammaticality(lines, pair, ph, pt)
        vals[name] = g
        out.append(f"  {name}: {g:+.4f} бит/пару")
    contr = max(v for k, v in vals.items() if "контроль" in k)
    g_hold = vals["hold (реальная рукопись)"]
    g_dbl = vals["section_adapter (двойник)"]

    out.append("\n## П1. Мощность reader\n")
    out.append(f"hold {g_hold:+.4f} > max(контролов) {contr:+.4f} + 0.15: "
               f"{'ВЫПОЛНЕН' if g_hold > contr + 0.15 else 'ОПРОВЕРГНУТ'}")
    out.append("\n## П2. Двойник неотличим\n")
    out.append(f"|{g_dbl:.4f} − {g_hold:.4f}| = {abs(g_dbl-g_hold):.4f} (<0.1: "
               f"{'да' if abs(g_dbl-g_hold) < 0.1 else 'нет'}); double > контролов+0.15: "
               f"{'да' if g_dbl > contr + 0.15 else 'нет'} → "
               f"{'ВЫПОЛНЕН' if abs(g_dbl-g_hold) < 0.1 and g_dbl > contr + 0.15 else 'ОПРОВЕРГНУТ'}")

    # --- П3: алфавит f1r ---
    key = json.load(open("results/marginalia/f1r_key.json"))
    freq_table = key.get("frequency_matching", {}).get("pairs", [])
    pairs = [(r["letter"], r["eva"]) for r in freq_table
             if r.get("letter") and r.get("eva")]
    out.append(f"\n## П3. Алфавит f1r: позиционные роли ({len(pairs)} пар)\n")
    if pairs:
        # финальность глифов в рукописи
        gf_all = Counter(); gf_fin = Counter()
        for line in fit:
            for w in line:
                gs = glyphs_of(w)
                if not gs:
                    continue
                for i, g in enumerate(gs):
                    gf_all[g] += 1
                    if i == len(gs) - 1:
                        gf_fin[g] += 1
        # финальность букв в латинском корпусе
        from kircher.hypotheses.generators import _source_words
        words = _source_words(sched.cfg.external_dir, "la", min_words=5000)
        lt_all = Counter(); lt_fin = Counter()
        for w in words:
            for i, ch in enumerate(w):
                lt_all[ch] += 1
                if i == len(w) - 1:
                    lt_fin[ch] += 1
        xs, ys, used = [], [], []
        for letter, eva in pairs:
            if gf_all.get(eva) and lt_all.get(letter):
                xs.append(gf_fin[eva] / gf_all[eva])
                ys.append(lt_fin[letter] / lt_all[letter])
                used.append((letter, eva))
        if len(used) >= 6:
            rho = spearman(xs, ys)
            rng = random.Random(20261231)
            n = len(xs)
            boots = []
            for _ in range(3000):
                idx = [rng.randrange(n) for _ in range(n)]
                boots.append(spearman([xs[i] for i in idx], [ys[i] for i in idx]))
            boots.sort()
            lo, hi = boots[75], boots[2924]
            out.append(f"  пар: {len(used)}; ρ = {rho:+.3f}, 95% CI [{lo:+.3f}, {hi:+.3f}]")
            out.append(f"  (примеры: " + ", ".join(f"{L}↔`{e}`" for L, e in used[:6]) + ")")
            p3 = rho > 0 and lo > 0
            out.append(f"**П3 {'ВЫПОЛНЕН' if p3 else 'ОПРОВЕРГНУТ'}** (ρ>0, CI>0)")
        else:
            out.append(f"  недостаточно пар с частотами: {len(used)} — П3 неопределён")
            p3 = None
    else:
        out.append("  таблица пар не найдена в f1r_key.json — П3 неопределён")
        p3 = None

    out.append("\n## Вердикт H16\n")
    p1 = g_hold > contr + 0.15
    p2 = abs(g_dbl - g_hold) < 0.1 and g_dbl > contr + 0.15
    marks = [("П1", p1), ("П2", p2)] + ([("П3", p3)] if p3 is not None else [])
    out.append(" | ".join(f"{n} {'✅' if v else '❌'}" for n, v in marks))
    n_ok = sum(1 for _, v in marks if v)
    out.append(f"Выполнено {n_ok}/{len(marks)}. Reader — рабочий инструмент чтения: {p1 and p2}")

    report = "\n".join(out)
    with open("results/kircher/h16_reader.md", "w") as f:
        f.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
