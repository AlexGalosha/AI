"""Генерирует контрольные корпуса для сравнения с рукописью.

Все корпуса: по N токенов (N = число слов в ZL3b), разбиты на строки с длинами, как в ZL3b.
Результат: data/generated/<name>_<k>.txt — по одной строке на строку корпуса, слова через пробел.
Генерируемое не коммитится (data/generated/ в .gitignore), пересоздаётся скриптом с фиксированными seed.

Контроли:
  naibbe_la / naibbe_it   — шифр Naibbe (Greshko 2025) поверх латыни / итальянского (официальный код)
  plain_la / plain_it     — сами латинские / итальянские слова без шифра (естественный текст)
  shuffle_zl              — слова ZL3b перемешаны (та же частота слов, без порядка)
  markov_zl               — глифовая цепь 2-го порядка, обученная на ZL3b (та же «локальная» статистика)
  rugg_zl                 — упрощённая модель решётки Кардано (фрагменты из ZL3b, без зависимостей)
  copymod_zl              — копирование недавнего слова с мутацией (упрощённо по Timm & Schinner)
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
# параметры copy-and-modify, выбранные калибровкой по лексике ZL3b (scripts/calibrate_copymod.py)
COPYMOD = {"window": 1000, "p_new": 0.02, "p_exact": 0.7, "p_two": 0.95}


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


def rugg_grille_words(lines_zl: list[list[str]], n_tokens: int, seed: int) -> list[str]:
    """Упрощённая модель «решётки Кардано» (Rugg 2004): слово = начало + середина* + конец,
    каждый фрагмент берётся из таблиц ZL3b; фрагменты выбираются независимо для каждого слова.
    Это НЕ точная копия метода Rugg: порядок чтения решётки и исходная таблица не воспроизведены."""
    rng = random.Random(seed)
    inits, mids, fins, lens = [], [], [], []
    for line in lines_zl:
        for w in line:
            g = glyphs_of(w)
            lens.append(len(g))
            if len(g) >= 2:
                inits.append("".join(g[:2]))
                fins.append("".join(g[-2:]))
            if len(g) >= 4:
                mids.append("".join(g[2:4]))
    out: list[str] = []
    count = 0
    while count < n_tokens:
        target = rng.choice(lens)
        w = rng.choice(inits)
        while len(glyphs_of(w)) < target - 2 and mids:
            w += rng.choice(mids)
        w = w[:max(2, target - 2)] + rng.choice(fins)
        out.append(w)
        count += 1
    return out


def copy_modify_words(lines_zl: list[list[str]], n_tokens: int, seed: int,
                      window: int = 30, p_new: float = 0.1, p_exact: float = 0.0,
                      p_two: float = 0.3) -> list[str]:
    """Копирование с мутацией (упрощённо по Timm & Schinner 2020): писец копирует слово из последних
    window слов, меняет один или два глифа (замена/вставка/удаление); с вероятностью p_new пишет новое слово
    из глифовых частот ZL3b. Параметры не подгонялись под рукопись."""
    rng = random.Random(seed)
    glyph_pool = [g for line in lines_zl for w in line for g in glyphs_of(w)]
    init = [w for line in lines_zl[:50] for w in line][:200]
    hist = list(init)
    def new_word() -> str:
        L = max(1, round(rng.gauss(4.5, 1.5)))
        return "".join(rng.choice(glyph_pool) for _ in range(L))
    while len(hist) < n_tokens + len(init):
        if rng.random() < p_new:
            hist.append(new_word())
            continue
        src = rng.choice(hist[-window:])
        if rng.random() < p_exact:          # точная копия без мутаций
            hist.append(src)
            continue
        g = glyphs_of(src)
        m = 2 if rng.random() < p_two else 1
        for _ in range(m):
            op = rng.random()
            if op < 0.6 or not g:
                if g:
                    g[rng.randrange(len(g))] = rng.choice(glyph_pool)
            elif op < 0.8:
                g.insert(rng.randrange(len(g) + 1), rng.choice(glyph_pool))
            elif len(g) > 1:
                del g[rng.randrange(len(g))]
        hist.append("".join(g) if g else new_word())
    return hist[len(init):len(init) + n_tokens]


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

    # --- упрощённая «решётка Кардано» и копирование с мутацией
    for k in range(N_CHUNKS):
        write_lines(OUT / f"rugg_zl_{k}.txt", rechunk(rugg_grille_words(zl_lines, n_tokens, SEED + 7 * k), line_lengths))
        write_lines(OUT / f"copymod_zl_{k}.txt", rechunk(copy_modify_words(zl_lines, n_tokens, SEED + 13 * k, **COPYMOD), line_lengths))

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
