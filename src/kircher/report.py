"""Отчёт движка: лидерборд, исключения, предложения, обновления базы знаний."""
from __future__ import annotations

import json
from collections import Counter

from .config import EngineConfig
from .ledger import Ledger
from .knowledge import Knowledge
from .registry import families, tests


VERDICT_ICON = {
    "passed": "✅",
    "rejected": "❌",
    "uninformative": "⚪",
    "inconclusive": "➖",
    "skipped": "⏭",
}


def build_report(cfg: EngineConfig, ledger: Ledger, knowledge: Knowledge,
                 generation: int | None = None) -> str:
    agg = ledger.aggregate()
    records = ledger.load()
    if generation is not None:
        records = [r for r in records if r.get("generation") == generation]
    lines: list[str] = []
    lines.append(f"# KIRCHER — отчёт движка гипотез")
    lines.append("")
    lines.append(f"Дата: {records[-1]['ts'] if records else '—'} · транскрипция {cfg.transcription} · "
                 f"объём пробы N={cfg.volume} · поколение {records[-1]['generation'] if records else '—'}")
    lines.append("")
    lines.append("## Лидерборд семейств")
    lines.append("")
    lines.append("| семейство | испытаний | passed | rejected | uninf. | inconcl. | лучшая дистанция |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for fid in sorted(agg.keys(), key=lambda f: (agg[f]["best_composite"] is None,
                                                 agg[f]["best_composite"] or 9e9)):
        d = agg[fid]
        best = f"{d['best_composite']:.3f}" if d["best_composite"] is not None else "—"
        lines.append(f"| {fid} | {d['n']} | {d['passed']} | {d['rejected']} | {d['uninformative']} | "
                     f"{d['inconclusive']} | {best} |")
    lines.append("")

    lines.append("## Испытания последнего поколения")
    lines.append("")
    for r in records:
        icon = VERDICT_ICON.get(r.get("verdict"), "?")
        ps = ", ".join(f"{k}={v}" for k, v in r.get("params", {}).items())
        head = f"- {icon} **{r.get('family')}**"
        if r.get("id"):
            head += f" №{r['id']}"
        lines.append(f"{head} — `{ps}` → **{r.get('verdict')}**"
                     + (f", дистанция {r['composite']}" if r.get("composite") is not None else ""))
        if r.get("scope"):
            lines.append(f"  - область действия: {r['scope']}")
        if r.get("distance_top"):
            top = ", ".join(f"{k} (вклад {v})" for k, v in list(r["distance_top"].items())[:4])
            lines.append(f"  - вклад метрик в дистанцию: {top}")
        if r.get("notes"):
            lines.append(f"  - примечания: {r['notes']}")
    lines.append("")

    lines.append("## Исключённые семейства (с областью действия)")
    lines.append("")
    for rec in knowledge.data.get("excluded", []):
        ex = ""
        if rec.get("except_if"):
            ex = " · допущено снова при: " + ", ".join(f"{k}={v}" for k, v in rec["except_if"].items())
        lines.append(f"- ❌ **{rec['family']}** — {rec.get('scope')}{ex}")
        lines.append(f"  - основания: {rec.get('evidence', '—')} ({rec.get('source', '—')})")
    lines.append("")
    lines.append("## Неинформативные классы (отказ не засчитывается)")
    lines.append("")
    for rec in knowledge.data.get("uninformative", []):
        lines.append(f"- ⚪ **{rec['family']}** — {rec.get('why')} ({rec.get('source', '—')})")
    lines.append("")
    lines.append("## Перспективные направления")
    lines.append("")
    for rec in knowledge.data.get("promising", []):
        lines.append(f"- 🔭 **{rec['topic']}** — {rec['why']}")
        lines.append(f"  - следующий шаг: {rec.get('next_step', '—')}")
    lines.append("")
    lines.append("## Открытые данные (блокируют классы гипотез)")
    lines.append("")
    for rec in knowledge.data.get("open", []):
        lines.append(f"- 🔒 **{rec['topic']}** — {rec['why']}")
    lines.append("")
    lines.append("## Уроки, зашитые в правила движка")
    lines.append("")
    for lesson in knowledge.data.get("lessons", []):
        lines.append(f"- {lesson}")
    lines.append("")
    return "\n".join(lines)


def write_report(cfg: EngineConfig, ledger: Ledger, knowledge: Knowledge) -> str:
    text = build_report(cfg, ledger, knowledge)
    cfg.ensure_dirs()
    cfg.report_path.write_text(text, encoding="utf-8")
    return text
