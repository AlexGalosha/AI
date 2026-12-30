"""Грамматика раздела ботаники: приставка–корень–суффикс и строгие правила порядка.

Данные: слова строк ZL3b на фолио со сканами (docs/*.jpg), в порядке следования.
Сегментация (из частот, без ручных списков):
  - units: глифы (voynich.ivtff.glyphs_of); слова короче 3 глифов не сегментируются.
  - приставка: самый длинный начальный отрезок из 1–2 глифов, встречающийся в начале
    слов не менее PREF_MIN раз (greedy по длине и частоте);
  - суффикс: самый длинный конечный отрезок из 1–3 глифов не менее SUFF_MIN раз (после приставки);
  - корень: остаток (может быть пустым, тогда слово = приставка + суффикс).
Класс слова: (приставка, суффикс). Строгое правило: класс X непосредственно перед Y,
  P(Y | X) >= RULE_F при n(X) >= RULE_N (только внутри строки).
Контроли (тот же счётчик правил):
  1. глобальная перестановка слов (сохраняет частоты, ломает порядок);
  2. Марков 1-го порядка по словам ботаники (порядок пар = обычная статистика);
  3. Naibbe на латинском тексте UD (та же длина, те же строки).
Выход: results/botany/grammar.{md,json}
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402

import glob as _glob  # noqa: E402

PREF_MIN = 40
SUFF_MIN = 40
RULE_F = 0.9
RULE_N = 50
SEED = 20261230
CONTROL_RUNS = 5
rng = random.Random(SEED)


def botanical_lines() -> list[list[str]]:
    scans = {Path(p).stem for p in _glob.glob(str(ROOT / "docs" / "*.jpg"))}
    lines = []
    for locus in load_ivtff(ROOT / "data/raw/ZL3b-n.txt"):
        if locus.page[1:] in scans:
            ws = [w.lower() for w in words_of(locus.text, "split")]
            if ws:
                lines.append(ws)
    return lines


def inventory(words: list[str]):
    pref = Counter()
    suff = Counter()
    for w in words:
        u = glyphs_of(w)
        if len(u) < 3:
            continue
        for k in (1, 2):
            pref[tuple(u[:k])] += 1
    for w in words:
        u = glyphs_of(w)
        if len(u) < 3:
            continue
        for k in (1, 2, 3):
            suff[tuple(u[-k:])] += 1
    P = {p for p, c in pref.items() if c >= PREF_MIN}
    S = {s for s, c in suff.items() if c >= SUFF_MIN}
    return P, S


def segment(word: str, P: set, S: set):
    u = tuple(glyphs_of(word))
    if len(u) < 3:
        return ("", tuple(u), "")
    pre = ""
    for k in (2, 1):
        if tuple(u[:k]) in P:
            pre = tuple(u[:k])
            break
    rest = u[len(pre):] if pre else u
    suf = ""
    for k in (3, 2, 1):
        if len(rest) > k and tuple(rest[-k:]) in S:
            suf = tuple(rest[-k:])
            break
    root = rest[: len(rest) - len(suf)] if suf else rest
    return (pre, tuple(root), suf)


def class_of(seg) -> str:
    pre, _root, suf = seg
    return f"{'-'.join(pre) or '0'}|{'-'.join(suf) or '0'}"


def strict_rules(seqs: list[list[str]]) -> dict:
    trans = defaultdict(Counter)
    for ln in seqs:
        for a, b in zip(ln, ln[1:]):
            trans[a][b] += 1
    rules = []
    for a, cnt in trans.items():
        n = sum(cnt.values())
        if n < RULE_N:
            continue
        b, c = cnt.most_common(1)[0]
        f = c / n
        if f >= RULE_F:
            rules.append((a, b, n, f))
    covered = sum(r[2] for r in rules)
    total = sum(sum(c.values()) for c in trans.values())
    return {"rules": rules, "n_rules": len(rules), "coverage": covered / total if total else 0.0}


def transition_stats(seqs: list[list[str]]) -> dict:
    """H(Y|X) по переходам внутри строк (бит, взвешено по n(X)), средняя доля top-1, счётчики правил."""
    import math
    trans = defaultdict(Counter)
    for ln in seqs:
        for a, b in zip(ln, ln[1:]):
            trans[a][b] += 1
    tot = sum(sum(c.values()) for c in trans.values())
    H = 0.0
    top1 = 0.0
    weight = 0
    counts = {0.5: 0, 0.7: 0, 0.9: 0}
    for a, cnt in trans.items():
        n = sum(cnt.values())
        if n < RULE_N:
            continue
        h = -sum((c / n) * math.log2(c / n) for c in cnt.values())
        H += n * h
        t = cnt.most_common(1)[0][1] / n
        top1 += n * t
        weight += n
        for thr in counts:
            if t >= thr:
                counts[thr] += 1
    return {"H_YgX": H / weight if weight else float("nan"),
            "top1": top1 / weight if weight else float("nan"),
            "rules_05": counts[0.5], "rules_07": counts[0.7], "rules_09": counts[0.9],
            "tokens_cov": weight / tot if tot else 0.0}


def naibbe_lines(line_lengths: list[int]) -> list[list[str]]:
    nb_dir = ROOT / "data" / "external" / "naibbe-cipher"
    cwd = os.getcwd()
    os.chdir(nb_dir)
    sys.path.insert(0, str(nb_dir))
    import naibbe_v2 as nb  # noqa: E402
    os.chdir(cwd)
    import make_controls as mc  # noqa: E402
    sents = mc.conllu_sentences(str(ROOT / "data" / "external" / "UD_Latin-PROIEL" / "*.conllu"))
    total = sum(line_lengths)
    toks: list[str] = []
    random.seed(SEED)
    for s in sents:
        if len(toks) >= total:
            break
        clean = re.sub(r"[^a-z]", "", nb.clean_line(s))
        if clean:
            toks.extend(nb.encrypt_naibbe(clean, nb.naibbe_tables, nb.placeholder_to_glyph,
                                          use_78=nb.USE_78_CARD_DECK))
    toks = toks[:total]
    out, i = [], 0
    for L in line_lengths:
        out.append(toks[i:i + L])
        i += L
    return out


def markov_lines(lines: list[list[str]]) -> list[list[str]]:
    succ = defaultdict(list)
    starts = []
    for ln in lines:
        starts.append(ln[0])
        for a, b in zip(ln, ln[1:]):
            succ[a].append(b)
    out = []
    for ln in lines:
        cur = rng.choice(starts)
        new = [cur]
        for _ in range(len(ln) - 1):
            options = succ.get(cur)
            cur = rng.choice(options) if options else rng.choice(starts)
            new.append(cur)
        out.append(new)
    return out


def shuffle_lines(lines: list[list[str]]) -> list[list[str]]:
    flat = [w for ln in lines for w in ln]
    rng.shuffle(flat)
    out, i = [], 0
    for ln in lines:
        out.append(flat[i:i + len(ln)])
        i += len(ln)
    return out


def to_classes(lines, P, S):
    return [[class_of(segment(w, P, S)) for w in ln] for ln in lines]


def main() -> None:
    lines = botanical_lines()
    words = [w for ln in lines for w in ln]
    P, S = inventory(words)
    line_lengths = [len(ln) for ln in lines]
    real_cls = to_classes(lines, P, S)
    real = strict_rules(real_cls)
    real_word = strict_rules(lines)

    results = {"lines": len(lines), "tokens": len(words), "types": len(set(words)),
               "prefixes": sorted("-".join(p) for p in P), "suffixes": sorted("-".join(s) for s in S),
               "real_class": {"n_rules": real["n_rules"], "coverage": real["coverage"],
                              "rules": [(a, b, n, round(f, 3)) for a, b, n, f in real["rules"]]},
               "real_word": {"n_rules": real_word["n_rules"], "coverage": real_word["coverage"]}}

    ctrl = {"shuffle": [], "markov_word": [], "naibbe_la": []}
    for _ in range(CONTROL_RUNS):
        ctrl["shuffle"].append(strict_rules(to_classes(shuffle_lines(lines), P, S))["n_rules"])
        ctrl["markov_word"].append(strict_rules(to_classes(markov_lines(lines), P, S))["n_rules"])
        ctrl["naibbe_la"].append(strict_rules(to_classes(naibbe_lines(line_lengths), P, S))["n_rules"])
    results["controls_n_rules"] = ctrl
    stats = {"real_class": transition_stats(real_cls), "real_word": transition_stats(lines)}
    cstats = {"shuffle": [], "markov_word": [], "naibbe_la": []}
    for _ in range(CONTROL_RUNS):
        cstats["shuffle"].append(transition_stats(to_classes(shuffle_lines(lines), P, S)))
        cstats["markov_word"].append(transition_stats(to_classes(markov_lines(lines), P, S)))
        cstats["naibbe_la"].append(transition_stats(to_classes(naibbe_lines(line_lengths), P, S)))
    results["transition_stats"] = {"real": stats, "controls": cstats}

    OUT = ROOT / "results" / "botany"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "grammar.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# Грамматика раздела ботаники: приставки, суффиксы, строгие правила порядка", "",
          f"Строк: {len(lines)}; токенов: {len(words)}; типов: {len(set(words))}.",
          f"Приставки (≥{PREF_MIN}): {', '.join(results['prefixes'])}.",
          f"Суффиксы (≥{SUFF_MIN}): {', '.join(results['suffixes'])}.", "",
          f"Строгие правила (P ≥ {RULE_F}, n ≥ {RULE_N}), класс «приставка|суффикс»: реально {real['n_rules']} "
          f"(покрытие {real['coverage']:.2f}). Слова как классы: {real_word['n_rules']} (покрытие {real_word['coverage']:.2f}).", "",
          "| Контроль | Правил (по 5 прогонам) |", "|---|---|"]
    for k, v in ctrl.items():
        md.append(f"| {k} | {v} (среднее {sum(v)/len(v):.1f}) |")
    md += ["", "## Переходы класс → класс (внутри строк; RULE_N = %d)" % RULE_N, "",
           "| Набор | H(Y|X), бит | доля top-1 | правил P≥0.5 | P≥0.7 | P≥0.9 |", "|---|---:|---:|---:|---:|---:|"]
    md.append(f"| реально (класс) | {stats['real_class']['H_YgX']:.3f} | {stats['real_class']['top1']:.3f} | "
              f"{stats['real_class']['rules_05']} | {stats['real_class']['rules_07']} | {stats['real_class']['rules_09']} |")
    for k, runs in cstats.items():
        h = [r["H_YgX"] for r in runs]; t = [r["top1"] for r in runs]
        r5 = [r["rules_05"] for r in runs]; r7 = [r["rules_07"] for r in runs]; r9 = [r["rules_09"] for r in runs]
        md.append(f"| {k} | {sum(h)/len(h):.3f} ± {(sum((x-sum(h)/len(h))**2 for x in h)/len(h))**0.5:.3f} | "
                  f"{sum(t)/len(t):.3f} | {sum(r5)/len(r5):.1f} | {sum(r7)/len(r7):.1f} | {sum(r9)/len(r9):.1f} |")
    md += ["", "## Найденные правила (класс → следующий класс)", "", "| Класс X | Класс Y | n(X) | P(Y|X) |", "|---|---|---:|---:|"]
    md += [f"| {a} | {b} | {n} | {f:.2f} |" for a, b, n, f in real["rules"]]
    (OUT / "grammar.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:12]))


if __name__ == "__main__":
    main()
