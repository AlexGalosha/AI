"""Два теста механизма.

A. Локальный контекст через пробел: символьная цепь порядка k, обученная на ZL3b КАК ПОТОК
   (глифы, пробел между словами и перевод строки — тоже символы). Если цепь воспроизводит стык y|q,
   то эффект объясняется локальной последовательностью символов и не требует словарной структуры.
   Контроль: та же цепь, но обученная без пробелов внутри слов (контекст сбрасывается на каждом слове).

B. Чувствительность Naibbe: меняем параметры официального кода (колода 52/78, bigram-режим,
   respacing, объём) и смотрим на лексику и стык. Цель — понять, что именно не совпадает с рукописью.

Выход: results/mechanism/*.md / *.json
"""
from __future__ import annotations

import json
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402
from voynich.metrics import metrics, rechunk  # noqa: E402

OUT = ROOT / "results" / "mechanism"
SPACE, NEWLINE = "_", "|"
KEYS = ["ttr", "hapax_share_of_types", "word_cond_entropy_bits_H(w|prev)", "mean_word_glyphs",
        "cond_yq_ratio", "junction_yq_ratio"]


def char_stream(lines: list[list[str]]) -> list[str]:
    out: list[str] = []
    for line in lines:
        for i, w in enumerate(line):
            if i > 0:
                out.append(SPACE)
            out.extend(glyphs_of(w))
        out.append(NEWLINE)
    return out


def context(history: list[str], k: int, keep_space: bool) -> tuple:
    """Последние k символов. Если keep_space=False — контекст обрывается на границе слова (SPACE)."""
    tail = history[-k:] if k else []
    if not keep_space:
        cut = [i for i, s in enumerate(tail) if s == SPACE]
        if cut:
            tail = tail[cut[-1] + 1:]
    pad = [NEWLINE] * (k - len(tail))
    return tuple(pad + tail)


def train(stream: list[str], k: int, keep_space: bool) -> dict:
    model: dict[tuple, Counter] = defaultdict(Counter)
    for i in range(1, len(stream)):
        model[context(stream[max(0, i - k):i], k, keep_space)][stream[i]] += 1  # только хвост, без копий всего префикса
    return model


def generate(model: dict, k: int, n_words: int, rng: random.Random, keep_space: bool) -> list[list[str]]:
    """Генерирует символы, пока не наберётся n_words слов. Слова и строки — по SPACE и NEWLINE."""
    keys = list(model.keys())
    history: list[str] = [NEWLINE]
    lines: list[list[str]] = []
    cur: list[str] = []
    word: list[str] = []
    words = 0
    steps = 0
    max_steps = 200 * n_words  # предохранитель
    while words < n_words and steps < max_steps:
        steps += 1
        counter = model.get(context(history, k, keep_space))
        if not counter:
            # контекст не встречался в обучении: перезапуск из случайного известного контекста
            ctx = rng.choice(keys)
            history = list(ctx)[-k:] if k else []
            continue
        syms, weights = zip(*counter.items())
        s = rng.choices(syms, weights=weights)[0]
        history.append(s)
        if len(history) > 4 * k + 10:
            history = history[-(2 * k + 2):]
        if s == NEWLINE:
            if word:
                cur.append("".join(word)); word = []; words += 1
            if cur:
                lines.append(cur); cur = []
        elif s == SPACE:
            if word:
                cur.append("".join(word)); word = []; words += 1
        else:
            word.append(s)
    return lines


def part_a() -> dict:
    loci = load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")
    lines = [words_of(l.text) for l in loci]
    lines = [l for l in lines if l]
    n_words = sum(len(l) for l in lines)
    stream = char_stream(lines)
    res: dict = {"zl3b": metrics(lines, glyphs_of), "models": {}}
    for k in [1, 2, 3, 4, 6]:
        for keep_space in [True, False]:
            tag = f"k{k}_{'через_пробел' if keep_space else 'сброс_на_слове'}"
            model = train(stream, k, keep_space)
            runs = []
            for seed in range(3):
                gen = generate(model, k, n_words, random.Random(1000 + seed), keep_space)
                runs.append(metrics(gen, glyphs_of))
            st = {}
            for key in KEYS:
                vals = [r[key] for r in runs if r.get(key) is not None]
                st[key] = ({"mean": round(statistics.mean(vals), 4), "sd": round(statistics.stdev(vals), 4)}
                           if len(vals) > 1 else None)
            res["models"][tag] = st
    return res


