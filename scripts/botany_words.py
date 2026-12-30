"""Слова ботанического раздела × признаки растений (визуальная разметка по сканам).

Вход:  results/botany/catalog.tsv (ручная разметка 113 сканов; см. README раздела),
       data/raw/ZL3b-n.txt (транскрипция, IVTFF).
Признаки получены из свободного текста каталога по ключевым словам (правила ниже).
Проверка: для каждого слова и признака точный тест Фишера по страницам (есть слово / нет),
поправка Бенджамини–Хохберга по всем парам. Контроль: тот же тест на перетасованных признаках
(перестановки страниц), чтобы оценить число ложных находок.

Внимание: разметка сделана вручную по уменьшенным изображениям; признаки не независимы друг от друга.
Выход: results/botany/word_feature_tests.{md,json}
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from voynich.ivtff import load_ivtff, words_of  # noqa: E402

from scipy.stats import fisher_exact  # noqa: E402

OUT = ROOT / "results" / "botany"
CAT = OUT / "catalog.tsv"
PERMS = 200
MIN_PAGES = 8
rng = random.Random(20261230)


def features(row: dict) -> dict[str, bool]:
    bud = row["bud_or_flower"].lower()
    leaf = row["leaf"].lower()
    root = row["root"].lower()
    notes = row["notes"].lower()
    has_flower = not bud.startswith("none") and bud not in ("-", "")
    return {
        "цветок/бутон сверху": has_flower,
        "синий цветок": "blue" in bud or "синий" in notes,
        "красный элемент (корень/ягода)": "red" in root or "red" in bud,
        "листья есть": not leaf.startswith(("no", "-")),
        "корень виден": not root.startswith(("no", "-")) and root != "faint",
        "корнеплод/клубень/узел": any(k in root for k in ("tuber", "bulb", "rhizome", "nodular", "segmented", "mass", "thick")),
        "колючие/резные листья": any(k in leaf for k in ("spiky", "jagged", "feathery", "pinnate", "lobed", "star")),
        "несколько растений": int(row["plants"]) > 1,
    }


def folio_words() -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for locus in load_ivtff(ROOT / "data/raw/ZL3b-n.txt"):
        out[locus.page].extend(words_of(locus.text, "split"))
    return out


def fisher_p(a_with, a_total, b_with, b_total) -> float:
    table = [[a_with, a_total - a_with], [b_with, b_total - b_with]]
    return float(fisher_exact(table)[1])


def bh(pvals: list[float]) -> list[float]:
    n = len(pvals)
    order = sorted(range(n), key=lambda i: pvals[i])
    q = [0.0] * n
    prev = 1.0
    for rank, i in reversed(list(enumerate(order, start=1))):
        val = min(prev, pvals[i] * n / rank)
        q[i] = val
        prev = val
    return q


def run_tests(pages: dict[str, set[str]], labels: dict[str, dict[str, bool]]) -> list[dict]:
    vocab = Counter()
    for ws in pages.values():
        vocab.update(ws)
    words = [w for w, c in vocab.items() if c >= MIN_PAGES]
    folios = list(labels)
    results = []
    for feat in next(iter(labels.values())).keys():
        with_f = [f for f in folios if labels[f][feat]]
        without = [f for f in folios if not labels[f][feat]]
        if not with_f or not without:
            continue
        for w in words:
            a = sum(w in pages[f] for f in with_f)
            b = sum(w in pages[f] for f in without)
            if a + b < MIN_PAGES:
                continue
            p = fisher_p(a, len(with_f), b, len(without))
            results.append({"feature": feat, "word": w, "with": a, "n_with": len(with_f),
                            "without": b, "n_without": len(without), "p": p,
                            "enrich": round((a / len(with_f)) / (b / len(without)), 2) if b else None})
    qs = bh([r["p"] for r in results])
    for r, q in zip(results, qs):
        r["q"] = q
    return results


def main() -> None:
    rows = list(csv.DictReader(CAT.open(encoding="utf-8"), delimiter="\t"))
    fw = folio_words()
    labels = {}
    for r in rows:
        labels["f" + r["folio"]] = features(r)
    pages = {f: set(w.lower() for w in fw.get(f, [])) for f in labels}
    real = run_tests(pages, labels)
    sig = [r for r in real if r["q"] < 0.05]
    # контроль: перетасовать признаки между страницами
    null_counts = []
    folios = list(labels)
    for _ in range(PERMS):
        shuffled = {}
        perm = folios[:]
        rng.shuffle(perm)
        for f, g in zip(folios, perm):
            shuffled[f] = labels[g]
        res = run_tests(pages, shuffled)
        null_counts.append(sum(1 for r in res if r["p"] < 0.001))
    null_mean = sum(null_counts) / len(null_counts)
    real_strong = sum(1 for r in real if r["p"] < 0.001)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "word_feature_tests.json").write_text(json.dumps({"real": real, "null_p<0.001_mean": null_mean,
                                                             "real_p<0.001": real_strong}, ensure_ascii=False, indent=2),
                                                 encoding="utf-8")
    L = ["# Слова × признаки растений (ботанический раздел)", "",
         f"Страниц: {len(labels)}. Проверок (признак × слово, слово ≥ {MIN_PAGES} страниц): {len(real)}.",
         f"Значимых при q < 0.05 (BH): {len(sig)}.",
         f"Число пар с p < 0.001: реально {real_strong}; на перетасованных признаках в среднем {null_mean:.1f} ({PERMS} перестановок).", "",
         "| Признак | Слово | Есть (с признаком) | Есть (без) | Обогащение | p | q |",
         "|---|---|---:|---:|---:|---:|---:|"]
    for r in sorted(sig, key=lambda x: x["q"])[:80]:
        L.append(f"| {r['feature']} | {r['word']} | {r['with']}/{r['n_with']} | {r['without']}/{r['n_without']} | "
                 f"{r['enrich']} | {r['p']:.2g} | {r['q']:.2g} |")
    (OUT / "word_feature_tests.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:6]))


if __name__ == "__main__":
    main()
