"""Все контроли и рукопись при заданном объёме N токенов (сравнение «яблоки с яблоками»).

Для N: рукопись — среднее по непересекающимся окнам ZL3b длиной N (как и контроли);
контроли — по chunks вариантам: naibbe_la/it, plain_la/it, shuffle_zl, markov_zl (k=2, с пробелами
и без), rugg_zl, copymod_zl. Для N<10000 берём 20 вариантов (оценка стабильнее), иначе 5.

Запуск:  python scripts/length_matched.py 5000   |   python scripts/length_matched.py 39017
Выход: results/controls/n<N>/metrics.json, summary.md
"""
from __future__ import annotations

import json
import os
import random
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voynich.ivtff import glyphs_of, load_ivtff, words_of  # noqa: E402
from voynich.metrics import metrics, rechunk  # noqa: E402
import make_controls as mc  # noqa: E402
import mechanism_tests as mech  # noqa: E402

KEYS = ["ttr", "mattr_500", "hapax_share_of_types", "zipf_slope_top1000", "mean_word_glyphs",
        "word_len_entropy_bits", "word_entropy_bits", "word_cond_entropy_bits_H(w|prev)",
        "glyph_entropy_bits", "glyph_cond_entropy_bits_H(g|prev)", "cond_yq_ratio", "junction_yq_ratio"]


