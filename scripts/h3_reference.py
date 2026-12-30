"""H3 (docs/HYPOTHESES.md): эталон для лексики естественного текста XV века.

Источник: ProMeText multilingual-segmentation-dataset (CC BY-NC-SA 4.0, только для исследования;
тексты не в git). Датировки в корпусе не заданы, поэтому выбраны тексты по автору и имени файла:
  Италия: Alberti (1404–1472), Arienti (ок. 1440–1520; Gynevera 1483, Novelle 1483).
  Латынь: Poggio Bracciolini (1380–1459), Beccadelli (1394–1471), Alberti (De porcaria).
Датировки взяты из общих справочных сведений об авторах и требуют проверки по первоисточнику.

Сравнение: TTR, hapax, длина слова при N=5000 и полном объёме. Токены — строчные буквы
(вариант орфографии в эталоне не нормализован, поэтому сравнение только ориентировочное).
Выход: results/h3/reference.md и .json
"""
from __future__ import annotations

import json
import re
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/external/ProMeText-segmentation/data/training_data/raw"
OUT = ROOT / "results" / "h3"
FILES = {
    "it": ["Alberti_theogenius_s15.txt", "alberti_ecatonfilea.txt", "alberti_profugiorum.txt",
           "arienti_novelle.txt", "Gyneveradonne_arienti.txt"],
    "la": ["poggio_Facetiae.txt", "Beccadelli_alphonsiregis.txt", "alberti_deporcaria.txt"],
}
N = 5000
WORD = re.compile(r"[a-zàèéìíòóùúçñ]+")


def tokens(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace").lower()
    return WORD.findall(text)


def stats(toks: list[str]) -> dict:
    c = Counter(toks)
    n = len(toks)
    return {"tokens": n, "types": len(c), "ttr": round(len(c) / n, 4),
            "hapax_share": round(sum(1 for v in c.values() if v == 1) / len(c), 4),
            "mean_word_len": round(statistics.mean(len(t) for t in toks), 2)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for lang, names in FILES.items():
        for name in names:
            toks = tokens(SRC / lang / name)
            rows.append({"lang": lang, "file": name, "full": stats(toks),
                         "first_N": stats(toks[:N]) if len(toks) >= N else None})
    (OUT / "reference.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    L = ["# H3: эталон лексики XV века (ориентировочно)", "",
         "Датировки по авторам, не по каталогу. Орфография не нормализована. См. docstring скрипта.", "",
         "| Язык | Файл | Токены | TTR (всё) | Hapax (всё) | Длина слова | TTR (N=5000) | Hapax (N=5000) |",
         "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        f, p = r["full"], r["first_N"]
        L.append(f"| {r['lang']} | {r['file']} | {f['tokens']} | {f['ttr']:.3f} | {f['hapax_share']:.3f} | "
                 f"{f['mean_word_len']:.2f} | " + (f"{p['ttr']:.3f} | {p['hapax_share']:.3f} |" if p else "— | — |"))
    text = "\n".join(L) + "\n"
    (OUT / "reference.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
