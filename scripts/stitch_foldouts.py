"""Сшивка частей фолд-аутов и инвентарь панелей ZL3b.

Части (f70v.part1/2 и др.) — верхняя и нижняя половины одного высокого листа
(ширина 1000 у всех). Скрипт:
  1. Для каждой стороны с part1+part2 ищет вертикальное перекрытие: NCC нижней
     полосы part1 по верхней зоне part2; при сильном пике — стыковка с
     перекрытием, иначе прямая стыковка (butt join).
  2. Сохраняет {id}.full.jpg в data/raw/pages_hi + {id}_full.png предпросмотр
     в results/scans/.
  3. Инвентарь: для каждого фолд-аута — число панелей/локусов в ZL3b
     (f67r1, f68v3 и т.п.) против числа изображений у Yale.

Выход: results/scans/foldouts.{json,md}
Запуск: .venv/bin/python scripts/stitch_foldouts.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
HI = ROOT / "data/raw/pages_hi"
OUT = ROOT / "results/scans"
ZL = ROOT / "data/raw/ZL3b-n.txt"

PAIRS = ["f70v", "f72v"]   # проверено визуально: кадры разрезаны посередине контента
# Остальные «part» у Yale — альтернативные снимки (сложенное состояние тетради,
# детали), НЕ вертикальные продолжения: часть2 показывает целый раскрытый разворот.
UNVERIFIED = {
    "f85r": "part2 = снимок сложенного листа (розетки/панели рядом); сегментность не подтверждена",
    "f86v": "part1 = тот же снимок сложенного листа; сегментность не подтверждена",
    "f89v": "part2 = целый раскрытый разворот (несколько листов рядом)",
    "f101v": "part2 = целый раскрытый разворот (несколько листов рядом)",
    "f102v": "обе части выглядят самостоятельными полными кадрами",
}
SINGLES = {"f90v": "part1 (вторая часть отсутствует в коллекции)"}
SEARCH = 160          # макс. перекрытие, px (по исходному масштабу)
BAND = 120            # высота нижней полосы part1 для сопоставления
TH_W = 400            # ширина уменьшенного изображения для NCC


def gray(im: Image.Image) -> np.ndarray:
    a = np.asarray(im.convert("L"), dtype=np.float64)
    return (a - a.mean()) / (a.std() + 1e-9)


def find_overlap(p1: Path, p2: Path) -> dict:
    """Ищет перекрытие: нижняя полоса p1 в верхней зоне p2."""
    a1 = Image.open(p1)
    a2 = Image.open(p2)
    if a1.width != a2.width:
        a2 = a2.resize((a1.width, int(a2.height * a1.width / a2.width)), Image.LANCZOS)
    w = TH_W
    s1 = gray(a1.resize((w, int(a1.height * w / a1.width)), Image.LANCZOS))
    s2 = gray(a2.resize((w, int(a2.height * w / a2.width)), Image.LANCZOS))
    scale = a1.width / w
    band_h = max(24, int(BAND / scale))
    band = s1[-band_h:]
    max_off = max(10, int(SEARCH / scale))
    best = (-2.0, 0)
    for off in range(0, min(max_off, s2.shape[0] - band_h)):
        win = s2[off:off + band_h]
        c = float((band * win).mean())
        if c > best[0]:
            best = (c, off)
    return {"ncc": round(best[0], 3), "offset_small": best[1],
            "overlap_px": int(best[1] * scale), "scale": round(scale, 3)}


def stitch(p1: Path, p2: Path, overlap_px: int, min_ncc: float) -> dict:
    a1, a2 = Image.open(p1), Image.open(p2)
    if overlap_px > 30 and min_ncc > 0.25:
        canvas = Image.new("RGB", (a1.width, a1.height + a2.height - overlap_px), "white")
        canvas.paste(a1, (0, 0))
        canvas.paste(a2, (0, a1.height - overlap_px))
        method = f"overlap {overlap_px}px"
    else:
        canvas = Image.new("RGB", (a1.width, a1.height + a2.height), "white")
        canvas.paste(a1, (0, 0))
        canvas.paste(a2, (0, a1.height))
        method = "butt join"
    return {"image": canvas, "method": method,
            "height": canvas.height, "width": canvas.width}


def zl_panels() -> dict[str, list[str]]:
    """Локусы ZL3b: {f70v: [f70v1, ...]} (панель/абзац)."""
    text = ZL.read_text(encoding="utf-8", errors="replace")
    out: dict[str, list[str]] = {}
    for n, s, k in re.findall(r"<f(\d+)([rv])(\d*)\.", text):
        pid = f"f{n}{s}"
        if k:
            out.setdefault(pid, [])
            loc = f"{pid}{k}"
            if loc not in out[pid]:
                out[pid].append(loc)
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    panels = zl_panels()
    rows = []
    for fid in PAIRS:
        p1, p2 = HI / f"{fid}.part1.jpg", HI / f"{fid}.part2.jpg"
        if not p1.exists() or not p2.exists():
            rows.append({"folio": fid, "error": "нет файлов частей"})
            continue
        ov = find_overlap(p1, p2)
        st = stitch(p1, p2, ov["overlap_px"], ov["ncc"])
        dest = HI / f"{fid}.full.jpg"
        st["image"].save(dest, quality=92)
        prev = OUT / f"{fid}_full.png"
        pv = st["image"].copy()
        pv.thumbnail((520, 1100), Image.LANCZOS)
        pv.save(prev)
        loci = panels.get(fid, [])
        rows.append({"folio": fid, "method": st["method"], "ncc": ov["ncc"],
                     "overlap_px": ov["overlap_px"],
                     "stitched": f"{st['width']}x{st['height']}",
                     "zl_loci": len(loci), "zl_loci_ids": ",".join(loci) or "—",
                     "preview": str(prev.relative_to(ROOT))})
    for fid, note in SINGLES.items():
        src = HI / f"{fid}.part1.jpg"
        if src.exists():
            im = Image.open(src)
            im.save(HI / f"{fid}.full.jpg", quality=92)
            loci = panels.get(fid, [])
            rows.append({"folio": fid, "method": "без сшивки (единственная часть)",
                         "ncc": None, "overlap_px": None,
                         "stitched": f"{im.width}x{im.height}",
                         "zl_loci": len(loci), "zl_loci_ids": ",".join(loci) or "—",
                         "note": note})
    unv_rows = []
    for fid, note in UNVERIFIED.items():
        # убрать возможные ошибочные сшивки прошлых прогонов
        (HI / f"{fid}.full.jpg").unlink(missing_ok=True)
        loci = panels.get(fid, [])
        parts = sorted(p.name for p in HI.glob(f"{fid}.part*.jpg"))
        unv_rows.append({"folio": fid, "zl_loci": len(loci),
                         "zl_loci_ids": ",".join(loci) or "—",
                         "parts": parts, "reason": note})
    # фолд-ауты без частей (сняты целиком)
    whole = ["f67r", "f67v", "f68r", "f68v"]
    whole_rows = [{"folio": f, "zl_loci": len(panels.get(f, [])),
                   "zl_loci_ids": ",".join(panels.get(f, [])) or "—",
                   "yale": "1 изображение (лист целиком)"} for f in whole]

    res = {"pairs": rows, "whole_foldouts": whole_rows, "unverified_parts": unv_rows}
    (OUT / "foldouts.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    md = ["# Фолд-ауты: сшивка частей и панели ZL3b", "",
          "Части Yale («part1/part2») — в большинстве случаев НЕ вертикальные",
          "продолжения, а альтернативные снимки (сложенное состояние листа,",
          "детали). Сшивка выполняется только там, где разрез кадров проходит",
          "ПО СЕРЕДИНЕ контента (проверено визуально).", "",
          "## Проверенные вертикальные сегменты (сшито)", "",
          "| сторона | сшивка | NCC | перекрытие | итог, px | панелей ZL3b | локусы |",
          "|---|---|---:|---:|---|---:|---|"]
    for r in rows:
        md.append(f"| {r['folio']} | {r['method']} | {r.get('ncc')} | {r.get('overlap_px')} | "
                  f"{r['stitched']} | {r['zl_loci']} | `{r['zl_loci_ids'][:60]}` |")
    md += ["", "## «Части», не являющиеся сегментами (сшивка НЕ выполнялась)", "",
           "| сторона | панелей ZL3b | файлы-части | причина |", "|---|---:|---|---|"]
    for r in unv_rows:
        md.append(f"| {r['folio']} | {r['zl_loci']} | {', '.join(r['parts']) or '—'} | {r['reason']} |")
    md += ["", "## Единственная часть", "",
           "| сторона | панелей ZL3b | примечание |", "|---|---:|---|"]
    for r in rows:
        if r["folio"] in SINGLES:
            md.append(f"| {r['folio']} | {r['zl_loci']} | {SINGLES[r['folio']]} |")
    md += ["", "## Фолд-ауты, снятые целиком", "",
           "| сторона | панелей ZL3b | локусы | Yale |", "|---|---:|---|---|"]
    for r in whole_rows:
        md.append(f"| {r['folio']} | {r['zl_loci']} | `{r['zl_loci_ids'][:60]}` | {r['yale']} |")
    md += ["", "Итог: текст фолд-аутов в ZL3b размечен по ПАНЕЛЯМ (f67r1, f68v3, f86v3…),",
           "число которых не равно числу изображений Yale. Для сличения текста с",
           "изображением нужна ручная разметка координат панелей по сшитым/полным",
           "кадрам; альтернативные снимки сложенного состояния для локусной привязки",
           "использовать нельзя."]
    (OUT / "foldouts.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