def windows(lines: list[list[str]], n: int, k: int) -> list[list[list[str]]]:
    """k окон по n токенов из потока строк; окна смещены, но могут быть короче, если текста мало."""
    flat_lines = lines
    total = sum(len(l) for l in lines)
    step = max(1, (total - n) // max(1, k - 1)) if k > 1 else 0
    out = []
    for i in range(k):
        start_tok = min(i * step, max(0, total - n))
        acc = 0
        taken: list[list[str]] = []
        for l in flat_lines:
            if acc + len(l) <= start_tok:
                acc += len(l)
                continue
            if acc < start_tok:
                l = l[start_tok - acc:]
                acc = start_tok
            need = n - sum(len(x) for x in taken)
            if need <= 0:
                break
            taken.append(l[:need])
            acc += len(l)
        out.append(taken)
    return out


def main() -> None:
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    K = 20 if N < 10000 else 5
    out_dir = ROOT / "results" / "controls" / f"n{N}"
    out_dir.mkdir(parents=True, exist_ok=True)

    zl_lines = [l for l in ([words_of(x.text) for x in load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")]) if l]
    line_lengths = [len(l) for l in zl_lines]
    # --- рукопись: окна ZL3b
    zl_wins = windows(zl_lines, N, K)
    zl_runs = [metrics(w, glyphs_of) for w in zl_wins if sum(len(l) for l in w) >= N * 0.95]
    zl_stat = {k: round(statistics.mean(r[k] for r in zl_runs), 4) for k in KEYS if zl_runs[0].get(k) is not None}
    zl_sd = {k: round(statistics.stdev(r[k] for r in zl_runs), 4) for k in KEYS if zl_runs[0].get(k) is not None}

    results: dict = {"N": N, "chunks": K, "ZL3b": {"mean": zl_stat, "sd": zl_sd}, "controls": {}}

    def add(name: str, runs: list[dict], desc: str) -> None:
        st = {}
        for k in KEYS:
            vals = [r[k] for r in runs if r.get(k) is not None]
            if len(vals) < 2:
                continue
            mu, sd = statistics.mean(vals), statistics.stdev(vals)
            z = (zl_stat.get(k, 0) - mu) / sd if sd > 0 and k in zl_stat else None
            st[k] = {"mean": round(mu, 4), "sd": round(sd, 4), "z_zl": round(z, 2) if z is not None else None}
        results["controls"][name] = {"description": desc, "stats": st, "n_variants": len(runs)}

    # --- шифр Naibbe и естественный текст (блоки предложений; окна из общего потока слов)
    nb_dir = ROOT / "data" / "external" / "naibbe-cipher"
    cwd = os.getcwd()
    os.chdir(nb_dir)
    sys.path.insert(0, str(nb_dir))
    import naibbe_v2 as nb  # noqa: E402
    os.chdir(cwd)
    for lang, glob in [("la", str(ROOT / "data" / "external" / "UD_Latin-PROIEL" / "*.conllu")),
                       ("it", str(ROOT / "data" / "external" / "UD_Italian-ISDT" / "*.conllu"))]:
        sents = mc.conllu_sentences(glob)
        ptr = 0
        runs = []
        for k in range(K):
            random.seed(mc.SEED + 100 * k + (0 if lang == "la" else 50))
            toks = []
            while len(toks) < N:
                if ptr >= len(sents):
                    break
                clean = re.sub(r"[^a-z]", "", nb.clean_line(sents[ptr]))
                ptr += 1
                if clean:
                    toks.extend(nb.encrypt_naibbe(clean, nb.naibbe_tables, nb.placeholder_to_glyph,
                                                  use_78=nb.USE_78_CARD_DECK))
            if len(toks) < N:
                break
            runs.append(metrics(rechunk(toks[:N], line_lengths), glyphs_of))
        add(f"naibbe_{lang}", runs, f"Naibbe поверх {'латыни' if lang=='la' else 'итальянского'} (блоки предложений)")

        flat = [w for ws in mc.plain_words(sents) for w in ws]
        step = len(flat) // K
        runs = []
        for k in range(K):
            words = flat[k * step: k * step + N]
            if len(words) < N:
                break
            runs.append(metrics(rechunk(words, line_lengths), list))
        add(f"plain_{lang}", runs, f"естественный {'латинский' if lang=='la' else 'итальянский'} текст (буквы)")

    # --- контроли на основе ZL3b
    rng = random.Random(mc.SEED)
    flat_zl = [w for l in zl_lines for w in l]
    runs = []
    for k in range(K):
        rng.shuffle(flat_zl)
        runs.append(metrics(rechunk(list(flat_zl[:N]), line_lengths), glyphs_of))
    add("shuffle_zl", runs, "слова ZL3b перемешаны")

    runs = [metrics(mc.markov_words(zl_lines, N, mc.SEED + k), glyphs_of) for k in range(K)]
    add("markov_zl (k=2, слово)", runs, "глифовая цепь 2-го порядка внутри слов")

    runs = [metrics(rechunk(mc.rugg_grille_words(zl_lines, N, mc.SEED + 7 * k), line_lengths), glyphs_of) for k in range(K)]
    add("rugg_zl", runs, "упрощённая решётка Кардано")

    runs = [metrics(rechunk(mc.copy_modify_words(zl_lines, N, mc.SEED + 13 * k, **mc.COPYMOD), line_lengths), glyphs_of)
            for k in range(K)]
    add("copymod_zl", runs, "копирование с мутацией (калибровка на полном объёме)")

    # --- символьная цепь через пробел (k=2 и k=3) — ключевой нулевой контроль
    stream = mech.char_stream(zl_lines)
    for kk in [2, 3]:
        model = mech.train(stream, kk, True)
        runs = [metrics(mech.generate(model, kk, N, random.Random(1000 + k), True), glyphs_of) for k in range(K)]
        add(f"charmarkov_k{kk}_через_пробел", runs, f"символьная цепь порядка {kk} через пробел")

    (out_dir / "metrics.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    cols = list(results["controls"])
    show = ["ttr", "hapax_share_of_types", "mean_word_glyphs", "word_cond_entropy_bits_H(w|prev)",
            "glyph_cond_entropy_bits_H(g|prev)", "cond_yq_ratio"]
    lines = [f"# Контроли при N = {N} токенов (окон: {K})", "",
             "Значения: среднее ± разброс; z = (ZL3b − среднее) / разброс.", "",
             "| признак | ZL3b | " + " | ".join(cols) + " |", "|---" * (len(cols) + 2) + "|"]
    for k in show:
        row = [k, f"{zl_stat.get(k)} ± {zl_sd.get(k)}"]
        for c in cols:
            st = results["controls"][c]["stats"].get(k)
            row.append("—" if not st else f"{st['mean']} ± {st['sd']} (z={st['z_zl']})")
        lines.append("| " + " | ".join(row) + " |")
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
