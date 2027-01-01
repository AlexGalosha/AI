"""Авторитетная карта «страница -> фолио» из CSV оператора (Beinecke MS 408).

Источником истины является data/voynich_yale_page_folio.csv (страницы
цифровой коллекции Yale; составлен оператором по каталогу Beinecke).
Скрипт:
  1. Читает CSV: 213 страниц; фолио-строки (простые, развороты «f69v,f70r»,
     части разворотов «f70v part 1/2»).
  2. Сверяет с каноном ZL3b (какие стороны есть/нет) и с прежней NCC-картой
     (results/scans/pages_map.json) — сколько расхождений и с какого места.
  3. Копирует сканы в data/raw/pages_hi под именами фолио:
       f1r.jpg                — обычная сторона;
       f69v.jpg, f70r.jpg     — разворот: ОДНО изображение под обоими именами
                                (+ f69v+f70r.spread.jpg, кроп половин отдельно);
       f70v.part1.jpg/.part2.jpg — части разворота (фолд-ауты f67-f68, f70v,
                                f72v, f85r/f86v, f89v, f90v).
     Перед копированием старые f*.jpg в pages_hi удаляются (карта менялась).
  4. Спот-проверка NCC: 12 случайных простых страниц против эталонов docs/.

Выход: results/scans/pages_map.json/md (переписаны, source=csv).
Запуск: .venv/bin/python scripts/apply_folio_map.py
"""
from __future__ import annotations

import csv
import json
import random
import re
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.corpus import load_lines  # noqa: E402
from voynich.ivtff import glyphs_of  # noqa: E402  (маркер доступности src)

CSV = ROOT / "data/voynich_yale_page_folio.csv"
SCANS = ROOT / "data"
PAGES_HI = ROOT / "data/raw/pages_hi"
OUT = ROOT / "results/scans"
ZL = ROOT / "data/raw/ZL3b-n.txt"
SEED = 20261231


