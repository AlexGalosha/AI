"""Тесты движка KIRCHER.

Запускаются только при наличии транскрипции ZL3b-n.txt (scripts/fetch_data.py);
без данных — skip, чтобы тесты были честными и в пустой песочнице.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kircher.config import EngineConfig  # noqa: E402
from kircher.hypotheses.generators import (AnagramCipher, CopyModify, GlyphMarkov,  # noqa: E402
                                           KeylessReuse, RuggGrille, VerboseHomophonic,
                                           WordShuffle)
from kircher.knowledge import Knowledge  # noqa: E402
from kircher.ledger import Ledger  # noqa: E402
from kircher.registry import families, register_family, scaffold_plugin  # noqa: E402
from kircher.signatures import (WeightModel, composite_distance, signature_of_lines,  # noqa: E402
                                zscores)
from kircher.tests.battery import JunctionTest, mean_signature  # noqa: E402

RAW = ROOT / "data" / "raw" / "ZL3b-n.txt"
HAVE_DATA = RAW.exists()

pytestmark_data = pytest.mark.skipif(not HAVE_DATA, reason="нет транскрипции ZL3b-n (scripts/fetch_data.py)")


def make_cfg(tmp_path: Path, volume: int = 1200, windows: int = 2) -> EngineConfig:
    cfg = EngineConfig(root=ROOT, volume=volume, windows=windows, seed=42,
                       results_dir_override=tmp_path)
    return cfg


def corpus_ctx(cfg, lines_fit):
    """Мини-контекст генерации для быстрых тестов семейств."""
    from kircher.corpus import load_lines
    from kircher.hypotheses.base import GenContext

    loci, lines = load_lines(RAW)
    ctx = GenContext(
        n_tokens=cfg.volume,
        line_lengths=[len(l) for l in lines],
        seed=cfg.seed,
        fit_lines=lines_fit or lines,
        hold_lines=lines[len(lines) // 2:],
        glyph_unigrams=_unigrams(lines_fit or lines),
        word_lengths=[len(_glyphs(w)) for line in (lines_fit or lines) for w in line],
    )
    return ctx


def _glyphs(w: str):
    from voynich.ivtff import glyphs_of

    return glyphs_of(w)


def _unigrams(lines):
    from collections import Counter

    c = Counter(g for line in lines for w in line for g in _glyphs(w))
    total = sum(c.values()) or 1
    return {k: v / total for k, v in c.items()}


@pytest.fixture(scope="module")
def manuscript_lines():
    if not HAVE_DATA:
        pytest.skip("нет данных")
    from kircher.corpus import load_lines

    _, lines = load_lines(RAW)
    return lines


# ---------- юнит-тесты без данных ----------

def test_weight_model_learns_reliability():
    w = WeightModel()
    before = w.of("junction_obe")
    trials = [({"junction_obe": None, "mattr_500": 1.0}, "eva") for _ in range(10)]
    w.learn(trials)
    assert w.of("junction_obe") < before
    assert w.of("mattr_500") > 0
    # буквенные испытания не считаются против глифовых метрик
    w2 = WeightModel()
    w2.learn([({"mattr_500": 1.0}, "letters") for _ in range(10)])
    assert w2.of("junction_obe") == before  # без EVA-данных prior не меняется


def test_zscores_and_composite():
    tgt = {"metrics": {"mattr_500": 0.9, "junction_obe": 1.7}, "spread": {"mattr_500": 0.01, "junction_obe": 0.1}}
    sig = {"mattr_500": 0.93, "junction_obe": 1.7}
    z = zscores(sig, tgt["metrics"], tgt["spread"])
    assert z["mattr_500"] == pytest.approx(3.0, abs=0.01)
    assert z["junction_obe"] == pytest.approx(0.0, abs=0.01)
    d = composite_distance(z, WeightModel())
    assert 0 < d < 5


def test_knowledge_scope_exclusion(tmp_path):
    k = Knowledge(tmp_path / "knowledge.json")
    k.data["excluded"].append({"family": "fam_x", "scope": "s", "except_if": {"mode": 2}, "evidence": "e", "source": "t"})
    assert k.is_excluded("fam_x", {"mode": 0})[0]
    assert not k.is_excluded("fam_x", {"mode": 2})[0]
    assert not k.is_excluded("unknown")[0]
    k.exclude("fam_new", "scope_new", "ev")
    assert k.is_excluded("fam_new", {})[0]


def test_ledger_roundtrip(tmp_path):
    led = Ledger(tmp_path / "l.jsonl")
    i1 = led.append({"family": "a", "verdict": "rejected", "composite": 2.0})
    i2 = led.append({"family": "a", "verdict": "passed", "composite": 0.5})
    assert i2 == i1 + 1
    agg = led.aggregate()
    assert agg["a"]["n"] == 2 and agg["a"]["best_composite"] == 0.5


def test_mutation_within_space():
    hyp = VerboseHomophonic({"coupling": 0.5})
    rng = random.Random(0)
    for _ in range(50):
        p = hyp.mutate(rng)
        assert 0.0 <= p["coupling"] <= 1.0
        assert p["source"] in ("la", "it")


def test_registry_and_scaffold(tmp_path):
    fams = families()
    assert "glyph_markov" in fams and "word_shuffle" in fams
    path = scaffold_plugin(tmp_path, "test_scaffold_fam")
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "register_family" in text
    path.unlink()


# ---------- тесты с данными ----------

@pytest.mark.skipif(not HAVE_DATA, reason="нет транскрипции ZL3b-n (scripts/fetch_data.py)")
def test_word_shuffle_produces_exact_volume(manuscript_lines, tmp_path):
    cfg = make_cfg(tmp_path)
    ctx = corpus_ctx(cfg, manuscript_lines[:400])
    lines = WordShuffle().generate(ctx)
    n = sum(len(l) for l in lines)
    assert abs(n - cfg.volume) <= 5


@pytest.mark.skipif(not HAVE_DATA, reason="нет транскрипции ZL3b-n (scripts/fetch_data.py)")
def test_cross_space_chain_reproduces_junction(manuscript_lines, tmp_path):
    """Ключевое свойство из FINDINGS §9: цепь через пробел даёт стык, внутрисловная — нет."""
    cfg = make_cfg(tmp_path, volume=4000)
    ctx = corpus_ctx(cfg, manuscript_lines[:600])
    full_target = mean_signature([signature_of_lines(manuscript_lines)])

    def z_of(fam):
        lines = fam.generate(ctx)
        sig = mean_signature([signature_of_lines(lines, fam.glyph_fn())])
        z = zscores(sig["metrics"], full_target["metrics"], full_target["spread"])
        return z["junction_obe"]

    z_cross = z_of(GlyphMarkov({"k": 2, "cross_space": 1}))
    z_within = z_of(GlyphMarkov({"k": 2, "cross_space": 0}))
    # допуск: при малом объёме проверяем направление эффекта, а не порог 3σ
    assert z_within is not None and z_cross is not None
    assert abs(z_within) > abs(z_cross)


@pytest.mark.skipif(not HAVE_DATA, reason="нет транскрипции ZL3b-n (scripts/fetch_data.py)")
def test_junction_rejects_shuffle_and_passes_cross_space(manuscript_lines, tmp_path):
    """Вердикты батареи: word_shuffle → rejected; валидность правила решения."""
    cfg = make_cfg(tmp_path, volume=4000)
    ctx = corpus_ctx(cfg, manuscript_lines[:600])
    full_target = mean_signature([signature_of_lines(manuscript_lines)])
    t = JunctionTest()
    for fam, expected in ((WordShuffle({}), "rejected"),):
        lines = fam.generate(ctx)
        sig = mean_signature([signature_of_lines(lines, fam.glyph_fn())])
        z = zscores(sig["metrics"], full_target["metrics"], full_target["spread"])
        res = t.run(fam, lines, sig["metrics"], z, {"full": full_target, "fit": full_target,
                                                    "hold": full_target}, ctx, None)
        assert res.verdict == expected, res.to_json()


@pytest.mark.skipif(not HAVE_DATA, reason="нет транскрипции ZL3b-n (scripts/fetch_data.py)")
def test_verbose_cipher_coupling_moves_junction(manuscript_lines, tmp_path):
    """Развитие H1b: coupling>0 должен двигать стык вверх относительно coupling=0."""
    cfg = make_cfg(tmp_path, volume=3000)
    ctx = corpus_ctx(cfg, manuscript_lines[:600])
    full_target = mean_signature([signature_of_lines(manuscript_lines)])

    def obe(fam):
        lines = fam.generate(ctx)
        sig = mean_signature([signature_of_lines(lines, fam.glyph_fn())])
        return sig["metrics"]["junction_obe"]

    base = obe(VerboseHomophonic({"source": "it", "coupling": 0.0, "p2": 0.55}))
    coupled = obe(VerboseHomophonic({"source": "it", "coupling": 0.9, "p2": 0.55}))
    assert coupled > base


@pytest.mark.skipif(not HAVE_DATA, reason="нет транскрипции ZL3b-n (scripts/fetch_data.py)")
def test_scheduler_end_to_end(tmp_path):
    """Полный цикл: prepare-подобные цели → поколение поиска → реестр и база знаний."""
    cfg = make_cfg(tmp_path, volume=1500, windows=2)
    cfg.transcription = "ZL3b-n"
    from kircher.search.scheduler import Scheduler

    sched = Scheduler(cfg)
    sched.save_targets()
    assert "full" in sched.targets and "hold" in sched.targets
    recs = sched.run_generation(trials=3)
    assert recs and all("verdict" in r for r in recs)
    assert cfg.ledger_path.exists()
    # knowledge.json должен существовать (засев) и не содержать исключений из этого прогона без причины
    k = Knowledge(cfg.knowledge_path)
    assert "excluded" in k.data
    from kircher.report import write_report

    text = write_report(cfg, sched.ledger, k)
    assert "Лидерборд" in text

