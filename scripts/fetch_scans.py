"""Постраничное скачивание сканов Войнича (Beinecke MS 408) в нужном разрешении.

Запускается ЛОКАЛЬНО у оператора (в песочнице сети к этим хостам нет):
    pip install requests
    python scripts/fetch_scans.py --width 1200 --out docs/pages_full
    python scripts/fetch_scans.py --width 4000 --out data/raw/pages_hi   # без коммита

Источники (--source):
  commons  Wikimedia Commons (API, стабилен). Полный комплект Beinecke 2016 —
           файлы 'Voynich Manuscript (N).jpg', где N — номер страницы ПЕРЕПЛЁТА,
           без стороны r/v: фолио по имени не определяется! Поэтому страницы
           комплекта сохраняются как pageNNN.jpg, а фолио расставляет
           scripts/map_scans.py (сопоставление по содержимому с эталонами).
  yale     официальный IIIF-манифест Yale Beinecke (если URI изменится — передайте
           актуальный через --manifest; ссылку можно найти на странице каталога
           https://collections.library.yale.edu/catalog/2002046 в блоке IIIF).
           Там метки канвасов содержат фолио — имена fNNr/v.jpg сразу.
  ia       произвольный item на archive.org (--item ID; имена файлов должны
           содержать номер страницы и сторону, например "..._74r.jpg")

Разрешение: --width N (ширина, px) или --full (оригинал).

Страницы: --folios all | 74 | 74r | 1-16 (только для имён, где фолио известно;
страницы комплекта Commons не фильтруются). Докачка: существующие файлы
пропускаются (--overwrite чтобы перекачать). Список без скачивания: --list.
Самопроверка парсеров без сети: --self-test.

После скачивания комплекта Commons:
    python scripts/map_scans.py --scans-dir <папка> --pattern "page*.jpg"
→ results/scans/pages_map.md с картой 'скан -> фолио' и копиями f{id}.jpg.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

try:
    import requests
except ImportError:
    print("Нужен requests: pip install requests", file=sys.stderr)
    sys.exit(2)

UA = "voynich-scan-fetcher/1.0 (research; contact via github.com/AlexGalosha/AI)"
IMG_RE = re.compile(r"(\d{1,3})\s*([rv])\b", re.IGNORECASE)
MIN_JPEG_BYTES = 20_000

YALE_MANIFESTS = [
    "https://manifests.collections.yale.edu/beinecke/2046146",
    "https://manifests.collections.yale.edu/yalebeinecke/2046146",
]


# ---------------------------------------------------------------- страницы --

def folios_from_spec(spec: str) -> list[tuple[int, str]]:
    """'all' | '74' | '74r' | '1-16' | '1-16v' -> список (номер, 'r'|'v')."""
    spec = (spec or "all").strip().lower()
    out: list[tuple[int, str]] = []
    if spec == "all":
        return [(n, s) for n in range(1, 117) for s in ("r", "v")]
    for tok in spec.split(","):
        tok = tok.strip()
        if not tok:
            continue
        m = re.fullmatch(r"(\d+)([rv]?)", tok)
        rng = re.fullmatch(r"(\d+)-(\d+)([rv]?)", tok)
        if rng:
            a, b, side = int(rng.group(1)), int(rng.group(2)), rng.group(3)
            sides = (side,) if side else ("r", "v")
            out += [(n, s) for n in range(a, b + 1) for s in sides]
        elif m:
            n, side = int(m.group(1)), m.group(2)
            out += [(n, s) for s in ((side,) if side else ("r", "v"))]
        else:
            raise ValueError(f"не понимаю лист: {tok!r}")
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq


def folio_from_name(name: str) -> tuple[int, str] | None:
    """Фолио из имени файла: '68r.jpg', 'f74v.png', 'Voynich_Manuscript_(74r).jpg'.
    Защита от деталей ('(3) f1r detail ((retouching))'): фолио должно быть
    либо всем именем, либо последней скобочной группой."""
    base = name.rsplit(".", 1)[0].strip()
    m = re.search(r"\(([^()]*)\)$", base)
    if m:
        base = m.group(1).strip()
    mm = re.fullmatch(r"[fF]?\s*(\d{1,3})\s*([rv])", base)
    return (int(mm.group(1)), mm.group(2).lower()) if mm else None


def page_num_from_name(name: str) -> int | None:
    """'Voynich Manuscript (10).jpg' -> 10: номер страницы переплёта в комплекте
    Commons Beinecke 2016 (стороны r/v в имени нет)."""
    base = name.replace("_", " ").rsplit(".", 1)[0].strip()
    m = re.fullmatch(r"[Vv]oynich [Mm]anuscript \(?(\d{1,3})\)?", base)
    return int(m.group(1)) if m else None


def label_folio(label: str) -> tuple[int, str] | None:
    """Свободный поиск фолио в IIIF-метке ('f. 13r — text' -> (13,'r'))."""
    m = IMG_RE.search(label or "")
    return (int(m.group(1)), m.group(2).lower()) if m else None


# ------------------------------------------------------------------- общее --

def fetch(session: requests.Session, url: str, dest: Path, timeout: int, retries: int) -> str:
    """Скачивает в .part, переименовывает. Возврат: 'ok' | 'skip' | 'fail: ...'."""
    if dest.exists() and dest.stat().st_size > 0:
        return "skip"
    last = "unknown"
    for attempt in range(1, retries + 1):
        try:
            with session.get(url, stream=True, timeout=timeout) as r:
                if r.status_code != 200:
                    last = f"HTTP {r.status_code}"
                    time.sleep(2 * attempt)
                    continue
                ctype = r.headers.get("content-type", "")
                if not ctype.startswith("image/"):
                    last = f"content-type {ctype}"
                    break
                tmp = dest.with_suffix(dest.suffix + ".part")
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(1 << 16):
                        f.write(chunk)
                if tmp.stat().st_size < MIN_JPEG_BYTES:
                    last = f"файл слишком мал ({tmp.stat().st_size} байт)"
                    tmp.unlink()
                    time.sleep(2 * attempt)
                    continue
                tmp.rename(dest)
                return "ok"
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
            time.sleep(2 * attempt)
    return f"fail: {last}"


def report(entries: list[dict], results: dict[str, list[str]], dry: bool) -> int:
    ok = len(results.get("downloaded", []))
    skipped = len(results.get("skipped", []))
    failed = results.get("failed", [])
    print(f"\nитог: скачано {ok}, пропущено (уже были) {skipped}, ошибок {len(failed)}")
    for line in failed:
        print("  " + line)
    if args_note := "страницы комплекта сохранены как pageNNN.jpg — фолио расставит scripts/map_scans.py":
        if any(r.startswith("page") for r in results.get("downloaded", []) + results.get("skipped", [])):
            print("  " + args_note)
    return 1 if failed else 0


# ----------------------------------------------------------------- commons --

def commons_plan(session: requests.Session, width: str) -> list[tuple]:
    """Файлы категории Commons 'Voynich manuscript' (224 файла).

    Комплект сканов Beinecke 2016 называется 'Voynich Manuscript (N).jpg' —
    N это номер страницы переплёта БЕЗ стороны (r/v), поэтому фолио по имени
    не определяется. Возврат: список (title, url). Раскладку 'страница -> фолио'
    делает scripts/map_scans.py (сопоставление по содержимому).
    """
    params: dict = {
        "action": "query", "format": "json",
        "generator": "categorymembers",
        "gcmtitle": "Category:Voynich_manuscript",
        "gcmtype": "file", "gcmlimit": "500",
        "prop": "imageinfo", "iiprop": "url|size|mime",
    }
    if width != "full":
        params["iiurlwidth"] = width
    items: list[tuple[str, str]] = []
    cont = None
    while True:
        if cont:
            params["gcmcontinue"] = cont
        r = session.get("https://commons.wikimedia.org/w/api.php", params=params, timeout=60)
        r.raise_for_status()
        data = r.json()
        for page in (data.get("query", {}).get("pages") or {}).values():
            info = (page.get("imageinfo") or [{}])[0]
            title = page.get("title", "")
            if not info.get("mime", "").startswith("image/"):
                continue
            if "voynich" not in title.lower():
                continue
            url = info.get("thumburl") if width != "full" else info.get("url")
            if url:
                items.append((title, url))
        cont = data.get("continue", {}).get("gcmcontinue")
        if not cont:
            break
    return items


# -------------------------------------------------------------------- yale --

def _label_text(label) -> str:
    if isinstance(label, str):
        return label
    if isinstance(label, dict):
        parts = []
        for v in label.values():
            if isinstance(v, list):
                parts += [x for x in v if isinstance(x, str)]
        return " ".join(parts)
    return ""


def _iiif_url(service: str, width: str) -> str:
    region, rotation, quality = "full", "0", "default"
    size = "full" if width == "full" else f"{width},"
    return f"{service.rstrip('/')}/{region}/{size}/{rotation}/{quality}.jpg"


def yale_plan(session: requests.Session, width: str, manifest_url: str | None) -> dict[tuple[int, str], str]:
    """IIIF manifest v2/v3 -> {folio: image url}. При v3 использует service.id."""
    urls = [manifest_url] if manifest_url else YALE_MANIFESTS
    doc = None
    used = None
    for u in urls:
        try:
            r = session.get(u, timeout=60)
            r.raise_for_status()
            cand = r.json()
            if cand.get("items") or cand.get("sequences"):
                doc, used = cand, u
                break
        except (requests.RequestException, ValueError) as e:
            print(f"  [{u}] недоступен: {e}", file=sys.stderr)
    if doc is None:
        raise SystemExit(
            "IIIF-манифест не найден. Откройте https://collections.library.yale.edu/catalog/2046146, "
            "найдите ссылку 'IIIF manifest' и передайте её: --manifest <URL>"
        )
    print(f"манифест: {used}")
    plan: dict[tuple[int, str], str] = {}
    canvases = []
    if doc.get("sequences"):  # IIIF v2
        for seq in doc["sequences"]:
            canvases += seq.get("canvases") or []
    else:  # IIIF v3
        for rng in doc.get("items") or []:
            canvases.append(rng)
    for canvas in canvases:
        label = _label_text(canvas.get("label"))
        folio = label_folio(label)
        if not folio:
            continue
        url = None
        if doc.get("sequences"):  # v2
            img = ((canvas.get("images") or [{}])[0].get("resource") or {})
            svc = img.get("service")
            sid = None
            if isinstance(svc, dict):
                sid = svc.get("@id")
            elif isinstance(svc, list) and svc:
                sid = svc[0].get("@id")
            url = _iiif_url(sid, width) if sid else img.get("@id")
        else:  # v3
            for anno_page in canvas.get("items") or []:
                for anno in anno_page.get("items") or []:
                    body = anno.get("body") or {}
                    svcs = body.get("service") or []
                    sid = svcs[0].get("id") if svcs else None
                    url = _iiif_url(sid, width) if sid else body.get("id")
                    break
                if url:
                    break
        if url:
            plan.setdefault(folio, url)
    return plan


# ---------------------------------------------------------------------- ia --

def ia_plan(session: requests.Session, item: str, width: str) -> dict[tuple[int, str], str]:
    """archive.org item: файлы jpg/png с номером листа в имени; --width игнорируется
    (IA отдаёт фиксированные дериваты — берём оригиналы)."""
    if width != "full":
        print("замечание: для ia разрешение фиксировано дериватами item'а (--width игнорируется)")
    r = session.get(f"https://archive.org/metadata/{quote(item)}", timeout=60)
    r.raise_for_status()
    meta = r.json()
    plan: dict[tuple[int, str], str] = {}
    for f in meta.get("files", []):
        name = f.get("name", "")
        if not name.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        folio = folio_from_name(name)
        if folio:
            plan.setdefault(folio, f"https://archive.org/download/{quote(item)}/{quote(name)}")
    return plan


# -------------------------------------------------------------------- main --

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=("commons", "yale", "ia"), default="commons")
    ap.add_argument("--width", default="1200", help="ширина px (по умолчанию 1200) или 'full'")
    ap.add_argument("--full", action="store_true", help="оригинальное разрешение (= --width full)")
    ap.add_argument("--folios", default="all")
    ap.add_argument("--out", default="data/raw/pages_hi", help="папка вывода (docs/pages_hi — для коммита)")
    ap.add_argument("--format", choices=("jpg", "png"), default="jpg")
    ap.add_argument("--manifest", help="URL IIIF-манифеста (для --source yale)")
    ap.add_argument("--item", help="ID item'а archive.org (для --source ia)")
    ap.add_argument("--list", action="store_true", help="только показать план (без скачивания)")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--delay", type=float, default=0.5, help="пауза между скачиваниями, сек")
    ap.add_argument("--timeout", type=int, default=90)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--self-test", action="store_true", help="офлайн-проверка парсеров")
    args = ap.parse_args()

    if args.self_test:
        assert folios_from_spec("1-2") == [(1, "r"), (1, "v"), (2, "r"), (2, "v")]
        assert folios_from_spec("74r") == [(74, "r")]
        assert folios_from_spec("all")[0] == (1, "r") and folios_from_spec("all")[-1] == (116, "v")
        assert folio_from_name("Voynich_Manuscript_(74r).jpg") == (74, "r")
        assert folio_from_name("f116v.png") == (116, "v")
        assert folio_from_name("68r.jpg") == (68, "r")
        assert folio_from_name("Voynich Manuscript (10).jpg") is None
        assert folio_from_name("Voynich Manuscript (3) f1r detail ((retouching)).jpg") is None
        assert page_num_from_name("Voynich Manuscript (10).jpg") == 10
        assert page_num_from_name("Voynich_Manuscript_(100).jpg") == 100
        assert page_num_from_name("Voynich manuscript (head).jpg") is None
        assert page_num_from_name("68r.jpg") is None
        assert _iiif_url("https://iiif.example/abc", "1200") == "https://iiif.example/abc/full/1200,/0/default.jpg"
        assert _iiif_url("https://iiif.example/abc", "full") == "https://iiif.example/abc/full/full/0/default.jpg"
        lab = {"en": ["f. 13r — text"]}
        assert label_folio(_label_text(lab)) == (13, "r")
        print("self-test: OK")
        return 0

    width = "full" if args.full else str(args.width)
    if width != "full" and (not width.isdigit() or int(width) < 400):
        ap.error("--width должен быть числом >= 400 или 'full'")

    session = requests.Session()
    session.headers.update({"User-Agent": UA})

    fmt = args.format
    entries: list[dict] = []   # {key: (sort_key, outname), url, folio, page}
    if args.source == "commons":
        items = commons_plan(session, width)
        n_folio = n_page = 0
        for title, url in items:
            fname = title.split(":", 1)[-1]
            folio = folio_from_name(fname)
            page = page_num_from_name(fname)
            if folio:
                entries.append({"key": (0, folio[0], 0 if folio[1] == "r" else 1),
                                "out": f"f{folio[0]}{folio[1]}.{fmt}",
                                "url": url, "folio": folio, "page": None})
                n_folio += 1
            elif page is not None:
                entries.append({"key": (1, page, 0),
                                "out": f"page{page:03d}.{fmt}",
                                "url": url, "folio": None, "page": page})
                n_page += 1
        print(f"Commons: {len(items)} файлов категории; с фолио в имени: {n_folio}, "
              f"страниц комплекта: {n_page}, прочее пропущено: {len(items) - n_folio - n_page}")
    elif args.source == "yale":
        plan_all = yale_plan(session, width, args.manifest)
        for folio, url in plan_all.items():
            entries.append({"key": (0, folio[0], 0 if folio[1] == "r" else 1),
                            "out": f"f{folio[0]}{folio[1]}.{fmt}",
                            "url": url, "folio": folio, "page": None})
    else:
        if not args.item:
            ap.error("--source ia требует --item ID")
        plan_all = ia_plan(session, args.item, width)
        for folio, url in plan_all.items():
            entries.append({"key": (0, folio[0], 0 if folio[1] == "r" else 1),
                            "out": f"f{folio[0]}{folio[1]}.{fmt}",
                            "url": url, "folio": folio, "page": None})
    entries.sort(key=lambda e: e["key"])

    wanted = set(folios_from_spec(args.folios))
    if args.folios.strip().lower() != "all" and args.source == "commons":
        folio_entries = [e for e in entries if e["folio"]]
        page_entries = [e for e in entries if e["page"]]
        print(f"предупреждение: --folios фильтрует только имена с фолио ({len(folio_entries)}); "
              f"{len(page_entries)} страниц комплекта ('Voynich Manuscript (N).jpg') не фильтруется — "
              f"скачивайте все и расставляйте фолио через scripts/map_scans.py")
        entries = [e for e in folio_entries if e["folio"] in wanted]
    missing = sorted(w for w in wanted
                     if not any(e["folio"] == w for e in entries))

    print(f"источник: {args.source} | ширина: {width} | в плане: {len(entries)} файлов")
    if missing and args.folios.strip().lower() != "all":
        print(f"фолио, не найденные по имени ({len(missing)}): " +
              ", ".join(f"f{n}{s}" for n, s in missing[:20]) + (" ..." if len(missing) > 20 else ""))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results = {"downloaded": [], "skipped": [], "failed": []}
    if args.list:
        for e in entries:
            print(f"  {e['out']}  <-  {e['url']}")
        print(f"\n{len(entries)} файлов в плане (--list показан; скачивания не было)")
        return 0
    if args.overwrite:
        for e in entries:
            p = out / e["out"]
            if p.exists():
                p.unlink()
    for i, e in enumerate(entries, 1):
        dest = out / e["out"]
        status = fetch(session, e["url"], dest, args.timeout, args.retries)
        tag = e["out"]
        if status == "ok":
            results["downloaded"].append(f"{tag}: {dest.stat().st_size // 1024} КБ")
            print(f"[{i}/{len(entries)}] {tag}: ок ({dest.stat().st_size // 1024} КБ)")
        elif status == "skip":
            results["skipped"].append(tag)
        else:
            results["failed"].append(f"{tag}: {status}")
            print(f"[{i}/{len(entries)}] {tag}: ОШИБКА — {status}")
        time.sleep(args.delay)
    return report(entries, results, dry=False)


if __name__ == "__main__":
    sys.exit(main())
