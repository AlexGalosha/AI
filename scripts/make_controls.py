"""Генерирует контрольные корпуса для сравнения с рукописью.

Все корпуса: по N токенов (N = число слов в ZL3b), разбиты на строки с длинами, как в ZL3b.
Результат: data/generated/<name>_<k>.txt — по одной строке на строку корпуса, слова через пробел.
Генерируемое не коммитится (data/generated/ в .gitignore), пересоздаётся скриптом с фиксированными seed.

Контроли:
  naibbe_la / naibbe_it   — шифр Naibbe (Greshko 2025) поверх латыни / итальянского (официальный код)
  plain_la / plain_it     — сами латинские / итальянские слова без шифра (естественный текст)
  shuffle_zl              — слова ZL3b перемешаны (та же частота слов, без порядка)
  markov_zl               — глифовая цепь 2-го порядка, обученная на ZL3b (та же «локальная» статистика)
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402
from voynich.metrics import rechunk, take_tokens  # noqa: E402

NAIBBE_DIR = ROOT / "data" / "external" / "naibbe-cipher"
UD = ROOT / "data" / "external"
OUT = ROOT / "data" / "generated"
N_CHUNKS = 5
SEED = 20261230


def conllu_sentences(path_glob: str) -> list[str]:
    import glob
    sents = []
    for p in sorted(glob.glob(path_glob)):
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if line.startswith("# text ="):
                sents.append(line.split("=", 1)[1].strip())
    return sents


def plain_words(sents: list[str]) -> list[list[str]]:
    """Слова предложений: нижний регистр, только буквы (диакритика снимается), как в шифровке."""
    out = []
    for s in sents:
        ws = []
        for w in re.findall(r"\w+", s):
            w2 = unicodedata.normalize("NFD", w.lower())
            w2 = "".join(c for c in w2 if unicodedata.category(c) != "Mn" and c.isalpha())
            if w2:
                ws.append(w2)
        if ws:
            out.append(ws)
    return out


def naibbe_tokens(sents: list[str], n_tokens: int, nb, rng_seed: int) -> list[str]:
    import random as _r
    _r.seed(rng_seed)
    toks: list[str] = []
    for s in sents:
        clean = nb.clean_line(s)
        if not clean:
            continue
        enc = nb.encrypt_naibbe(clean, nb.naibbe_tables, nb.placeholder_to_glyph, use_78=nb.USE_78_CARD_DECK)
        toks.extend(enc)
        if len(toks) >= n_tokens:
            break
    return toks[:n_tokens]


def write_lines(path: Path, lines: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(" ".join(l) for l in lines) + "\n", encoding="utf-8")


def markov_words(lines_zl: list[list[str]], n_tokens: int, seed: int) -> list[list[str]]:
    """Глифовая цепь 2-го порядка (контекст 2 глифа), обучена на словах ZL3b."""
    rng = random.Random(seed)
    trans: dict[tuple, list[str]] = defaultdict(list)
    starts: list[tuple] = []
    for line in lines_zl:
        for w in line:
            g = ["^", "^"] + glyphs_of(w) + ["$"]
            starts.append((g[0], g[1]))
            for i in range(2, len(g)):
                trans[(g[i - 2], g[i - 1])].append(g[i])
    out_words: list[str] = []
    count = 0
    while count < n_tokens:
        ctx = ("^", "^")
        glyphs: list[str] = []
        while True:
            nxt = rng.choice(trans[ctx])
            if nxt == "$":
                break
            glyphs.append(nxt)
            ctx = (ctx[1], nxt)
            if len(glyphs) > 30:
                break
        if not glyphs:
            continue
        out_words.append("".join(glyphs))
        count += 1
    lens = [len(l) for l in lines_zl]
    return rechunk(out_words, lens)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    loci = load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")
    zl_lines = [words_of(l.text) for l in loci]
    zl_lines = [l for l in zl_lines if l]
    n_tokens = sum(len(l) for l in zl_lines)
    line_lengths = [len(l) for l in zl_lines]
    print("ZL3b: lines", len(zl_lines), "tokens", n_tokens)

    meta = {"n_tokens": n_tokens, "chunks": N_CHUNKS, "seed": SEED}

    # --- рукопись и её перемешивание
    write_lines(OUT / "zl3b.txt", zl_lines)
    rng = random.Random(SEED)
    flat = [w for l in zl_lines for w in l]
    for k in range(N_CHUNKS):
        rng.shuffle(flat)
        write_lines(OUT / f"shuffle_zl_{k}.txt", rechunk(list(flat), line_lengths))

    # --- Markov на ZL
    for k in range(N_CHUNKS):
        write_lines(OUT / f"markov_zl_{k}.txt", markov_words(zl_lines, n_tokens, SEED + k))

    # --- Naibbe и естественный текст: разные непересекающиеся блоки предложений
    sys.path.insert(0, str(NAIBBE_DIR))
    cwd = os.getcwd()
    os.chdir(NAIBBE_DIR)
    import naibbe_v2 as nb  # noqa: E402
    os.chdir(cwd)

    for lang, glob in [("la", str(UD / "UD_Latin-PROIEL" / "*.conllu")),
                       ("it", str(UD / "UD_Italian-ISDT" / "*.conllu"))]:
        sents = conllu_sentences(glob)
        # все предложения; для каждого блока — свой отрезок
        pointer = 0
        for k in range(N_CHUNKS):
            block: list[str] = []
            # набираем предложения, пока блок не даст нужное число токенов (с запасом)
            seed = SEED + 100 * k + (0 if lang == "la" else 50)
            start = pointer
            toks: list[str] = []
            import random as _r
            _r.seed(seed)
            while len(toks) < n_tokens:
                if pointer >= len(sents):
                    raise SystemExit(f"недостаточно текста для блока {k} ({lang})")
                s = sents[pointer]
                pointer += 1
                clean = re.sub(r"[^a-z]", "", nb.clean_line(s))  # только латиница: греческое и прочее не шифруем
                if not clean:
                    continue
                toks.extend(nb.encrypt_naibbe(clean, nb.naibbe_tables, nb.placeholder_to_glyph,
                                              use_78=nb.USE_78_CARD_DECK))
            toks = toks[:n_tokens]
            write_lines(OUT / f"naibbe_{lang}_{k}.txt", rechunk(toks, line_lengths))
            meta[f"naibbe_{lang}_{k}_sentences"] = [start, pointer]

    # Естественный текст: непересекающиеся окна по N слов из общего потока слов корпуса.
    for lang, glob in [("la", str(UD / "UD_Latin-PROIEL" / "*.conllu")),
                       ("it", str(UD / "UD_Italian-ISDT" / "*.conllu"))]:
        flat = [w for ws in plain_words(conllu_sentences(glob)) for w in ws]
        step = len(flat) // N_CHUNKS
        if step < n_tokens:
            raise SystemExit(f"plain_{lang}: окна пересекаются (слов {len(flat)}, нужно {N_CHUNKS}*{n_tokens})")
        for k in range(N_CHUNKS):
            words = flat[k * step: k * step + n_tokens]
            write_lines(OUT / f"plain_{lang}_{k}.txt", rechunk(words, line_lengths))
            meta[f"plain_{lang}_{k}_word_span"] = [k * step, k * step + n_tokens]
        meta[f"plain_{lang}_total_words"] = len(flat)

    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("done:", sorted(p.name for p in OUT.glob("*.txt")))


if __name__ == "__main__":
    main()
