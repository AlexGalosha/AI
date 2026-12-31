"""Целевые сигнатуры по разделам рукописи (тег $I × Currier, как в section_analysis.py).

Вопрос (пункт 3 из итогов прогона KIRCHER): держится ли вилка «стык vs лексика»
внутри отдельных разделов, и какие разделы дают максимальный стык y|q.
Разделы берутся из разметки транскрипции ($I на странице), без ручных границ.

Выход: results/kircher/sections.json, results/kircher/sections.md
Запуск: .venv/bin/python scripts/kircher_section_targets.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.corpus import bootstrap_windows  # noqa: E402
from kircher.signatures import signature_of_lines  # noqa: E402
from kircher.tests.battery import mean_signature  # noqa: E402
from voynich.ivtff import load_ivtff, words_of  # noqa: E402

SEED = 20261231
WINDOWS = 4
VOLUME = 1500
MIN_TOKENS = 800
SECTION_NAME = {"H": "гербарий", "A": "астрономия", "Z": "зодиак", "C": "космология",
                "B": "биология", "P": "фармация", "S": "звёздчатые рецепты", "T": "только текст"}
KEYS = ["junction_obe", "junction_obe2", "mattr_500", "hapax_share_of_types",
        "mean_word_glyphs", "word_cond_entropy_bits_H(w|prev)", "immediate_repeat_share"]


def section_lines(loci) -> dict[str, list[list[str]]]:
    out: dict[str, list[list[str]]] = {}
    for l in loci:
        ws = words_of(l.text, "split")
        if not ws or not l.currier or not l.illustration:
            continue
        name = f"{l.currier}_{l.illustration}"
        out.setdefault(name, []).append(ws)
    return out


def main() -> int:
    loci = load_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt")
    sections = section_lines(loci)
    rows = {}
    for name in sorted(sections.keys()):
        lines = sections[name]
        total = sum(len(l) for l in lines)
        if total < MIN_TOKENS:
            continue
        wins = bootstrap_windows(lines, min(VOLUME, total), WINDOWS, SEED + hash(name) % 1000)
        sig = mean_signature([signature_of_lines(w) for w in wins])
        rows[name] = {"n_tokens": total, "n_folios": len({l.page for l in loci
                        if l.currier and l.illustration == name.split("_")[1]}),
                      "metrics": sig["metrics"], "spread": sig["spread"]}
    out_dir = ROOT / "results" / "kircher"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "sections.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# Сигнатуры по разделам ($I × Currier)", "",
          f"Объём окна: {VOLUME} токенов (или весь раздел), окон на раздел: {WINDOWS}.", "",
          "| раздел | токенов | стык obe | mattr | hapax | длина слова | H(w\\|prev) |",
          "|---|---:|---:|---:|---:|---:|---:|"]

    def fmt(v):
        return f"{v:.3f}" if isinstance(v, (int, float)) else "—"

    for name, r in sorted(rows.items(), key=lambda kv: -(kv[1]["metrics"].get("junction_obe") or 0)):
        m = r["metrics"]
        currier, tag = name.split("_")
        title = f"{currier} {SECTION_NAME.get(tag, tag)}"
        md.append(f"| {title} | {r['n_tokens']} | {fmt(m.get('junction_obe'))} | "
                  f"{fmt(m.get('mattr_500'))} | {fmt(m.get('hapax_share_of_types'))} | "
                  f"{fmt(m.get('mean_word_glyphs'))} | {fmt(m.get('word_cond_entropy_bits_H(w|prev)'))} |")
    md += ["", "Полная рукопись для сравнения: стык obe ≈ 1.79, mattr ≈ 0.62, hapax ≈ 0.70, длина ≈ 4.48.", ""]
    (out_dir / "sections.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
