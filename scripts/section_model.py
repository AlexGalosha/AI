"""Модель с параметрами по разделам: проверка на отложенных страницах того же раздела.

Для каждого раздела внутри Currier (не короче MIN_TOKENS) страницы делятся на два чередующихся набора.
Сравниваются три варианта, каждый тестируется на одной половине (объём = объёму половины):
  реально           — метрики отложенной половины;
  раздел (split)    — символьная цепь, обученная на обучающей половине ТОГО ЖЕ раздела;
  остальные разделы — цепь, обученная на всех других разделах того же Currier (как в section_analysis).
  остальные разделы, размер-согласованная — случайные страницы других разделов того же Currier,
                    набранные до объёма обучающей половины (контроль на объём выборки).
Дополнительно: vocab_reuse — доля токенов, чей тип встречался в обучающей части (лексическая проверка).
Половины меняются местами, результаты усредняются по половинам и seed.

Выход: results/sections/section_model.{json,md}
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from section_analysis import SECTION_NAME, SEED, load  # noqa: E402
from mechanism_tests import char_stream, train, generate  # noqa: E402
from voynich.metrics import metrics, take_tokens  # noqa: E402

OUT = ROOT / "results" / "sections"
MIN_HALF_TOKENS = 1500   # раздел должен иметь не менее этого объёма, чтобы каждая половина была достаточной
ORDERS = (2, 3)
SEEDS = (0, 1, 2)
KEYS = ["mean_word_glyphs", "ttr", "hapax_share_of_types", "word_cond_entropy_bits_H(w|prev)",
        "cond_yq_ratio", "junction_yq_ratio"]


def flat(lines_list: list[list[list[str]]]) -> list[list[str]]:
    return [l for lines in lines_list for l in lines]


def vocab_reuse(test_tokens: list[str], train_vocab: set[str]) -> float:
    return sum(1 for w in test_tokens if w in train_vocab) / len(test_tokens)


def run_model(train_lines, n: int, k: int, seed: int) -> list[list[str]]:
    model = train(char_stream(train_lines), k, True)
    gen = generate(model, k, n, random.Random(SEED + seed), True)
    return take_tokens(gen, n)


def summarize(runs: list[dict]) -> dict:
    out = {}
    for key in KEYS + ["vocab_reuse"]:
        vals = [r[key] for r in runs if r.get(key) is not None]
        out[key] = {"mean": round(float(np.mean(vals)), 4), "sd": round(float(np.std(vals)), 4)} if vals else None
    return out


def main() -> None:
    groups, _ = load()
    results: dict = {}
    for cur in ("A", "B"):
        secs = sorted(s for (s, c), g in groups.items() if c == cur
                      and sum(map(len, g["lines"])) >= MIN_HALF_TOKENS)
        for sec in secs:
            pages = list(groups[(sec, cur)]["by_page"].values())
            halves = [pages[0::2], pages[1::2]]
            other_lines = [l for s in secs if s != sec for l in groups[(s, cur)]["lines"]]
            other_pages = [p for s in secs if s != sec for p in groups[(s, cur)]["by_page"].values()]
            entry = {"section_name": SECTION_NAME.get(sec, str(sec)), "currier": cur, "orders": {}}
            for k in ORDERS:
                real_runs, own_runs, pool_runs, matched_runs = [], [], [], []
                for h in (0, 1):
                    train_part = flat(halves[h])
                    test_part = flat(halves[1 - h])
                    test_tokens = [w for l in test_part for w in l]
                    n = len(test_tokens)
                    vocab = {w for l in train_part for w in l}
                    m_real = metrics(test_part)
                    m_real["vocab_reuse"] = vocab_reuse(test_tokens, vocab)
                    real_runs.append(m_real)
                    for seed in SEEDS:
                        own = run_model(train_part, n, k, seed)
                        m_own = metrics(own)
                        m_own["vocab_reuse"] = vocab_reuse([w for l in own for w in l], vocab)
                        own_runs.append(m_own)
                        pooled = run_model(other_lines, n, k, seed)
                        m_pool = metrics(pooled)
                        m_pool["vocab_reuse"] = vocab_reuse([w for l in pooled for w in l], vocab)
                        pool_runs.append(m_pool)
                        # размер-согласованный контроль: случайные страницы других разделов до объёма обучения
                        rng = random.Random(SEED + 1000 * seed + h)
                        order = rng.sample(range(len(other_pages)), len(other_pages))
                        pick, tot = [], 0
                        n_train = sum(map(len, train_part))
                        for i in order:
                            if tot >= n_train:
                                break
                            pick.extend(other_pages[i])
                            tot += sum(map(len, other_pages[i]))
                        matched = run_model(pick, n, k, seed)
                        m_match = metrics(matched)
                        m_match["vocab_reuse"] = vocab_reuse([w for l in matched for w in l], vocab)
                        matched_runs.append(m_match)
                entry["orders"][f"k{k}"] = {
                    "tokens_test_per_half": int(np.mean([sum(map(len, flat(halves[1 - h]))) for h in (0, 1)])),
                    "real": summarize(real_runs),
                    "section_model": summarize(own_runs),
                    "pooled_other_sections": summarize(pool_runs),
                    "pooled_size_matched": summarize(matched_runs),
                }
            results[f"{cur}:{sec}"] = entry
            print(f"done {cur}:{sec}", flush=True)
    (OUT / "section_model.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "section_model.md").write_text(write_md(results), encoding="utf-8")
    print(write_md(results))


def fmt(x) -> str:
    return "—" if x is None else f"{x['mean']:.3f} ± {x['sd']:.3f}"


def write_md(res: dict) -> str:
    lines = ["# Модель с параметрами по разделам: проверка на отложенных страницах", "",
             "Тест — половина раздела (страницы чередуются). Три варианта: реально; цепь, обученная на "
             "обучающей половине того же раздела; цепь, обученная на остальных разделах того же Currier. "
             "vocab_reuse — доля токенов, чьи слова встречались в обучающей половине. Среднее ± sd по половинам и seed.", ""]
    for key, e in res.items():
        for ok, od in e["orders"].items():
            lines += [f"## {key} {e['section_name']}, {ok}, N теста ≈ {od['tokens_test_per_half']}", "",
                      "| Метрика | реально | раздел (split) | остальные разделы | остальные, того же объёма |", "|---|---|---|---|---|"]
            for mk in KEYS + ["vocab_reuse"]:
                lines.append(f"| {mk.replace('|', chr(92) + '|')} | {fmt(od['real'][mk])} | {fmt(od['section_model'][mk])} | "
                             f"{fmt(od['pooled_other_sections'][mk])} | {fmt(od['pooled_size_matched'][mk])} |")
            lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