def naibbe_run(nb, n_tokens: int, use78: bool, unamb: bool, respacing: int, seed: int) -> list[str]:
    import random as _r
    _r.seed(seed)
    nb.USE_78_CARD_DECK = use78
    nb.UNAMBIGUOUS = unamb
    nb.RESPACING = respacing
    sents = [l.strip() for l in (ROOT / "data" / "generated" / "plain_la_0.txt").read_text().splitlines()]
    toks: list[str] = []
    # исходные предложения: берём латинский корпус напрямую
    from make_controls import conllu_sentences  # noqa: E402
    sents = conllu_sentences(str(ROOT / "data" / "external" / "UD_Latin-PROIEL" / "*.conllu"))
    for s in sents:
        clean = re.sub(r"[^a-z]", "", nb.clean_line(s))
        if not clean:
            continue
        toks.extend(nb.encrypt_naibbe(clean, nb.naibbe_tables, nb.placeholder_to_glyph, use_78=use78))
        if len(toks) >= n_tokens:
            break
    return toks[:n_tokens]


def part_b() -> dict:
    cwd = os.getcwd()
    os.chdir(ROOT / "data" / "external" / "naibbe-cipher")
    sys.path.insert(0, str(ROOT / "data" / "external" / "naibbe-cipher"))
    import naibbe_v2 as nb  # noqa: E402
    os.chdir(cwd)
    loci = load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")
    zl_lines = [l for l in ([words_of(x.text) for x in loci]) if l]
    lens = [len(l) for l in zl_lines]
    res: dict = {"zl3b": {k: v for k, v in metrics(zl_lines, glyphs_of).items() if k in KEYS}, "configs": {}}
    grid = [
        ("default: 78 карт, unambiguous, respacing 17", True, True, 17, 39017),
        ("52 карты", False, True, 17, 39017),
        ("без unambiguous", True, False, 17, 39017),
        ("respacing 18", True, True, 18, 39017),
        ("объём 5000", True, True, 17, 5000),
        ("объём 1000", True, True, 17, 1000),
    ]
    for name, u78, unamb, rsp, n in grid:
        runs = []
        for seed in range(3):
            toks = naibbe_run(nb, n, u78, unamb, rsp, seed)
            lines = rechunk(toks, lens[: max(1, len(toks) // 7)] if False else lens)
            lines = [l for l in lines if l]
            m = metrics(lines, glyphs_of)
            runs.append({k: m[k] for k in KEYS})
        res["configs"][name] = {k: {"mean": round(statistics.mean(r[k] for r in runs), 4),
                                    "sd": round(statistics.stdev(r[k] for r in runs), 4)} for k in KEYS}
    return res


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    a = part_a()
    (OUT / "a_char_markov.json").write_text(json.dumps(a, ensure_ascii=False, indent=2), encoding="utf-8")
    b = part_b()
    (OUT / "b_naibbe_sensitivity.json").write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")

    def fmt(st, k):
        v = st.get(k) if st else None
        return "—" if not v else f"{v['mean']} ± {v['sd']}"

    md = ["# Тест A: символьная цепь через пробел (ZL3b)", "",
          f"ZL3b: " + ", ".join(f"{k}={a['zl3b'][k]}" for k in KEYS), "",
          "| модель | " + " | ".join(KEYS) + " |", "|---" * (len(KEYS) + 1) + "|"]
    for tag, st in a["models"].items():
        md.append(f"| {tag} | " + " | ".join(fmt(st, k) for k in KEYS) + " |")
    md += ["", "# Тест B: чувствительность Naibbe (латынь, 3 seed)", "",
           "| конфигурация | " + " | ".join(KEYS) + " |", "|---" * (len(KEYS) + 1) + "|"]
    md.append("| ZL3b | " + " | ".join(str(b["zl3b"][k]) for k in KEYS) + " |")
    for name, st in b["configs"].items():
        md.append(f"| {name} | " + " | ".join(f"{st[k]['mean']} ± {st[k]['sd']}" for k in KEYS) + " |")
    (OUT / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
