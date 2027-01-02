"""Планировщик цикла гипотез: предложить → испытать → записать → обновить знания.

Вердикт испытания:
  - любой rejected            → rejected (scope объединяется);
  - все passed                → passed;
  - иначе uninformative, если все не-passed — uninformative, иначе inconclusive.

Автоисключение: семейство с ≥2 rejected и совпадающей формулировкой scope
попадает в базу знаний (движок перестаёт его предлагать, кроме вариантов,
разрешённых except_if).

Стратегия выбора: UCB-бандит по семействам (exploit лучших, explore редких) +
суррогатная модель для отбора параметров + мутации лучшего кандидата семейства.
"""
from __future__ import annotations

import math
import random
import time
from collections import Counter

from ..config import EngineConfig
from ..corpus import Corpus
from ..hypotheses.base import DataUnavailable, GenContext, Hypothesis
from ..knowledge import Knowledge
from ..ledger import Ledger
from ..registry import families, get_family, get_test, tests
from ..signatures import (WeightModel, apply_alphabet, composite_distance,
                          compute_targets, distance_breakdown, signature_of_lines,
                          zscores)
from ..tests.base import TestResult
from ..tests.battery import mean_signature
from .surrogate import Surrogate

# Через сколько поколений исключённое семейство получает повторную попытку
# (новый вариант параметров): «исключая неудачные» ≠ «похоронив навсегда».
EXCLUSION_TTL = 4


class Trial:
    def __init__(self, family: str, params: dict, seed: int, retest: bool = False):
        self.family = family
        self.params = params
        self.seed = seed
        self.retest = retest  # повторная попытка после «протухания» исключения


