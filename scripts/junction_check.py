"""Проверка стыка «…y» + «q…» (заявление S22, incrediblecrab/voynich-manuscript):
  - внутри строки (локуса) и на границе строк;
  - по транскрипциям (ZL, IT, LSI и др.) — устойчивость к выбору транскрипции;
  - по Currier A и B (где есть метка $L);
  - ожидаемое значение — из частот «конец y» и «начало q» в той же выборке пар.

Выход: results/junction/junction_check.json и .md
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voynich.ivtff import load_ivtff, words_of  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "results" / "junction"
FILES = ["ZL3b-n.txt", "IT2a-n.txt", "IT_ivtff_1a.txt", "RF1b-e.txt", "VT0e-n.txt",
         "CD2a-n.txt", "FG2a-n.txt", "GC2a-n.txt", "LSI_ivtff_0d.txt"]


def ratio(pairs: list[tuple[str, str]]) -> dict:
    n = len(pairs)
    if n == 0:
        return {"pairs": 0}
    end_y = sum(1 for a, _ in pairs if a[-1:] == "y")
    start_q = sum(1 for _, b in pairs if b[:1] == "q")
    yq = sum(1 for a, b in pairs if a[-1:] == "y" and b[:1] == "q")
    exp = end_y * start_q / n
    return {
        "pairs": n,
        "yq_observed": yq,
        "yq_expected": round(exp, 1),
        "ratio": round(yq / exp, 3) if exp else None,
    }


def cond_ratio(pairs: list[tuple[str, str]]) -> dict:
    """P(q-начало | конец y) / P(q-начало | другие концы) — определение, которое использует S22."""
    y = [b for a, b in pairs if a[-1:] == "y"]
    o = [b for a, b in pairs if a[-1:] != "y"]
    if not y or not o:
        return {"n_y": len(y), "ratio": None}
    py = sum(b[:1] == "q" for b in y) / len(y)
    po = sum(b[:1] == "q" for b in o) / len(o)
    return {"n_y": len(y), "p_q_given_y": round(py, 4), "p_q_given_other": round(po, 4),
            "ratio": round(py / po, 3) if po else None}


def fmt(d: dict) -> str:
    if not d.get("pairs"):
        return "—"
    return f"{d['ratio']} ({d['yq_observed']}/{d['yq_expected']}, n={d['pairs']})"


def pairs_within(loci) -> list[tuple[str, str]]:
    out = []
    for l in loci:
        ws = words_of(l.text)
        out += list(zip(ws, ws[1:]))
    return out


def pairs_across(loci) -> list[tuple[str, str]]:
    """Последнее слово строки и первое слово следующей строки (в пределах страницы)."""
    out = []
    prev_last = None
    prev_page = None
    for l in loci:
        ws = words_of(l.text)
        if not ws:
            continue
        if prev_last is not None and prev_page == l.page:
            out.append((prev_last, ws[0]))
        prev_last = ws[-1]
        prev_page = l.page
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res: dict = {}
    for f in FILES:
        p = RAW / f
        if not p.exists():
            res[f] = {"missing": True}
            continue
        loci = load_ivtff(p)
        entry = {
            "loci": len(loci),
            "within_line": ratio(pairs_within(loci)),
            "across_line_same_page": ratio(pairs_across(loci)),
            "conditional_within_line": cond_ratio(pairs_within(loci)),
            "conditional_across_line": cond_ratio(pairs_across(loci)),
        }
        if any(l.currier for l in loci):
            for lang in ("A", "B"):
                sub = [l for l in loci if l.currier == lang]
                entry[f"currier_{lang}_within_line"] = ratio(pairs_within(sub))
                entry[f"currier_{lang}_across_line"] = ratio(pairs_across(sub))
                entry[f"currier_{lang}_conditional_within_line"] = cond_ratio(pairs_within(sub))
        res[f] = entry
    (OUT / "junction_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    rows = ["| файл | внутри строки: ratio (набл./ожид.) | между строками: ratio (набл./ожид.) |",
            "|---|---|---|"]
    for f, e in res.items():
        if e.get("missing"):
            rows.append(f"| {f} | нет файла | |")
            continue
        w, a = e["within_line"], e["across_line_same_page"]
        rows.append(f"| {f} | {fmt(w)} | {fmt(a)} |")
    md = "# Стык «y»|«q» по транскрипциям\n\n" + "\n".join(rows) + "\n"
    if "ZL3b-n.txt" in res and "currier_B_within_line" in res["ZL3b-n.txt"]:
        z = res["ZL3b-n.txt"]
        md += "\n## ZL3b по Currier\n\n| | внутри строки (набл./ожид.) | между строками (набл./ожид.) |\n|---|---|---|\n"
        for lang in ("A", "B"):
            md += f"| Currier {lang} | {fmt(z[f'currier_{lang}_within_line'])} | {fmt(z[f'currier_{lang}_across_line'])} |\n"
        md += "\n## Условная версия P(q|конец y)/P(q|прочие) — как в S22\n\n| | внутри строки | между строками |\n|---|---|---|\n"
        md += f"| все | {z['conditional_within_line']['ratio']} | {z['conditional_across_line']['ratio']} |\n"
        for lang in ("A", "B"):
            md += f"| Currier {lang} | {z[f'currier_{lang}_conditional_within_line']['ratio']} | — |\n"
    (OUT / "junction_check.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
