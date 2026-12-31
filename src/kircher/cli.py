"""CLI движка: python -m kircher <команда>.

  prepare   — посчитать целевые сигнатуры (results/kircher/targets.json)
              и самопроверку батареи (устойчивость метрик к транскрипции, мощность)
  run       — одно поколение поиска
  evolve    — N поколений самообучающегося цикла
  ledger    — просмотр реестра (опц. --family)
  knowledge — база знаний (excluded / promising / open)
  report    — отчёт results/kircher/report.md
  plugin    — заготовка нового семейства в plugins/<name>.py
"""
from __future__ import annotations

import argparse
import json
import sys

from .config import EngineConfig
from .knowledge import Knowledge
from .ledger import Ledger
from .report import write_report
from .registry import scaffold_plugin
from .search.scheduler import Scheduler
from .signatures import battery_selfcheck, compute_targets


def cmd_prepare(cfg: EngineConfig) -> int:
    sched = Scheduler(cfg)
    targets = compute_targets(sched.corpus, cfg)
    sched.targets = targets
    sched.save_targets()
    # самопроверка: устойчивость метрик к транскрипции
    cfg_alt = cfg
    cfg_alt.transcription = cfg.transcription_alt
    try:
        alt = compute_targets(Scheduler(cfg_alt, verbose=False).corpus, cfg)
    except FileNotFoundError:
        alt = {}
    stable = battery_selfcheck(targets, alt)
    targets["_meta"] = {"selfcheck": stable}
    sched.targets = targets
    sched.save_targets()
    print("Целевые сигнатуры сохранены:", cfg.targets_path)
    for sl, t in targets.items():
        print(f"  {sl}: n={t.get('n_tokens')}, метрик {len(t.get('metrics', {}))}")
    print("Устойчивость метрик к транскрипции:")
    for m, ok in stable.items():
        print(f"  {'OK ' if ok else '0 веса'} {m}")
    # мощность стыкового теста
    from .tests.battery import JunctionTest
    from .hypotheses.base import GenContext

    ctx = sched.ctx
    power = JunctionTest().power_check(ctx, sched.corpus, targets)
    print(f"Мощность junction_test: {'OK' if power.discriminates else 'ПРОВАЛ'} — {power.note}")
    return 0


def cmd_run(cfg: EngineConfig, trials: int | None) -> int:
    sched = Scheduler(cfg)
    sched.run_generation(trials)
    write_report(cfg, sched.ledger, sched.knowledge)
    print("Отчёт:", cfg.report_path)
    return 0


def cmd_evolve(cfg: EngineConfig, generations: int | None, trials: int | None) -> int:
    if generations:
        cfg.generations = generations
    if trials:
        cfg.trials_per_generation = trials
    sched = Scheduler(cfg)
    records = sched.evolve(cfg.generations)
    write_report(cfg, sched.ledger, sched.knowledge)
    print(f"Готово: {len(records)} испытаний за {cfg.generations} поколений")
    print("Отчёт:", cfg.report_path)
    return 0


def cmd_ledger(cfg: EngineConfig, family: str | None) -> int:
    ledger = Ledger(cfg.ledger_path)
    recs = ledger.family_records(family) if family else ledger.load()
    if not recs:
        print("Реестр пуст.")
        return 0
    for r in recs:
        ps = ", ".join(f"{k}={v}" for k, v in r.get("params", {}).items())
        print(f"#{r.get('id')} gen{r.get('generation')} {r.get('family')}({ps}) → {r.get('verdict')}"
              + (f" composite={r.get('composite')}" if r.get("composite") is not None else ""))
    return 0


def cmd_knowledge(cfg: EngineConfig) -> int:
    k = Knowledge(cfg.knowledge_path)
    print(json.dumps(k.data, ensure_ascii=False, indent=2))
    return 0


def cmd_report(cfg: EngineConfig) -> int:
    text = write_report(cfg, Ledger(cfg.ledger_path), Knowledge(cfg.knowledge_path))
    print(text)


def cmd_plugin(cfg: EngineConfig, name: str) -> int:
    path = scaffold_plugin(cfg.root, name)
    print(f"Заготовка создана: {path}")
    print("Реализуйте generate() (или fit/decode для reader), затем: python -m kircher run")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="kircher", description="KIRCHER — движок гипотез Войнича")
    p.add_argument("--transcription", default=None, help="транскрипция (по умолчанию ZL3b-n)")
    p.add_argument("--volume", type=int, default=None, help="токенов на пробу (по умолчанию 5000)")
    p.add_argument("--seed", type=int, default=None)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    r = sub.add_parser("run"); r.add_argument("--trials", type=int, default=None)
    e = sub.add_parser("evolve"); e.add_argument("--generations", type=int, default=None)
    e.add_argument("--trials-per-gen", type=int, default=None)
    l = sub.add_parser("ledger"); l.add_argument("--family", default=None)
    sub.add_parser("knowledge")
    sub.add_parser("report")
    pl = sub.add_parser("plugin"); pl.add_argument("--name", required=True)
    args = p.parse_args(argv)

    cfg = EngineConfig()
    if args.transcription:
        cfg.transcription = args.transcription
    if args.volume:
        cfg.volume = args.volume
    if args.seed:
        cfg.seed = args.seed
    cfg.ensure_dirs()

    if args.cmd == "prepare":
        return cmd_prepare(cfg)
    if args.cmd == "run":
        return cmd_run(cfg, args.trials)
    if args.cmd == "evolve":
        return cmd_evolve(cfg, args.generations, args.trials_per_gen)
    if args.cmd == "ledger":
        return cmd_ledger(cfg, args.family)
    if args.cmd == "knowledge":
        return cmd_knowledge(cfg)
    if args.cmd == "report":
        return cmd_report(cfg)
    if args.cmd == "plugin":
        return cmd_plugin(cfg, args.name)
    return 1


if __name__ == "__main__":
    sys.exit(main())
