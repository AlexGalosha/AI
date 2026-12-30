"""Скачивает транскрипции Войнича в data/raw/ и проверяет SHA-256 по data/manifest.tsv.

Прямые ссылки на voynich.nu и raw.githubusercontent.com из песочницы недоступны, поэтому файлы
берутся через git clone открытых зеркал (github.com): noah-chelednik/voynich-data (ZL, IT, RF, VT, CD, FG, GC)
и lobsterflo/voynich-manuscript (LSI). Файлы в git не коммитятся (см. .gitignore).

Скан Yale (117 МБ) хранится в GitHub Release (вне git). Для его загрузки:
  python scripts/fetch_data.py --scan
Нужен установленный и авторизованный `gh`. Файл сохраняется как data/raw/beinecke-ms408-yale.pdf,
проверяется по размеру (118428581 байт).

Запуск:  python scripts/fetch_data.py
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.tsv"

MIRRORS = {
    "https://github.com/noah-chelednik/voynich-data.git": "data_sources/cache",
    "https://github.com/lobsterflo/voynich-manuscript.git": "resources",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_manifest() -> dict[str, str]:
    out = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, digest = line.split("\t")[:2]
        out[name] = digest
    return out


SCAN_REPO = "AlexGalosha/AI"
SCAN_TAG = "2002046"
SCAN_ASSET = "2002046.pdf"
SCAN_LOCAL = "beinecke-ms408-yale.pdf"
SCAN_SIZE = 118428581


def fetch_scan() -> int:
    """Скачивает скан из GitHub Release через gh и проверяет размер."""
    dest = RAW / SCAN_LOCAL
    if dest.exists() and dest.stat().st_size == SCAN_SIZE:
        print(f"OK       {SCAN_LOCAL} (уже есть)")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["gh", "release", "download", SCAN_TAG, "--repo", SCAN_REPO,
                            "--pattern", SCAN_ASSET, "--dir", tmp], capture_output=True, text=True)
        if r.returncode != 0:
            print("Не удалось скачать скан:", r.stderr.strip()[:300])
            return 1
        src = Path(tmp) / SCAN_ASSET
        size = src.stat().st_size
        if size != SCAN_SIZE:
            print(f"BADSIZE  {size} != {SCAN_SIZE}")
            return 1
        RAW.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), dest)
    print(f"OK       {SCAN_LOCAL} ({SCAN_SIZE} байт)")
    return 0


def main() -> int:
    if "--scan" in sys.argv:
        return fetch_scan()
    RAW.mkdir(parents=True, exist_ok=True)
    expected = read_manifest()
    with tempfile.TemporaryDirectory() as tmp:
        for url, subdir in MIRRORS.items():
            dest = Path(tmp) / url.rstrip("/").split("/")[-1]
            subprocess.run(["git", "clone", "-q", "--depth", "1", url, str(dest)], check=True)
            for src in (dest / subdir).glob("*.txt"):
                if src.name in expected:
                    shutil.copy2(src, RAW / src.name)
            for src in (dest / subdir).glob("*.md"):
                shutil.copy2(src, RAW / f"NOTICE_{dest.name}.md")

    bad = 0
    for name, digest in expected.items():
        p = RAW / name
        if not p.exists():
            print(f"MISSING  {name}")
            bad += 1
            continue
        ok = sha256(p) == digest
        print(f"{'OK     ' if ok else 'BADHASH'}  {name}")
        bad += 0 if ok else 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
