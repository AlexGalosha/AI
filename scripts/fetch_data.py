"""Скачивает транскрипции Войнича в data/raw/ и проверяет SHA-256 по data/manifest.tsv.

Прямые ссылки на voynich.nu и raw.githubusercontent.com из песочницы недоступны, поэтому файлы
берутся через git clone открытых зеркал (github.com): noah-chelednik/voynich-data (ZL, IT, RF, VT, CD, FG, GC)
и lobsterflo/voynich-manuscript (LSI). Файлы в git не коммитятся (см. .gitignore).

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


def main() -> int:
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