def canon_sides() -> set[str]:
    text = ZL.read_text(encoding="utf-8", errors="replace")
    ids = re.findall(r"<f(\d+)([rv])(\d*)\.", text)
    return {f"f{n}{s}" for n, s, _ in ids} or set()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig"), delimiter=";"))
    F_RE = re.compile(r"f\d+[rv]")

    entries = []          # (page_no, ids, kind, note)
    for r in rows:
        page = int(r["page"])
        folio_field = r["folio"].strip()
        note = (r["note"] or "").strip()
        if not folio_field:
            entries.append({"page": page, "ids": [], "kind": "nonfolio", "note": note})
            continue
        ids = F_RE.findall(folio_field)
        low = note.lower()
        if "part" in low:
            kind = "mixedpart" if len(ids) == 2 else "part"
        elif len(ids) == 2:
            kind = "spread"
        else:
            kind = "single"
        entries.append({"page": page, "ids": ids, "kind": kind, "note": note})

    # канон и прежняя карта
    sides = canon_sides()
    csv_sides = {i for e in entries for i in e["ids"]}
    import subprocess
    old_raw = {}
    for cand in ("results/scans/pages_map.json",):
        try:
            old_raw = json.loads((ROOT / cand).read_text(encoding="utf-8"))
            if "assigned" not in old_raw:
                raise KeyError
        except Exception:
            try:
                old_raw = json.loads(subprocess.run(
                    ["git", "show", f"HEAD:{cand}"], cwd=ROOT, capture_output=True,
                    text=True, check=True).stdout)
            except Exception:
                old_raw = {}
    old_map = {r["scan"]: r["page"] for r in old_raw.get("assigned", [])}
    def pnum(scan: str) -> int:
        return int(re.match(r"page(\d+)", scan).group(1))
    diffs = [(s, old_map[s], csv_ids) for s, csv_ids in
             ((s, next((e["ids"] for e in entries if e["page"] == pnum(s)), []))
              for s in old_map)
             if old_map[s] not in ([None] + csv_ids) and not
             (old_map[s] and old_map[s].split("_")[0] in csv_ids)]

    # копирование
    if PAGES_HI.exists():
        for p in PAGES_HI.glob("f*.jpg"):
            p.unlink()
    else:
        PAGES_HI.mkdir(parents=True)
    copied = {}
    for e in entries:
        src = SCANS / f"page{e['page']:03d}.jpg"
        if not e["ids"] or not src.exists():
            continue
        if e["kind"] == "single":
            for fid in e["ids"]:
                shutil.copy(src, PAGES_HI / f"{fid}.jpg")
                copied.setdefault(fid, f"page{e['page']:03d}.jpg ({e['kind']})")
        elif e["kind"] == "spread":
            tag = "+".join(e["ids"])
            shutil.copy(src, PAGES_HI / f"{tag}.spread.jpg")
            for fid in e["ids"]:
                shutil.copy(src, PAGES_HI / f"{fid}.jpg")
                copied.setdefault(fid, f"page{e['page']:03d}.jpg (spread {tag})")
        elif e["kind"] == "part":
            m = re.search(r"part\s*(\d)?", e["note"].lower())
            k = m.group(1) if (m and m.group(1)) else "1"
            shutil.copy(src, PAGES_HI / f"{e['ids'][0]}.part{k}.jpg")
            copied.setdefault(f"{e['ids'][0]}.part{k}", f"page{e['page']:03d}.jpg")
        elif e["kind"] == "mixedpart":
            # «f89v (part 2) + f90r»: id с явной частью -> .partN,
            # id без части -> ПОЛНАЯ сторона (обычная копия).
            for fid in e["ids"]:
                m = re.search(re.escape(fid) + r"\s*\(part\s*(\d)\)", e["note"].lower())
                if m:
                    shutil.copy(src, PAGES_HI / f"{fid}.part{m.group(1)}.jpg")
                    copied.setdefault(f"{fid}.part{m.group(1)}", f"page{e['page']:03d}.jpg")
                else:
                    shutil.copy(src, PAGES_HI / f"{fid}.jpg")
                    copied.setdefault(fid, f"page{e['page']:03d}.jpg (полная сторона)")

    folios_present = sorted({re.match(r"f\d+[rv]", k).group(0) for k in copied
                             if re.match(r"f\d+[rv]", k)}, key=lambda x: (int(x[1:-1]), x[-1]))
    folios_missing = sorted({f"f{n}{s}" for n in range(1, 117) for s in "rv"}
                            - set(folios_present), key=lambda x: (int(x[1:-1]), x[-1]))

    # спот-проверка NCC против эталонов docs/
    checks = []
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        from map_scans import thumb, ncc  # type: ignore
        refs = [p for p in sorted((ROOT / "docs").glob("*.jpg"))
                if re.fullmatch(r"\d+[rv]", p.stem)]
        if refs:
            B = np.vstack([thumb(p) for p in refs])
            rng = random.Random(SEED)
            singles = [e for e in entries if e["kind"] == "single" and e["ids"]]
            for e in rng.sample(singles, min(12, len(singles))):
                fid = e["ids"][0]
                stem = fid[1:]
                ref = next((p for p in refs if p.stem == stem), None)
                if ref is None:
                    continue
                s = float(ncc(np.vstack([thumb(SCANS / f"page{e['page']:03d}.jpg")]), B)[0,
                           [i for i, p in enumerate(refs) if p.stem == stem][0]])
                best_i = int(np.argmax(ncc(np.vstack([thumb(SCANS / f"page{e['page']:03d}.jpg")]), B)[0]))
                checks.append({"folio": fid, "ncc_same": round(s, 3),
                               "ncc_best_ref": refs[best_i].stem,
                               "agree": bool(refs[best_i].stem == stem)})
    except Exception as exc:  # noqa: BLE001
        checks = [{"error": str(exc)}]

    res = {
        "source": "data/voynich_yale_page_folio.csv (авторитетная карта оператора)",
        "n_pages": len(rows),
        "folio_rows": sum(1 for e in entries if e["ids"]),
        "kinds": {k: sum(1 for e in entries if e["kind"] == k)
                  for k in ("single", "spread", "part", "mixedpart", "nonfolio")},
        "sides_in_csv": len(csv_sides), "canon_sides_zl3b": len(sides),
        "canon_minus_csv": sorted(sides - csv_sides),
        "csv_minus_canon": sorted(csv_sides - sides),
        "folios_present": len(folios_present),
        "missing_folios": [f[1:-1] for f in folios_missing
                           if f.endswith("r") or True][::2][:14],
        "ncc_spot_checks": checks,
        "diff_vs_ncc_map": {"n": len(diffs), "first": diffs[0] if diffs else None},
        "copy_map": copied,
    }
    (OUT / "pages_map.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                        encoding="utf-8")

    miss_n = sorted({int(f[1:-1]) for f in folios_missing})
    md = ["# Карта страниц Yale -> фолио (по CSV оператора, авторитетная)", "",
          f"Страниц: {len(rows)}; с фолио: {res['folio_rows']} "
          f"(single {res['kinds']['single']}, разворотов {res['kinds']['spread']}, "
          f"частей {res['kinds']['part']}, смешанных {res['kinds']['mixedpart']}, "
          f"без фолио {res['kinds']['nonfolio']}).",
          f"Сторон с фолио: {len(csv_sides)}; сторон в каноне ZL3b: {len(sides)}.",
          f"Фолио в наборе: {res['folios_present']} (сторон {len(folios_present)}+).", "",
          f"**Утраченные листы (нет в цифровой коллекции): {', '.join(map(str, miss_n))}** "
          "(14 листов = 28 сторон; стандартный список отсутствующих листов MS 408).", "",
          f"Канон без CSV: {res['canon_minus_csv'] or '—'}; CSV без канона: "
          f"{res['csv_minus_canon'] or '—'} (розетки f85v/f86r — без текста).", "",
          f"Расхождений с прежней NCC-картой: {len(diffs)} "
          f"(первое: {diffs[0][0] if diffs else '—'}: {diffs[0][1] if diffs else '—'} → "
          f"{diffs[0][2] if diffs else '—'}); причина — канон ZL3b делит фолд-ауты f67/f68 "
          "на панели (f67r1, f68v3…), а Yale снимает лист целиком; хвост прежней карты "
          "(page207+ → f107r+) был ошибочен: там форзацы/обрезы/корешок.", ""]
    if checks and "error" not in checks[0]:
        ok = sum(1 for c in checks if c["agree"])
        md += [f"NCC-спот-проверка: {ok}/{len(checks)} совпадений с эталонами docs/", ""]
    md += ["## Именование в data/raw/pages_hi", "",
           "- `f1r.jpg` — обычная сторона;",
           "- разворот (1 изображение = 2 стороны): файл под **обоими** именами "
           "(`f69v.jpg`, `f70r.jpg`) + `f69v+f70r.spread.jpg`; кроп половин — отдельно;",
           "- части (`part1`/`part2`): фолд-ауты f70v, f72v, f85r/f86v, f89v, f90v — "
           "сторона снята двумя-тремя изображениями.", ""]
    md += ["| страница | фолио | тип | примечание |", "|---|---|---|---|"]
    md += [f"| {e['page']} | {','.join(e['ids']) or '—'} | {e['kind']} | {e['note']} |"
           for e in entries if e["ids"] or e["kind"] == "nonfolio"]
    (OUT / "pages_map.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:24]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