class Scheduler:
    def __init__(self, cfg: EngineConfig, ledger: Ledger | None = None,
                 knowledge: Knowledge | None = None, verbose: bool = True):
        self.cfg = cfg
        self.ledger = ledger or Ledger(cfg.ledger_path)
        self.knowledge = knowledge or Knowledge(cfg.knowledge_path)
        self.verbose = verbose
        self.corpus = Corpus(cfg)
        self.surrogate = Surrogate()
        self.weights = WeightModel()
        self.targets: dict = self._load_or_compute_targets()
        self._apply_selfcheck()
        # контекст генерации
        fit_lines, hold_lines = self.corpus.fit_hold_lines()
        self.ctx = GenContext(
            n_tokens=cfg.volume,
            line_lengths=[len(l) for l in self.corpus.lines],
            seed=cfg.seed,
            fit_lines=fit_lines,
            hold_lines=hold_lines,
            line_langs=getattr(self.corpus, "line_langs", None),
            line_genres=getattr(self.corpus, "line_genres", None),
            glyph_fn=self.corpus.lines,  # не используется напрямую; см. hyp.glyph_fn()
            raw_dir=cfg.raw_dir,
            external_dir=cfg.external_dir,
            glyph_unigrams=self._glyph_unigrams(fit_lines),
            word_lengths=[len(self._glyphs(w)) for line in fit_lines for w in line],
        )
        self.generation = self._next_generation()

    # ---- вспомогательные ----
    def _glyphs(self, w: str):
        from voynich.ivtff import glyphs_of

        return glyphs_of(w)

    def _glyph_unigrams(self, lines) -> dict[str, float]:
        from collections import Counter

        c = Counter(g for line in lines for w in line for g in self._glyphs(w))
        total = sum(c.values()) or 1
        return {k: v / total for k, v in c.items()}

    def _load_or_compute_targets(self) -> dict:
        path = self.cfg.targets_path
        if getattr(self.cfg, "stratify_split", False):
            path = self.cfg.results_dir / "targets_stratified.json"
        if path.exists():
            import json

            return json.loads(path.read_text(encoding="utf-8"))
        return compute_targets(self.corpus, self.cfg)

    def _apply_selfcheck(self) -> None:
        """Неустойчивым к транскрипции метрикам — вес 0 (HYPOTHESES §1, FINDINGS §2)."""
        stable = (self.targets.get("_meta") or {}).get("selfcheck")
        if not stable:
            return
        for m, ok in stable.items():
            if not ok and m in self.weights.weights:
                self.weights.weights[m] = 0.0

    def save_targets(self) -> None:
        import json

        self.cfg.ensure_dirs()
        self.cfg.targets_path.write_text(
            json.dumps(self.targets, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _next_generation(self) -> int:
        """Счётчик поколений: максимум из state.json и реестра.

        state.json обязателен: пустые поколения (все варианты исчерпаны) не
        пишут в реестр, но поколение должно расти — иначе повторные попытки
        (TTL от поколения исключения) никогда не наступают после рестарта.
        """
        ledger_gen = max((r.get("generation", 0) for r in self.ledger.load()), default=0) + 1
        state_gen = 0
        if self.cfg.state_path.exists():
            try:
                import json

                state_gen = int(json.loads(self.cfg.state_path.read_text(encoding="utf-8")).get("generation", 0))
            except (ValueError, OSError):
                state_gen = 0
        return max(ledger_gen, state_gen)

    def _save_generation(self) -> None:
        import json

        self.cfg.ensure_dirs()
        self.cfg.state_path.write_text(
            json.dumps({"generation": self.generation}, ensure_ascii=False), encoding="utf-8"
        )

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg, flush=True)

    # ---- испытание одной гипотезы ----
    def run_trial(self, family_id: str, params: dict, seed: int | None = None, retest: bool = False) -> dict:
        seed = seed if seed is not None else self.cfg.seed + self.generation * 1000 + random.randrange(999)
        fam_cls = get_family(family_id)
        hyp = fam_cls(params)
        ctx = GenContext(**{**self.ctx.__dict__, "seed": seed})

        record: dict = {
            "generation": self.generation,
            "family": family_id,
            "params": hyp.params,
            "features": hyp.feature_vector(),
            "seed": seed,
            "kind": hyp.kind,
            "alphabet": hyp.alphabet,
            "retest": retest,  # повторная попытка после «протухания» исключения
        }

        # --- reader-гипотеза: fit на fit-половине, декод hold-половины ---
        if hyp.kind == "reader":
            try:
                hyp.fit(ctx)
                decoded = hyp.decode(ctx.hold_lines)
                reader_test = get_test("reader_test")()
                power = reader_test.power_check(ctx, self.corpus, self.targets)
                if not power.discriminates:
                    record["tests"] = [{"test": "reader_test", "verdict": "uninformative",
                                        "detail": {}, "scope": "",
                                        "note": f"нет мощности у решателя: {power.note}"}]
                    record["verdict"] = "uninformative"
                    record["notes"] = f"нет мощности у решателя: {power.note}"
                    self._record(record)
                    return record
                res = reader_test.run(hyp, decoded, None, None, self.targets, ctx, self.corpus)
                record["tests"] = [res.to_json()]
                record["verdict"] = res.verdict
                record["scope"] = res.scope
                record["notes"] = res.note
                self._record(record)
                return record
            except DataUnavailable as e:
                return self._record_unavailable(record, e)

        # --- generator-гипотеза: порождение + сигнатурная батарея ---
        # H25 (n_candidates>1): агрегатная батарея — K кандидатов на
        # испытание, вердикт по pass-rate (снижает seed-дисперсию
        # одиночного розыгрыша; правила тестов НЕ меняются)
        n_cand = max(1, int(hyp.params.get("n_candidates", 1)))
        per_cand = []
        try:
            for i in range(n_cand):
                ctx_i = GenContext(**{**self.ctx.__dict__, "seed": seed + i})
                cand_lines = hyp.generate(ctx_i)
                n_windows = 2 if self.cfg.volume >= 5000 else 1
                sigs = [apply_alphabet(signature_of_lines(cand_lines, hyp.glyph_fn()), hyp.alphabet)
                        for _ in range(n_windows)]
                sig = mean_signature(sigs)
                zs = zscores(sig["metrics"], self.targets["full"]["metrics"], self.targets["full"]["spread"])
                composite = composite_distance(zs, self.weights)
                results = []
                for test_id in sorted(tests().keys()):
                    if test_id == "reader_test":
                        continue
                    tt = get_test(test_id)()
                    try:
                        res = tt.run(hyp, cand_lines, sig["metrics"], zs, self.targets, ctx_i, self.corpus)
                    except Exception as e:  # noqa: BLE001 — сбой теста не роняет испытание
                        res = TestResult(test_id, "inconclusive", note=f"ошибка теста: {e}")
                    results.append(res)
                verdicts = [r.verdict for r in results]
                scopes = [r.scope for r in results if r.verdict == "rejected" and r.scope]
                if "rejected" in verdicts:
                    v = "rejected"
                elif all(vv == "passed" for vv in verdicts) and verdicts:
                    v = "passed"
                elif all(vv == "uninformative" for vv in verdicts):
                    v = "uninformative"
                else:
                    v = "inconclusive"
                per_cand.append({"seed": seed + i, "verdict": v,
                                 "composite": composite if composite == composite else None,
                                 "metrics": {k: round(vv, 4) for k, vv in sig["metrics"].items() if vv is not None},
                                 "z": {k: (round(vv, 2) if vv is not None else None) for k, vv in zs.items()},
                                 "tests": [r.to_json() for r in results],
                                 "scopes": scopes})
        except DataUnavailable as e:
            return self._record_unavailable(record, e)

        comps = [c["composite"] for c in per_cand if c["composite"] is not None]
        record["composite"] = round(sum(comps) / len(comps), 4) if comps else None
        mean_m = {}
        for c in per_cand:
            for k, vv in c["metrics"].items():
                mean_m.setdefault(k, []).append(vv)
        record["metrics"] = {k: round(sum(vv) / len(vv), 4) for k, vv in mean_m.items() if vv}
        record["z"] = {k: (round(vv, 2) if vv is not None else None) for k, vv in per_cand[0]["z"].items()}
        record["distance_top"] = distance_breakdown(record["z"], self.weights)
        record["candidates"] = [{"seed": c["seed"], "verdict": c["verdict"],
                                 "composite": (round(c["composite"], 4) if c["composite"] is not None else None)}
                                for c in per_cand]
        passed_n = sum(1 for c in per_cand if c["verdict"] == "passed")
        rejected_n = sum(1 for c in per_cand if c["verdict"] == "rejected")
        uninf_n = sum(1 for c in per_cand if c["verdict"] == "uninformative")
        if uninf_n == n_cand:
            verdict = "uninformative"
        elif passed_n / n_cand >= 0.75:
            verdict = "passed"
        elif rejected_n / n_cand >= 0.25:
            verdict = "rejected"
        else:
            verdict = "inconclusive"
        record["verdict"] = verdict
        record["pass_rate"] = round(passed_n / n_cand, 2)
        # представительный кандидат: ближайший к среднему composite
        if comps:
            med = sum(comps) / len(comps)
            rep = min(per_cand, key=lambda c: abs((c["composite"] or med) - med))
        else:
            rep = per_cand[0]
        record["tests"] = rep["tests"]
        scopes_all = [s for c in per_cand for s in c["scopes"]]
        record["scope"] = " | ".join(dict.fromkeys(scopes_all))
        record["scopes"] = list(dict.fromkeys(scopes_all))
        record["notes"] = f"агрегат K={n_cand}, pass_rate {passed_n / n_cand:.2f}"
        self._record(record)
        return record

    def _record_unavailable(self, record: dict, err: DataUnavailable) -> dict:
        record["tests"] = [{"test": "data_check", "verdict": "uninformative", "detail": {},
                            "scope": "", "note": str(err)}]
        record["verdict"] = "uninformative"
        record["notes"] = f"данные недоступны: {err}"
        self._record(record)
        return record

    def _record(self, record: dict) -> dict:
        rid = self.ledger.append(record)
        record["id"] = rid
        v = record.get("verdict")
        self._log(
            f"  [{record.get('family')}#{rid}] {v}"
            + (f", composite={record['composite']}" if record.get("composite") is not None else "")
            + (f" — {record['scope']}" if record.get("scope") else "")
        )
        return record

    # ---- генерация предложений ----
    def _exclusion_records(self, fid: str) -> list[dict]:
        return [r for r in self.knowledge.data.get("excluded", []) if r.get("family") == fid]

    def _constrained_params(self, cls, rec: dict, rng: random.Random) -> dict | None:
        """Параметры, удовлетворяющие except_if записи об исключении (если достижимы)."""
        space = cls.param_space()
        constraints = rec.get("except_if") or {}
        if not constraints:
            return None
        if not set(constraints.keys()).issubset(set(space.keys()) | set(cls.default_params().keys())):
            return None
        params = dict(cls.default_params())
        for key, want in constraints.items():
            sp = space.get(key)
            try:
                if isinstance(want, str) and want.startswith(">"):
                    lo, hi = sp if isinstance(sp, tuple) else (0.0, 1.0)
                    thr = float(want[1:])
                    params[key] = min(hi, thr + (hi - thr) / 2.0)
                elif isinstance(want, str) and want.startswith("<"):
                    lo, hi = sp if isinstance(sp, tuple) else (0.0, 1.0)
                    thr = float(want[1:])
                    params[key] = max(lo, lo + (thr - lo) / 2.0)
                else:
                    params[key] = want
            except (TypeError, ValueError):
                return None
        return params

    def _eligible_families(self) -> dict[str, dict]:
        """Семейства, допущенные к испытанию, с стартовыми параметрами.

        Семейство допущено, если:
          - его параметры по умолчанию не исключены; или
          - исключение имеет except_if, достижимый через param_space (новый вариант); или
          - исключение «протухло»: прошло ≥ EXCLUSION_TTL поколений — повторная
            попытка с новыми параметрами (движок не хоронит семейство навсегда,
            но и не крутится на одном месте).
        """
        out: dict[str, dict] = {}
        for fid, cls in families().items():
            probe = cls()
            excluded, scope = self.knowledge.is_excluded(fid, probe.params)
            if not excluded:
                out[fid] = {"params": None, "why": ""}
                continue
            start = None
            for rec in self._exclusion_records(fid):
                cand = self._constrained_params(cls, rec, random.Random(self.cfg.seed))
                if cand is not None and not self.knowledge.is_excluded(fid, cand)[0]:
                    start = cand
                    break
            if start is not None:
                out[fid] = {"params": start, "why": f"вариант по except_if: {scope}", "retest": False}
                continue
            # TTL-повтор только для автоисключений движка: seed-исключения
            # (литература, результаты репозитория) движок сам не пересматривает
            auto_recs = [r for r in self._exclusion_records(fid)
                         if r.get("source") == "автоисключение движка"]
            if not auto_recs:
                continue
            excluded_at = max((int(r.get("generation") or 0) for r in auto_recs), default=0)
            if self.generation - excluded_at >= EXCLUSION_TTL:
                out[fid] = {"params": None, "why": f"повторная попытка (последняя активность gen {excluded_at})",
                            "retest": True}
        return out

    def _propose(self, k: int, rng: random.Random) -> list[Trial]:
        agg = self.ledger.aggregate()
        eligible = self._eligible_families()
        if not eligible:
            return []
        scored: list[tuple[float, str]] = []
        total_n = max(1, sum(d["n"] for d in agg.values()))
        for fid, info in eligible.items():
            d = agg.get(fid)
            if not d or d["n"] == 0:
                score = -10.0  # неиспытанное семейство — максимальный приоритет
            else:
                best = d["best_composite"] if d["best_composite"] is not None else 9.9
                rate = d["passed"] / d["n"]
                score = best - 0.5 * rate - math.sqrt(2.0 * math.log(total_n) / d["n"])
            scored.append((score, fid))
        scored.sort()
        proposals: list[Trial] = []
        for _, fid in scored[: max(1, k)]:
            cls = get_family(fid)
            start = eligible[fid]["params"]
            retest = bool(eligible[fid].get("retest"))
            best = self.ledger.best_of_family(fid)
            # адаптивный шаг: чем ближе кандидат к цели (composite → 0),
            # тем мельче мутации — «тонкая доводка» вместо дрейфа
            if best is not None and best.get("composite") is not None:
                scale = max(0.15, min(1.0, float(best["composite"]) / 10.0))
            else:
                scale = 1.0
            if best is not None and rng.random() < 0.6:
                hyp = cls(best["params"])
                params = hyp.mutate(rng, scale=scale)
            elif start is not None:
                params = cls(start).mutate(rng, scale=scale)
            elif self.surrogate.w is not None and rng.random() < 0.5:
                params = self.surrogate.propose_params(cls, rng)
            else:
                params = cls(cls.default_params()).mutate(rng)
            # не предлагаем исключённые варианты — в том числе на повторной
            # попытке: retest имеет смысл только для НОВЫХ конфигураций
            excluded, scope = self.knowledge.is_excluded(fid, params)
            if excluded:
                if start is not None and not retest:
                    params = cls(start).mutate(rng, scale=scale)
                    excluded, scope = self.knowledge.is_excluded(fid, params)
                for _ in range(6):
                    if not excluded:
                        break
                    # локальные мутации застревают у отвергнутых точек —
                    # пробуем равномерные случайные конфигурации пространства
                    params = cls().uniform_params(rng)
                    excluded, scope = self.knowledge.is_excluded(fid, params)
                if excluded:
                    self._log(f"  [skip] {fid}: пространство конфигураций исчерпано ({scope})")
                    continue
            proposals.append(Trial(fid, params, self.cfg.seed + random.randrange(10**6), retest))
        return proposals[:k]

    # ---- поколения ----
    def run_generation(self, trials: int | None = None) -> list[dict]:
        trials = trials or self.cfg.trials_per_generation
        rng = random.Random(self.cfg.seed + self.generation)
        # самообучение: веса метрик и суррогат по истории
        self.weights.learn([(r.get("metrics", {}), r.get("alphabet", "eva"))
                            for r in self.ledger.load() if r.get("metrics")])
        self.surrogate.fit([
            {**r, "composite": r.get("composite")}
            for r in self.ledger.load() if r.get("composite") is not None
        ])
        proposals = self._propose(trials, rng)
        if not proposals:
            self._log(f"поколение {self.generation}: все известные семейства исключены "
                      "(их пространства конфигураций исчерпаны); зарегистрируйте плагин: python -m kircher plugin --name <id>")
            self.generation += 1
            self._save_generation()
            self.write_report()
            return []
        self._log(f"поколение {self.generation}: испытания {', '.join(p.family for p in proposals)}")
        records = []
        for p in proposals:
            excluded, scope = self.knowledge.is_excluded(p.family, p.params)
            if excluded and not p.retest:
                rec = {"family": p.family, "params": p.params, "verdict": "skipped",
                       "scope": scope, "generation": self.generation, "notes": "пропущено: исключённый вариант"}
                self.ledger.append(rec)
                records.append(rec)
                continue
            try:
                rec = self.run_trial(p.family, p.params, p.seed, p.retest)
            except Exception as e:  # noqa: BLE001 — сбой испытания не останавливает цикл
                rec = {"generation": self.generation, "family": p.family, "params": p.params,
                       "features": [], "seed": p.seed, "verdict": "inconclusive",
                       "notes": f"ошибка испытания: {e!r}"}
                rec["id"] = self.ledger.append(rec)
                self._log(f"  [{p.family}#{rec['id']}] inconclusive — ошибка испытания: {e!r}")
            if p.retest:
                rec["retest"] = True
                if rec.get("verdict") == "passed":
                    # повторная попытка опровергла автоисключение — снимаем его
                    lifted = self.knowledge.lift_auto_exclusions(p.family)
                    if lifted:
                        self._log(f"  [knowledge] снято автоисключение: {p.family} (повторная попытка прошла)")
                else:
                    self.knowledge.block_config(p.family, p.params)
                    self.knowledge.touch_exclusion(p.family, self.generation)
            records.append(rec)
        self._auto_exclude(proposed_fams={p.family for p in proposals})
        self.generation += 1
        self._save_generation()
        self.write_report()
        return records

    def write_report(self) -> None:
        """Живой отчёт: results/kircher/report.md обновляется после каждого поколения."""
        try:
            from ..report import write_report

            write_report(self.cfg, self.ledger, self.knowledge)
        except Exception as e:  # noqa: BLE001 — отчёт не должен ронять цикл
            self._log(f"  [report] не записан: {e}")

    def _auto_exclude(self, proposed_fams: set[str] | None = None) -> None:
        """Исключение по накопленным отказам.

        Рассматриваются только семейства, испытанные в ЭТОМ поколении: иначе
        исключённое семейство «обновляется» каждым поколением без испытаний,
        и TTL повторных попыток никогда не наступает.
        """
        agg = self.ledger.aggregate()
        for fid in (proposed_fams or set()):
            d = agg.get(fid)
            if not d:
                continue
            if d["rejected"] < 3 or d["rejected"] < d["n"] * 0.75:
                continue
            recs = self.ledger.family_records(fid)
            # защита прогресса: если последние 3 испытания улучшили лучшую
            # дистанцию ≥ на 20% — семейство ещё «идёт», не хороним его
            comps = [r.get("composite") for r in recs
                     if isinstance(r.get("composite"), (int, float)) and r.get("composite") == r.get("composite")]
            if len(comps) >= 4:
                best_before = min(comps[:-3])
                best_recent = min(comps[-3:])
                if best_recent < best_before * 0.8:
                    continue
            scopes = []
            for r in recs:
                if r.get("verdict") != "rejected":
                    continue
                sc = r.get("scopes") or ([r.get("scope", "")] if r.get("scope") else [])
                if sc:
                    scopes.append(sc[0])  # первый отказавший тест — главная причина
            if not scopes:
                continue
            common = Counter(scopes).most_common(1)[0]
            if common[1] >= 2:
                rejected_params = [r.get("params", {}) for r in recs if r.get("verdict") == "rejected"]
                changed = self.knowledge.exclude(
                    fid, scope=common[0], generation=self.generation,
                    rejected_params=rejected_params,
                    evidence=f"движок: {common[1]} отказов в реестре (ids см. ledger.jsonl)"
                )
                if changed:
                    self._log(f"  [knowledge] исключено: {fid} — {common[0]}")

    def evolve(self, generations: int | None = None) -> list[dict]:
        generations = generations or self.cfg.generations
        all_records = []
        for _ in range(generations):
            all_records += self.run_generation()
        return all_records
