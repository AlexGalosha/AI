#!/usr/bin/env python3
"""H14: секционно-условные профили как предсказательная модель (01.01.2027).

Предсказания зарегистрированы ДО вычислений в docs/HYPOTHESES.md (H14).
Обучение: fit-половина (12 секций, как у двойника). Проверка: hold.
"""
import sys, math, json, random
from collections import Counter, defaultdict
sys.path.insert(0, "src")

from kircher.config import EngineConfig
from kircher.search.scheduler import Scheduler
from voynich.ivtff import glyphs_of

S = 12
BOOT = 1000


def main():
    sched = Scheduler(EngineConfig())
    fit, hold = sched.ctx.fit_lines, sched.ctx.hold_lines
    fit_tok = sum(len(l) for l in fit)
    total_tok = fit_tok + sum(len(l) for l in hold)
    seg = max(1, len(fit) // S)

    # --- обучение: секционные профили P(начало | окончание) ---
    sec_pair = [defaultdict(Counter) for _ in range(S)]
    glob_pair = defaultdict(Counter)
    unigram_head = Counter()
    # позиционные лифты o->k по секциям fit (для П2-тренда)
    sec_ok_num = [0] * S
    sec_ok_den = [0] * S

    for si, line in enumerate(fit):
        k = min(S - 1, si // seg)
        prev_fin = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            head, fin = gs[0], gs[-1]
            unigram_head[head] += 1
            if prev_fin is not None:
                sec_pair[k][prev_fin][head] += 1
                glob_pair[prev_fin][head] += 1
                if prev_fin == "o":
                    sec_ok_den[k] += 1
                    if head == "k":
                        sec_ok_num[k] += 1
            prev_fin = fin
    sec_tot = [sum(len(l) for l in fit[i * seg:(i + 1) * seg if i < S - 1 else None]) if i < S - 1
               else sum(len(l) for l in fit[(S - 1) * seg:]) for i in range(S)]
    # вес секции = доля токенов; head-униграммы секций
    sec_head = []
    for k in range(S):
        c = Counter()
        for line in fit[k * seg:(k + 1) * seg if k < S - 1 else None]:
            for w in line:
                gs = glyphs_of(w)
                if gs:
                    c[gs[0]] += 1
        sec_head.append(c)
    glob_head_n = sum(unigram_head.values())
    p_head = {g: c / glob_head_n for g, c in unigram_head.items()}
    glob_pair_tot = {f: sum(c.values()) for f, c in glob_pair.items()}

    def profile_at(x: float, fin: str) -> dict[str, float]:
        """Интерполяция секционных профилей по виртуальной позиции x (в секциях)."""
        s0 = max(0, min(S - 1, int(x)))
        s1 = max(0, min(S - 1, s0 + 1))
        f = min(1.0, max(0.0, x - int(x)))
        mix = Counter()
        for k, wgt in ((s0, 1.0 - f), (s1, f)):
            if wgt <= 0:
                continue
            pcs = sec_pair[k].get(fin)
            if not pcs:
                continue
            n = sum(pcs.values())
            for g, c in pcs.items():
                mix[g] += wgt * c / n
        tot = sum(mix.values())
        return {g: v / tot for g, v in mix.items()} if tot else None

    def global_profile(fin: str) -> dict[str, float] | None:
        pcs = glob_pair.get(fin)
        if not pcs:
            return None
        n = glob_pair_tot[fin]
        return {g: c / n for g, c in pcs.items()}

    # --- проверка на hold ---
    pairs = []  # (x_вирт, fin, head, наблюдаемое)
    fit_scale = total_tok / fit_tok  # x = abs_pos / fit_tok (как у двойника)
    a = fit_tok
    for line in hold:
        prev_fin = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            head, fin = gs[0], gs[-1]
            if prev_fin is not None:
                pairs.append((a / fit_tok * 0.5 * 2 / fit_scale * fit_scale, prev_fin, head))
                pairs[-1] = (a / fit_tok, prev_fin, head)
            prev_fin = fin
            a += 1

    out = []
    out.append("# H14: секционно-условные профили на hold (01.01.2027)\n")
    out.append(f"Пар в hold: {len(pairs)}, секций fit: {S}\n")

    d_ens, d_top1 = [], []
    ens_ll = glob_ll = flat_ll = 0.0
    ens_top1 = base_top1 = 0
    for x, fin, head in pairs:
        pe = profile_at(x, fin)
        pg = global_profile(fin)
        if pe and head in pe:
            d_ens.append(math.log2(pe[head]))
            ens_ll += math.log2(pe[head])
        else:
            d_ens.append(math.log2(p_head.get(head, 1e-9)))
            ens_ll += math.log2(p_head.get(head, 1e-9))
        if pg and head in pg:
            d_glob = math.log2(pg[head])
            glob_ll += d_glob
        else:
            d_glob = math.log2(p_head.get(head, 1e-9))
            glob_ll += d_glob
        flat_ll += math.log2(p_head.get(head, 1e-9))
        # top-1
        if pe:
            best = max(pe, key=pe.get)
            ens_top1 += (best == head)
        base_top1 += (head == max(p_head, key=p_head.get))
        d_top1.append(d_ens[-1] - d_glob)

    mean_delta = sum(d_top1) / len(d_top1)
    rng = random.Random(42)
    boots = []
    n = len(d_top1)
    for _ in range(BOOT):
        smp = [d_top1[rng.randrange(n)] for _ in range(n)]
        boots.append(sum(smp) / n)
    boots.sort()
    lo, hi = boots[int(0.025 * BOOT)], boots[int(0.975 * BOOT)]

    out.append("\n## П1. Ансамбль против глобального профиля (ΔLL, бит/пару)\n")
    out.append(f"  Ансамбль: {ens_ll/len(pairs):.4f} бит/пару | Глобальный: {glob_ll/len(pairs):.4f} | Униграмма: {flat_ll/len(pairs):.4f}")
    out.append(f"  **Медианный ΔLL {mean_delta:+.4f}, 95% CI [{lo:+.4f}, {hi:+.4f}]** "
               f"({'ВЫПОЛНЕН' if mean_delta > 0 and lo > 0 else 'ОПРОВЕРГНУТ'})")

    # П2: o->k на hold
    ok_num = ok_den = 0
    for x, fin, head in pairs:
        if fin == "o":
            ok_den += 1
            if head == "k":
                ok_num += 1
    p_k = p_head.get("k", 1e-9)
    lift_hold = (ok_num / ok_den) / p_k if ok_den else 0.0
    out.append("\n## П2. Правило o→k на hold\n")
    out.append(f"  fit-тренд по секциям: " + ", ".join(
        f"s{k}:{(sec_ok_num[k]/sec_ok_den[k])/(p_k or 1):.2f}" for k in range(S) if sec_ok_den[k] > 20))
    out.append(f"  hold: P(k|o) = {ok_num/max(1,ok_den):.3f} (n={ok_den}), глобальная P(k) = {p_k:.3f}")
    out.append(f"  **lift на hold: {lift_hold:.2f}** (порог ≥1.5: {'ВЫПОЛНЕН' if lift_hold >= 1.5 else 'ОПРОВЕРГНУТ'})")

    # П3: top-1 предсказание начала
    acc = ens_top1 / len(pairs)
    base = base_top1 / len(pairs)
    out.append("\n## П3. Top-1 предсказание начала следующего слова (hold)\n")
    out.append(f"  Модель: {acc:.1%} | Константа (глобальный топ): {base:.1%} | Прирост: {acc-base:+.1%} п.п.")
    out.append(f"  **Порог ≥+5 п.п.: {'ВЫПОЛНЕН' if acc - base >= 0.05 else 'ОПРОВЕРГНУТ'}**")

    out.append("\n## Вердикт H14\n")
    p1 = mean_delta > 0 and lo > 0
    p2 = lift_hold >= 1.5
    p3 = (acc - base) >= 0.05
    n_ok = sum([p1, p2, p3])
    out.append(f"П1 {'✅' if p1 else '❌'} | П2 {'✅' if p2 else '❌'} | П3 {'✅' if p3 else '❌'} — выполнено {n_ok}/3")
    out.append(f"Грамматика переносится как предсказательная модель: {n_ok >= 2}")

    report = "\n".join(out)
    with open("results/kircher/h14_profiles.md", "w") as f:
        f.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
