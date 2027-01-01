#!/usr/bin/env python3
"""H15: атлас правил грамматики fin→head (01.01.2027).

Предсказания зарегистрированы ДО вычислений в docs/HYPOTHESES.md (H15).
Правила: fit-lift ≥2.0, поддержка ≥8 пар. Выживание: hold-lift ≥1.2.
"""
import sys, math
from collections import Counter, defaultdict
sys.path.insert(0, "src")

from kircher.config import EngineConfig
from kircher.search.scheduler import Scheduler
from voynich.ivtff import glyphs_of

S = 12
MIN_LIFT = 2.0
MIN_SUP = 8


def main():
    sched = Scheduler(EngineConfig())
    fit, hold = sched.ctx.fit_lines, sched.ctx.hold_lines
    seg = max(1, len(fit) // S)

    # --- fit ---
    pair = defaultdict(Counter)
    head_fit = Counter()
    sec_pair = [defaultdict(Counter) for _ in range(S)]
    sec_head = [Counter() for _ in range(S)]
    for si, line in enumerate(fit):
        k = min(S - 1, si // seg)
        prev = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            head, fin = gs[0], gs[-1]
            head_fit[head] += 1
            sec_head[k][head] += 1
            if prev is not None:
                pair[prev][head] += 1
                sec_pair[k][prev][head] += 1
            prev = fin
    p_head_fit = {g: c / sum(head_fit.values()) for g, c in head_fit.items()}
    fit_pair_tot = {f: sum(c.values()) for f, c in pair.items()}

    # --- правила атласа ---
    rules = []  # (fin, head, fit_lift, sup, sec_lifts)
    for f, pcs in pair.items():
        n = fit_pair_tot[f]
        for h, c in pcs.items():
            lift = (c / n) / p_head_fit.get(h, 1e-9)
            if lift >= MIN_LIFT and c >= MIN_SUP:
                sec_lifts = []
                for k in range(S):
                    nk = sum(sec_pair[k][f].values())
                    hk = sum(sec_head[k].values())
                    pk = (sec_pair[k][f][h] / nk) if nk else None
                    ph = (sec_head[k][h] / hk) if hk else 1e-9
                    sec_lifts.append(pk / ph if pk else None)
                rules.append((f, h, lift, c, sec_lifts))
    rules.sort(key=lambda r: -(r[2] * math.log2(max(2, r[3]))))

    # --- hold ---
    pair_h = defaultdict(Counter)
    head_hold = Counter()
    thirds_pair = [defaultdict(Counter) for _ in range(3)]
    thirds_head = [Counter() for _ in range(3)]
    hold_tok = sum(len(l) for l in hold)
    tlen = max(1, hold_tok // 3)
    tok_i = 0
    for line in hold:
        prev = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            head, fin = gs[0], gs[-1]
            k3 = min(2, tok_i // tlen)
            head_hold[head] += 1
            thirds_head[k3][head] += 1
            if prev is not None:
                pair_h[prev][head] += 1
                thirds_pair[k3][prev][head] += 1
            prev = fin
            tok_i += 1
    p_head_hold = {g: c / sum(head_hold.values()) for g, c in head_hold.items()}
    pair_h_tot = {f: sum(c.values()) for f, c in pair_h.items()}

    def hold_lift(f, h):
        n = pair_h_tot.get(f)
        if not n:
            return None
        ph = pair_h[f].get(h)
        if not ph:
            return None
        return (ph / n) / p_head_hold.get(h, 1e-9)

    # П1: доля выживших
    surv = 0
    hold_l = []
    for f, h, fl, sup, _ in rules:
        hl = hold_lift(f, h)
        hold_l.append(hl)
        if hl is not None and hl >= 1.2:
            surv += 1
    share = surv / max(1, len(rules))

    # П2: топ-5 по силе
    top5 = rules[:5]
    p2 = sum(1 for f, h, fl, sup, _ in top5
             if (hold_lift(f, h) or 0) >= 1.5)

    # П3: модуляция o→k по третям hold
    lifts3 = []
    for k in range(3):
        n = sum(thirds_pair[k]["o"].values())
        ph = thirds_head[k].get("k", 0) / max(1, sum(thirds_head[k].values()))
        pk = thirds_pair[k]["o"].get("k", 0) / n if n else 0
        lifts3.append(pk / ph if ph else 0.0)
    p3 = sum(1 for x in lifts3 if x >= 1.2) >= 2

    # --- отчёт ---
    out = []
    out.append("# H15: атлас правил грамматики fin→head (01.01.2027)\n")
    out.append(f"Правил атласа (fit-lift≥{MIN_LIFT}, sup≥{MIN_SUP}): {len(rules)}; "
               f"выживших на hold (lift≥1.2): {surv}\n")
    out.append("\n## П1. Выживание правил на hold\n")
    out.append(f"**Доля выживших: {share:.1%}** (порог ≥50%: {'ВЫПОЛНЕН' if share >= 0.5 else 'ОПРОВЕРГНУТ'})")

    out.append("\n## П2. Топ-5 правил по силе\n")
    for f, h, fl, sup, secs in top5:
        hl = hold_lift(f, h)
        sec_str = ", ".join("—" if v is None else f"{v:.1f}" for v in secs)
        out.append(f"  {f}→{h}: fit-lift {fl:.2f} (sup {sup}), hold-lift "
                   f"{'—' if hl is None else f'{hl:.2f}'} | секции fit: [{sec_str}]")
    out.append(f"**Сохраняют hold-lift ≥1.5: {p2}/5** (порог ≥3: {'ВЫПОЛНЕН' if p2 >= 3 else 'ОПРОВЕРГНУТ'})")

    out.append("\n## П3. Модуляция o→k по третям hold\n")
    out.append("  lift по третям hold: " + ", ".join(f"{x:.2f}" for x in lifts3))
    out.append(f"**≥1.2 в ≥2/3 третей: {'ВЫПОЛНЕН' if p3 else 'ОПРОВЕРГНУТ'}**")

    out.append("\n## Атлас (топ-15 правил, носитель чтения)\n")
    out.append("| правило | fit-lift | sup | hold-lift | секции fit (min–max) |")
    out.append("|---|---:|---:|---:|---|")
    for f, h, fl, sup, secs in rules[:15]:
        hl = hold_lift(f, h)
        valid = [v for v in secs if v is not None]
        rng = f"{min(valid):.1f}–{max(valid):.1f}" if valid else "—"
        out.append(f"| {f}→{h} | {fl:.2f} | {sup} | {'—' if hl is None else f'{hl:.2f}'} | {rng} |")

    out.append("\n## Вердикт H15\n")
    n_ok = sum([share >= 0.5, p2 >= 3, p3])
    out.append(f"П1 {'✅' if share >= 0.5 else '❌'} | П2 {'✅' if p2 >= 3 else '❌'} | "
               f"П3 {'✅' if p3 else '❌'} — выполнено {n_ok}/3")
    out.append(f"Грамматика = система документных правил: {n_ok >= 2}")

    report = "\n".join(out)
    with open("results/kircher/h15_atlas.md", "w") as f:
        f.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
