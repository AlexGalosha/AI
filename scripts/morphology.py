#!/usr/bin/env python3
"""H13: морфемная сегментация через матрицу tail→head (01.01.2027).

Предсказания зарегистрированы ДО вычислений в docs/HYPOTHESES.md (H13).
Все числа считаются по fit-половине ZL3b-n (официальный сплит движка).
"""
import sys, json, math
from collections import Counter, defaultdict
sys.path.insert(0, "src")

from kircher.config import EngineConfig
from kircher.search.scheduler import Scheduler
from voynich.ivtff import glyphs_of


def main():
    sched = Scheduler(EngineConfig())
    fit = sched.ctx.fit_lines
    S = 6  # секции для проверки устойчивости (как в H13)
    seg = max(1, len(fit) // S)

    words_total = 0
    fin = Counter()
    start = Counter()
    pair = defaultdict(Counter)          # fin -> Counter(start)
    sec_types = [set() for _ in range(S)]
    sec_fin = [Counter() for _ in range(S)]
    sec_pair = [defaultdict(Counter) for _ in range(S)]

    for si, line in enumerate(fit):
        k = min(S - 1, si // seg)
        tail = None
        for w in line:
            gs = glyphs_of(w)
            if not gs:
                continue
            words_total += 1
            f0, s0 = gs[-1], gs[0]
            fin[f0] += 1
            start[s0] += 1
            if tail is not None:
                pair[tail][s0] += 1
                sec_pair[k][tail][s0] += 1
            sec_types[k].add(w)
            sec_fin[k][f0] += 1
            tail = f0

    out = []
    out.append("# H13: морфемная сегментация tail→head (01.01.2027, fit-половина ZL3b-n)\n")
    out.append(f"Токенов: {words_total}, секций: {S}\n")

    # П1: покрытие топ-5 окончаний
    tot_fin = sum(fin.values())
    top5 = fin.most_common(5)
    cov5 = sum(c for _, c in top5) / tot_fin
    out.append(f"\n## П1. Покрытие окончаний\n")
    out.append(f"Топ-5 финальных глифов: {[(g, f'{c/tot_fin:.1%}') for g, c in top5]}")
    out.append(f"**Покрытие топ-5: {cov5:.1%}** (порог ≥60%: {'ВЫПОЛНЕН' if cov5 >= 0.60 else 'ОПРОВЕРГНУТ'})")

    # П2: концентрация переходов (max lift)
    tot_start = sum(start.values())
    p_start = {g: c / tot_start for g, c in start.items()}
    out.append(f"\n## П2. Концентрация переходов у грамматических окончаний\n")
    lifts = []
    for g, c in top5:
        pcs = pair.get(g)
        if not pcs:
            continue
        n = sum(pcs.values())
        best_g, best_l = None, 0.0
        for sg, cc in pcs.most_common(6):
            L = math.log2((cc / n) / p_start.get(sg, 1e-9))
            if L > best_l:
                best_g, best_l = sg, L
        lifts.append(best_l)
        top3 = ", ".join(f"{sg}:{(cc/n)/p_start.get(sg,1e-9):.2f}" for sg, cc in pcs.most_common(3))
        out.append(f"  окончание «{g}» (n={n}): топ-переходы {top3}; max lift {best_l:.2f}")
    ml = sum(lifts) / len(lifts)
    out.append(f"**Средний max-lift топ-5: {ml:.2f}** (порог ≥2: {'ВЫПОЛНЕН' if ml >= 2 else 'ОПРОВЕРГНУТ'})")

    # П3: секционная устойчивость морфологии vs лексики
    out.append(f"\n## П3. Устойчивость морфологии между секциями\n")
    kls = []
    for g, _ in top5:
        n1 = sum(sec_pair[0][g].values()) or 1
        n2 = sum(sec_pair[S - 1][g].values()) or 1
        d1 = {k: v / n1 for k, v in sec_pair[0][g].items()}
        d2 = {k: v / n2 for k, v in sec_pair[S - 1][g].items()}
        kl = sum(d1[k] * math.log2(d1[k] / d2.get(k, 1e-9)) for k in d1 if d1[k] > 0)
        kls.append(kl)
        out.append(f"  «{g}»: KL(P(нач|ок) сек0 || сек{S-1}) = {kl:.3f} бит")
    km = sum(kls) / len(kls)
    # лексическое перекрытие
    inter = len(sec_types[0] & sec_types[S - 1])
    union = len(sec_types[0] | sec_types[S - 1])
    jacc = inter / union if union else 0
    out.append(f"  Перекрытие типов секций 0 и {S-1} (Жаккар): {jacc:.3f}")
    ok3 = km < 0.7 and jacc < 0.5
    out.append(f"**Средний KL {km:.3f} (<0.7), Жаккар {jacc:.3f} (<0.5): {'ВЫПОЛНЕН' if ok3 else 'ОПРОВЕРГНУТ'}**")

    # П4: блоковая структура — SVD-ранг матрицы окончание×начало (топ-8×топ-8)
    out.append(f"\n## П4. Блоковая структура (морфемные классы)\n")
    G8 = [g for g, _ in fin.most_common(8)]
    T8 = [g for g, _ in start.most_common(8)]
    M = [[0.0] * len(T8) for _ in G8]
    for i, gf in enumerate(G8):
        pcs = pair.get(gf)
        if not pcs:
            continue
        n = sum(pcs.values())
        for j, st in enumerate(T8):
            M[i][j] = (pcs.get(st, 0) / n) / p_start.get(st, 1e-9)
    # степенной SVD через numpy если есть, иначе ручной
    try:
        import numpy as np
        A = np.array(M)
        u, sv, vt = np.linalg.svd(A)
        energy = (sv ** 2).sum()
        cum = 0.0
        rank = 0
        for i, s in enumerate(sv):
            cum += s * s
            rank = i + 1
            if cum / energy >= 0.8:
                break
        out.append(f"  Сингулярные числа: {[round(float(s), 2) for s in sv]}")
        out.append(f"  **Эффективный ранг (80% энергии): {rank}** (порог ≤4: {'ВЫПОЛНЕН' if rank <= 4 else 'ОПРОВЕРГНУТ'})")
        # вклад классов: первые две компоненты
        out.append(f"  Главные строки (окончания, |v1|+|v2|): " +
                   ", ".join(f"{g}:{abs(float(u[i,0]))+abs(float(u[i,1])):.2f}" for i, g in enumerate(G8)))
    except ImportError:
        out.append("  numpy недоступен — ранг не вычислен (П4 неопределён)")
        rank = None

    # Вердикт
    out.append("\n## Вердикт H13\n")
    p1 = cov5 >= 0.60
    p2 = ml >= 2
    p3 = km < 0.7 and jacc < 0.5
    p4 = (rank is not None and rank <= 4)
    out.append(f"П1 {'✅' if p1 else '❌'} | П2 {'✅' if p2 else '❌'} | "
               f"П3 {'✅' if p3 else '❌'} | П4 {'✅' if p4 else ('—' if rank is None else '❌')}")
    n_ok = sum([p1, p2, p3]) + (0 if rank is None else int(p4))
    out.append(f"Выполнено {n_ok}/4. Морфемная грамматика подтверждена: {n_ok >= 3}")

    report = "\n".join(out)
    with open("results/kircher/morphology.md", "w") as f:
        f.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
