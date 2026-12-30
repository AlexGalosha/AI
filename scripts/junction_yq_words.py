"""Какие слова дают избыток стыка y|q (после «qo»). Предрегистрация: docs/JUNCTION_YQ_WORDS.md.

Пары внутри строк ZL3b, без пар с вторым словом на «qo» (набор T1).
Избыток для второго слова b: набл. «конец y → b» − ожид. (число «конец y» × n(b) / N).
Выход: results/junction/yq_words.{md,json}
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voynich.ivtff import load_ivtff, words_of  # noqa: E402

TOP = 3


def pairs_by_page(loci):
    """Пары внутри строк: (страница, a, b)."""
    out = []
    for l in loci:
        ws = words_of(l.text)
        for a, b in zip(ws, ws[1:]):
            if b.startswith("qo"):
                continue
            out.append((l.page, a, b))
    return out


def excess(pairs):
    """Избыток по вторым словам b (начинаются на «q»)."""
    N = len(pairs)
    endy = sum(1 for _, a, _ in pairs if a[-1:] == "y")
    n_b = Counter(b for _, _, b in pairs)
    obs = Counter(b for _, a, b in pairs if a[-1:] == "y")
    rows = []
    for b, nb in n_b.items():
        if not b.startswith("q"):
            continue
        exp = endy * nb / N
        rows.append({"b": b, "n": nb, "obs": obs.get(b, 0), "exp": round(exp, 2),
                     "excess": round(obs.get(b, 0) - exp, 2),
                     "ratio": round(obs.get(b, 0) / exp, 3) if exp else None})
    rows.sort(key=lambda r: -r["excess"])
    return rows, N, endy


def ratio_all(pairs):
    rows, N, endy = excess(pairs)
    obs = sum(1 for _, a, b in pairs if a[-1:] == "y" and b.startswith("q"))
    qn = sum(1 for _, _, b in pairs if b.startswith("q"))
    exp = endy * qn / N
    return round(obs / exp, 3) if exp else None, obs, round(exp, 1)


def main():
    loci = load_ivtff(ROOT / "data/raw/ZL3b-n.txt")
    pairs = pairs_by_page(loci)
    pages = sorted({p for p, _, _ in pairs})
    parity = {p: i % 2 for i, p in enumerate(pages)}
    A = [x for x in pairs if parity[x[0]] == 0]
    B = [x for x in pairs if parity[x[0]] == 1]

    rows, N, endy = excess(pairs)
    pos = [r["excess"] for r in rows if r["excess"] > 0]
    top3 = sum(r["excess"] for r in rows[:TOP])
    share_top3 = round(top3 / sum(pos), 3) if pos else None

    rowsA, _, _ = excess(A)
    topA = [r["b"] for r in rowsA[:TOP]]
    rowsB, _, _ = excess(B)
    bmap = {r["b"]: r for r in rowsB}
    transfer = []
    for b in topA:
        r = bmap.get(b)
        transfer.append({"b": b, "obsB": r["obs"] if r else 0, "expB": r["exp"] if r else 0,
                         "ratioB": r["ratio"] if r else None})

    rA = ratio_all(A)
    rB = ratio_all(B)
    p1 = share_top3 is not None and share_top3 < 0.5
    p2 = all(t["ratioB"] is not None and t["ratioB"] >= 1.2 for t in transfer)
    p3 = rA[0] is not None and rB[0] is not None and rA[0] >= 1.3 and rB[0] >= 1.3

    if p1 and p2:
        verdict = "общий избыток (не из нескольких слов)"
    elif share_top3 is not None and share_top3 >= 0.7 and p2:
        verdict = "эффект от конкретных слов"
    elif not p2:
        verdict = "избыток не переносится по половинам; вывод о слове не делается"
    else:
        verdict = "промежуточный случай"

    res = {"pairs_T1": N, "y_end_pairs": endy, "top3_share_positive_excess": share_top3,
           "top_words": rows[:15], "half_A_ratio": rA, "half_B_ratio": rB,
           "top_A_transfer_to_B": transfer,
           "P1_ok": p1, "P2_ok": p2, "P3_ok": p3, "verdict": verdict}
    (ROOT / "results/junction").mkdir(parents=True, exist_ok=True)
    json.dump(res, open(ROOT / "results/junction/yq_words.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    md = ["# Слова, дающие избыток стыка y|q (ZL3b, без «qo»)", "",
          f"Пар T1: {N}; пар с концом y: {endy}.",
          f"Доля положительного избытка у трёх верхних слов: {share_top3}.",
          f"Отношение obs/exp: половина A {rA[0]} ({rA[1]}/{rA[2]}); половина B {rB[0]} ({rB[1]}/{rB[2]}).",
          "", "## Верхние слова (по избытку)", "",
          "| второе слово | n | набл. | ожид. | избыток | obs/exp |", "|---|---:|---:|---:|---:|---:|"]
    for r in rows[:15]:
        md.append(f"| {r['b']} | {r['n']} | {r['obs']} | {r['exp']} | {r['excess']} | {r['ratio']} |")
    md += ["", "## Перенос топ-3 с половины A на B", "", "| слово | набл. B | ожид. B | obs/exp B |", "|---|---:|---:|---:|"]
    for t in transfer:
        md.append(f"| {t['b']} | {t['obsB']} | {t['expB']} | {t['ratioB']} |")
    md += ["", "## Предсказания", "",
           f"- P1 (топ-3 < 50% избытка): {'выполнено' if p1 else 'не выполнено'}",
           f"- P2 (топ-3 с A сохраняют obs/exp ≥ 1.2 на B): {'выполнено' if p2 else 'не выполнено'}",
           f"- P3 (≥ 1.3 на каждой половине): {'выполнено' if p3 else 'не выполнено'}",
           "", f"## Решение по предрегистрации: {verdict}"]
    (ROOT / "results/junction/yq_words.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
