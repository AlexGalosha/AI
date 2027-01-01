"""Карта соответствия «сканов по порядку» -> «номеров фолио» (Beinecke MS 408).

Вход: data/page001.jpg .. page213.jpg (сканы оператора в порядке переплёта).
Эталоны: docs/*.jpg (113 миниатюр с именами фолио; f116r.jpg исключён — это
фото маргиналий, не страница). Канонический порядок страниц — по ZL3b
(IVTFF-локусы, включая панели разворотов f85r1, f86v1..6).

Метод:
  1. Якоря: NCC-корреляция уменьшенных полутоновых изображений (скан x эталон),
     жадное взаимно-однозначное назначение с запасом до второго лучшего.
  2. Монотонность: longest increasing subsequence якорей по позиции в
     канонической последовательности страниц (порядок переплёта ~ порядок
     фолио; отбрасывает одиночные ошибки сопоставления).
  3. Достройка: между соседними якорями страницы канонической
     последовательности раздаются сканам по порядку; нехватка/излишек
     сканов фиксируется явно (missing/unassigned).

Выход: results/scans/pages_map.{json,md}; копии в data/raw/pages_hi/f{id}.jpg
(имена как в транскрипции: f85r1, f86v2 и т.п.).
Запуск: .venv/bin/python scripts/map_scans.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SCANS = ROOT / "data"
SCAN_RE = re.compile(r"^page(\d{3,4})\.jpg$")
REF_DIR = ROOT / "docs"
EXCLUDE_REF = {"f116r"}          # фото маргиналий оператора, не страница
ZL = ROOT / "data/raw/ZL3b-n.txt"
OUT = ROOT / "results/scans"
PAGES_HI = ROOT / "data/raw/pages_hi"
THUMB = (80, 110)


def canonical_pages(text: str) -> list[str]:
    """Последовательность страниц рукописи по локусам ZL3b (f85r1, f86v2 ...)."""
    ids = re.findall(r"<f(\d+)([rv])(\d*)\.", text)
    seen, seq = set(), []
    for n, s, sub in ids:
        pid = f"f{n}{s}{sub}"
        if pid not in seen:
            seen.add(pid)
            seq.append(pid)
    return seq


def thumb(path: Path) -> np.ndarray:
    im = Image.open(path).convert("L")
    im = ImageOps.autocontrast(im)
    im = im.resize(THUMB, Image.LANCZOS).filter(ImageFilter.GaussianBlur(1))
    a = np.asarray(im, dtype=np.float64)
    a = (a - a.mean()) / (a.std() + 1e-9)
    return a.ravel()


def ncc(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Матрица NCC (n_scans x n_refs); строки A и B уже нормализованы."""
    return (B @ A.T).T


def greedy_assign(scores: np.ndarray):
    """Жадное взаимно-однозначное назначение по убыванию NCC."""
    used_s, used_r, pairs = set(), set(), []
    order = np.argsort(scores.ravel())[::-1]
    for flat in order:
        i, j = divmod(int(flat), scores.shape[1])
        if i in used_s or j in used_r:
            continue
        others = [scores[i, k] for k in range(scores.shape[1]) if k not in used_r and k != j]
        margin = float(scores[i, j] - max(others)) if others else 0.0
        used_s.add(i)
        used_r.add(j)
        pairs.append((i, j, float(scores[i, j]), margin))
        if len(used_s) == len(scores) or len(used_r) == scores.shape[1]:
            break
    return pairs


def lis_indices(pairs) -> list[int]:
    """Индексы (в pairs, отсортированные по scan i) наибольшей возрастающей
    подпоследовательности по позиции страницы."""
    pairs = sorted(pairs, key=lambda p: p[0])
    n = len(pairs)
    best = [1] * n
    prev = [-1] * n
    for i in range(n):
        for j in range(i):
            if pairs[j][1] < pairs[i][1] and best[j] + 1 > best[i]:
                best[i] = best[j] + 1
                prev[i] = j
    k = max(range(n), key=lambda i: best[i])
    out = []
    while k != -1:
        out.append(k)
        k = prev[k]
    return out[::-1]


