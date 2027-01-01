#!/usr/bin/env python3
"""H18: маркеры Currier (v8.1 пользователя) на полном корпусе (02.01.2027).

Предсказания зарегистрированы ДО вычислений в docs/HYPOTHESES.md (H18).
Обучение гипотез: f1r/f3r/f4r/f26r пользователя; проверка: весь ZL3b.
"""
import sys, math
from collections import Counter, defaultdict
sys.path.insert(0, "src")

from voynich.ivtff import load_ivtff, words_of, glyphs_of

PATH = "data/raw/ZL3b-n.txt"


def main():
    loci = load_ivtff(PATH)
    # страница → (currier, строки слов)
    pages: dict[str, tuple[str, list[list[str]]]] = {}
    for loc in loci:
        if not loc.page or loc.currier not in ("A", "B"):
            continue
        w = words_of(loc.text, "split")
        if not w:
            continue
        cur, lines = pages.get(loc.page, (loc.currier, []))
        lines.append(w)
        pages[loc.page] = (cur, lines)

    lang_lines = {"A": [], "B": []}
    for cur, lines in pages.values():
        lang_lines[cur].extend(lines)

    n_pages = {k: sum(1 for cur, _ in pages.values() if cur == k) for k in ("A", "B")}
    n_tok = {k: sum(len(l) for l in lang_lines[k]) for k in ("A", "B")}

    out = []
    out.append("# H18: маркеры Currier на полном корпусе (02.01.2027)\n")
    out.append(f"Фолио: A {n_pages['A']}, B {n_pages['B']}; токенов: A {n_tok['A']}, B {n_tok['B']}\n")

    def suffix_share(lang, suf):
        c = sum(1 for l in lang_lines[lang] for w in l if w.endswith(suf))
        return c, c / max(1, n_tok[lang])

    def word_share(lang, *words):
        c = sum(1 for l in lang_lines[lang] for w in l if w in words)
        return c, c / max(1, n_tok[lang])

    # П1: -edy
    out.append("## П1. Окончание -edy (клейм: строгий B-маркер, пассивный глагол)\n")
    for lang in ("A", "B"):
        c, sh = suffix_share(lang, "edy")
        out.append(f"  {lang}: {c} токенов, {sh:.2%}")
    ca, sa = suffix_share("A", "edy")
    cb, sb = suffix_share("B", "edy")
    p1 = sa < 0.01 and sb >= 0.10
    out.append(f"**A {sa:.2%} (<1%) ∧ B {sb:.2%} (≥10%): {'ВЫПОЛНЕН' if p1 else 'ОПРОВЕРГНУТ'}**")

    # П2: chol/shol
    out.append("\n## П2. chol/shol (клейм: A-маркеры)\n")
    for lang in ("A", "B"):
        c, sh = word_share(lang, "chol", "shol")
        out.append(f"  {lang}: {c} токенов, {sh:.2%}")
    ca, sa = word_share("A", "chol", "shol")
    cb, sb = word_share("B", "chol", "shol")
    p2 = sb < 0.005 and sa >= 0.02
    out.append(f"**B {sb:.2%} (<0.5%) ∧ A {sa:.2%} (≥2%): {'ВЫПОЛНЕН' if p2 else 'ОПРОВЕРГНУТ'}**")

    # П3: qo-
    out.append("\n## П3. Начало qo- (клейм: тематический, есть в A вне f1r)\n")
    qo = {}
    for lang in ("A", "B"):
        c = sum(1 for l in lang_lines[lang] for w in l if w.startswith("qo"))
        qo[lang] = c / max(1, n_tok[lang])
        out.append(f"  {lang}: {c} токенов, {qo[lang]:.2%}")
    # f1r отдельно
    f1r = [w for pg, (cur, lines) in pages.items() if pg == "f1r" for l in lines for w in l]
    c_f1r = sum(1 for w in f1r if w.startswith("qo"))
    out.append(f"  f1r: {c_f1r}/{len(f1r)} = {c_f1r/max(1,len(f1r)):.2%}")
    p3 = qo["A"] >= 0.03 and qo["B"] > qo["A"]
    out.append(f"**A {qo['A']:.2%} (≥3%) ∧ B > A: {'ВЫПОЛНЕН' if p3 else 'ОПРОВЕРГНУТ'}**")

    # П4: daiin — позиция
    out.append("\n## П4. daiin — не терминатор\n")
    pos = Counter()
    tot_pos = Counter()
    for lang in ("A", "B"):
        for l in lang_lines[lang]:
            if not l:
                continue
            tot_pos["final"] += 1
            tot_pos["nonfinal"] += len(l) - 1
            if l[-1] == "daiin":
                pos["final"] += 1
            pos["nonfinal"] += sum(1 for w in l[:-1] if w == "daiin")
    p_fin = pos["final"] / max(1, pos["final"] + pos["nonfinal"])
    base_fin = tot_pos["final"] / max(1, tot_pos["final"] + tot_pos["nonfinal"])
    out.append(f"  daiin: {pos['final']}/{pos['final']+pos['nonfinal']} line-final = {p_fin:.1%}")
    out.append(f"  базовая доля final-позиций: {base_fin:.1%}")
    p4 = p_fin < 1.5 * base_fin
    out.append(f"**{p_fin:.1%} < 1.5×{base_fin:.1%}: {'ВЫПОЛНЕН' if p4 else 'ОПРОВЕРГНУТ'}**")

    # П5: -edy класс vs стем
    out.append("\n## П5. -edy как морфологический класс (последействие)\n")
    def class_kl(suf):
        class_head = Counter()
        stem_head = defaultdict(Counter)
        for lang in ("A", "B"):
            for l in lang_lines[lang]:
                for i, w in enumerate(l):
                    if w.endswith(suf) and i + 1 < len(l):
                        h = glyphs_of(l[i + 1])
                        if h:
                            class_head[h[0]] += 1
                            stem_head[w[:-len(suf)]][h[0]] += 1
        n_class = sum(class_head.values())
        if not n_class:
            return None, 0
        kls = []
        for st, c in stem_head.items():
            if sum(c.values()) < 15:
                continue
            kl = 0.0
            for h, cc in c.items():
                p_s = cc / sum(c.values())
                p_c = (class_head.get(h, 0) + 1) / (n_class + len(class_head))
                kl += p_s * math.log2(p_s / p_c)
            kls.append(kl)
        return (sum(kls) / len(kls) if kls else None), len(kls)
    kl_edy, n_st = class_kl("edy")
    kl_ody, n_sto = class_kl("ody")
    out.append(f"  -edy: средний KL(stem||class) = {kl_edy:.2f} бит по {n_st} стемам (n≥15)")
    out.append(f"  -ody (контроль): {kl_ody:.2f} бит по {n_sto} стемам")
    p5 = kl_edy is not None and kl_edy < 1.5
    out.append(f"**-edy < 1.5 бит: {'ВЫПОЛНЕН' if p5 else 'ОПРОВЕРГНУТ'}**")

    # П6: qokedy
    out.append("\n## П6. qokedy — глаголоподобность\n")
    head_after = {"fit": Counter(), "hold": Counter()}
    # fit/hold по позиции страницы в файле (порядок loci): первые ~половина строк
    all_pages = list(pages.items())
    fit_pages = {pg for pg, _ in all_pages[: len(all_pages) // 2]}
    pos_counter = Counter()
    for pg, (cur, lines) in pages.items():
        part = "fit" if pg in fit_pages else "hold"
        for l in lines:
            for i, w in enumerate(l):
                if w == "qokedy":
                    key = "final" if i == len(l) - 1 else "nonfinal"
                    pos_counter[key] += 1
                    if i + 1 < len(l):
                        h = glyphs_of(l[i + 1])
                        if h:
                            head_after[part][h[0]] += 1
    tot_q = pos_counter["final"] + pos_counter["nonfinal"]
    out.append(f"  qokedy: {tot_q} вхождений; line-final {pos_counter['final']/max(1,tot_q):.1%}")
    # lift топ-голов fit на hold
    tot_h = sum(head_after["fit"].values())
    tot_hd = sum(head_after["hold"].values())
    head_all = Counter()
    for lang in ("A", "B"):
        for l in lang_lines[lang]:
            for w in l:
                gs = glyphs_of(w)
                if gs:
                    head_all[gs[0]] += 1
    tot_all = sum(head_all.values())
    best = None
    for h, c in head_after["fit"].most_common(5):
        lift_f = (c / tot_h) / (head_all[h] / tot_all)
        lift_h = (head_after["hold"].get(h, 0) / tot_hd) / (head_all[h] / tot_all)
        out.append(f"    голова «{h}»: fit-lift {lift_f:.2f} (n={c}), hold-lift {lift_h:.2f}")
        if lift_f >= 2 and (best is None or c > best[1]):
            best = (h, c, lift_h)
    p6 = best is not None and best[2] >= 1.5 and pos_counter["final"] / max(1, tot_q) < 0.30
    out.append(f"**топ-голова выживает (hold-lift ≥1.5) ∧ final <30%: {'ВЫПОЛНЕН' if p6 else 'ОПРОВЕРГНУТ'}**")

    # Вердикт
    out.append("\n## Вердикт H18\n")
    marks = [("П1", p1), ("П2", p2), ("П3", p3), ("П4", p4), ("П5", p5), ("П6", p6)]
    out.append(" | ".join(f"{n} {'✅' if v else '❌'}" for n, v in marks))
    out.append(f"Выполнено {sum(1 for _, v in marks if v)}/6")

    # Описательно: маркеры в двойнике
    try:
        from kircher.config import EngineConfig
        from kircher.search.scheduler import Scheduler
        from kircher.hypotheses.generators import SectionAdapter
        from kircher.hypotheses.base import GenContext
        sched = Scheduler(EngineConfig())
        P = {"tail_len": 1, "p_new": 0.221, "p_repeat": 0.0, "w_temp": 1.423,
             "p_rare": 0.293, "len_gain": 0.0, "p_topic": 0.0, "n_topics": 8,
             "p_phrase": 0.253, "bonus_k": 28.298, "drift_len": 0.0,
             "n_sections": 12, "comp_drift": 0.999, "line_reset": False,
             "len_pull": 1.1, "rep_avoid": 0.574, "p_glob": 0.352, "q_boost": 2.2}
        dbl = SectionAdapter(P).generate(GenContext(**{**sched.ctx.__dict__, "seed": 101}))
        toks = [w for l in dbl for w in l]
        nd = len(toks)
        out.append("\n## Описательно: маркеры в двойнике (section_adapter, seed 101)\n")
        out.append(f"  -edy: {sum(1 for w in toks if w.endswith('edy'))/nd:.2%} "
                   f"(fit-факт: {sa_f:.2%})" if (sa_f := suffix_share("A", "edy")[1]) is not None else "")
        out.append(f"  chol/shol: {sum(1 for w in toks if w in ('chol','shol'))/nd:.2%}")
        out.append(f"  qo-: {sum(1 for w in toks if w.startswith('qo'))/nd:.2%}")
        out.append(f"  qokedy: {sum(1 for w in toks if w=='qokedy')/nd:.2%}")
        out.append(f"  daiin: {sum(1 for w in toks if w=='daiin')/nd:.2%}")
    except Exception as e:
        out.append(f"\n(двойник не рассчитан: {e})")

    report = "\n".join(out)
    with open("results/kircher/h18_markers.md", "w") as f:
        f.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