def main() -> int:
    global SCANS, PAGES_HI
    import argparse
    ap = argparse.ArgumentParser(description="Карта «скан по порядку -> фолио»")
    ap.add_argument("--scans-dir", default=str(SCANS), help="папка со сканами (по умолчанию data/)")
    ap.add_argument("--pattern", default="page*.jpg", help="glob-паттерн имён сканов")
    ap.add_argument("--no-copy", action="store_true", help="не копировать в data/raw/pages_hi")
    ap.add_argument("--copy-to", default=str(PAGES_HI))
    a = ap.parse_args()
    SCANS = Path(a.scans_dir)
    PAGES_HI = Path(a.copy_to)
    OUT.mkdir(parents=True, exist_ok=True)
    text = ZL.read_text(encoding="utf-8", errors="replace")
    seq = canonical_pages(text)
    print(f"канонических страниц: {len(seq)} (например, {seq[0]}..{seq[-1]})")

    scan_files = sorted(SCANS.glob(a.pattern))
    scan_files = [p for p in scan_files if SCAN_RE.match(p.name)]
    print(f"сканов: {len(scan_files)}")

    refs = [p for p in sorted(REF_DIR.glob("*.jpg"))
            if re.fullmatch(r"\d+[rv]", p.stem) and p.stem not in EXCLUDE_REF]
    print(f"эталонов: {len(refs)}")

    # позиция страницы в канонической последовательности
    pos = {p: i for i, p in enumerate(seq)}
    ref_pos = [pos["f" + r.stem] for r in refs]

    A = np.vstack([thumb(p) for p in scan_files])
    B = np.vstack([thumb(p) for p in refs])
    scores = ncc(A, B)

    pairs = greedy_assign(scores)
    strong = []
    for i, j, s, m in pairs:
        if m > 0.03 and s > 0.3:
            strong.append((i, ref_pos[j], float(s), float(m)))
    print(f"якорей после жадного назначения: {len(pairs)}, надёжных: {len(strong)}")

    keep = lis_indices(strong)
    anchors = [strong[k] for k in keep]
    dropped = [p for p in strong if p not in anchors]
    print(f"после LIS: {len(anchors)} якорей, отброшено {len(dropped)}: "
          + ", ".join(f"{scan_files[i].name}->{seq[pos_]}" for i, pos_, _, _ in dropped))

    # сборка карты
    assign: dict[int, int] = {}          # scan index -> canonical position
    for i, pos_, _, _ in anchors:
        assign[i] = pos_
    prev_i, prev_p = -1, -1
    problems = []
    anchors_sorted = sorted(anchors)
    for k, (i, p, _, _) in enumerate(anchors_sorted):
        span_scans = list(range(prev_i + 1, i))
        span_pages = list(range(prev_p + 1, p))
        if len(span_scans) == len(span_pages):
            for s_i, s_p in zip(span_scans, span_pages):
                assign[s_i] = s_p
        elif len(span_scans) and len(span_pages):
            # нехватка или излишек сканов: раздаём по порядку, остальное — флаг
            if len(span_scans) < len(span_pages):
                step = len(span_pages) / len(span_scans)
                for t, s_i in enumerate(span_scans):
                    assign[s_i] = span_pages[min(int(t * step), len(span_pages) - 1)]
                problems.append(f"{len(span_pages) - len(span_scans)} страниц без скана в диапазоне "
                                f"{seq[prev_p + 1]}..{seq[p - 1]}")
            else:
                step = len(span_scans) / len(span_pages)
                for t, s_p in enumerate(span_pages):
                    assign[span_scans[min(int(t * step), len(span_scans) - 1)]] = s_p
                problems.append(f"{len(span_scans) - len(span_pages)} лишних сканов в диапазоне "
                                f"{seq[prev_p + 1]}..{seq[p - 1]}")
        prev_i, prev_p = i, p
    # голова и хвост
    first_i, first_p = anchors_sorted[0][0], anchors_sorted[0][1]
    tail_scans = list(range(first_i))
    tail_pages = list(range(first_p))
    if tail_scans and tail_pages:
        if len(tail_scans) <= len(tail_pages):
            for s_i, s_p in zip(tail_scans, tail_pages[-len(tail_scans):] if len(tail_scans) < len(tail_pages) else tail_pages):
                assign[s_i] = s_p
        else:
            problems.append(f"{len(tail_scans) - len(tail_pages)} сканов до первого якоря "
                            f"({scan_files[first_i].name}->{seq[first_p]})")
    last_i, last_p = anchors_sorted[-1][0], anchors_sorted[-1][1]
    rest_scans = list(range(last_i + 1, len(scan_files)))
    rest_pages = list(range(last_p + 1, len(seq)))
    if rest_scans and rest_pages:
        if len(rest_scans) <= len(rest_pages):
            for s_i, s_p in zip(rest_scans, rest_pages[:len(rest_scans)]):
                assign[s_i] = s_p
        else:
            problems.append(f"{len(rest_scans) - len(rest_pages)} сканов после последнего якоря")
    elif rest_scans:
        for s_i in rest_scans:
            problems.append(f"скан без страницы: {scan_files[s_i].name}")

    rows = []
    for i in range(len(scan_files)):
        pid = seq[assign[i]] if i in assign else None
        rows.append({"scan": scan_files[i].name, "page": pid,
                     "ncc": round(float(scores[i].max()), 3) if i in assign else None})
    pages_used = {r["page"] for r in rows if r["page"]}
    pages_without_scan = [p for p in seq if p not in pages_used]
    unassigned_scans = [r["scan"] for r in rows if not r["page"]]

    res = {
        "input": "data/page001..page213.jpg (порядок переплёта)",
        "reference": "docs/*.jpg (113 миниатюр) + канонический порядок ZL3b",
        "n_scans": len(scan_files), "n_canonical_pages": len(seq),
        "anchors_after_lis": len(anchors),
        "assigned": rows,
        "pages_without_scan": pages_without_scan,
        "unassigned_scans": unassigned_scans,
        "problems": problems,
    }
    (OUT / "pages_map.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    n_copied = 0
    if not a.no_copy:
        PAGES_HI.mkdir(parents=True, exist_ok=True)
        for i in range(len(scan_files)):
            pid = rows[i]["page"]
            if pid:
                dest = PAGES_HI / f"{pid}.jpg"
                if not dest.exists():
                    dest.write_bytes(scan_files[i].read_bytes())
                    n_copied += 1
    print(f"копий в {PAGES_HI}: +{n_copied}" + (" (--no-copy)" if a.no_copy else ""))

    md = ["# Карта сканов -> фолио (data/pageNNN.jpg)", "",
          f"Сканов: {len(scan_files)}; страниц в каноне ZL3b: {len(seq)}; "
          f"якорей после LIS: {len(anchors)}.",
          f"Сопоставлено сканов: {len(pages_used)}; без скана: {len(pages_without_scan)}; "
          f"сканов без страницы: {len(unassigned_scans)}.", ""]
    if problems:
        md += ["## Замечания", ""] + [f"- {p}" for p in problems] + [""]
    if pages_without_scan:
        md += [f"## Страницы канона без скана ({len(pages_without_scan)})", "",
               ", ".join(pages_without_scan), ""]
    if unassigned_scans:
        md += [f"## Сканы без страницы ({len(unassigned_scans)})", "",
               ", ".join(unassigned_scans), ""]
    md += ["## Полная таблица", "", "| скан | страница | NCC(max) |", "|---|---|---:|"]
    md += [f"| {r['scan']} | {r['page'] or '**?**'} | {r['ncc']} |" for r in rows]
    (OUT / "pages_map.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:14]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
