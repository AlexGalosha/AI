"""Батарея тестов (зарегистрированные Test-плагины).

  junction_test   — стык «y|q» через пробел (obs/exp, один и два глифа в конце)
                    + условное отношение. Правило решения: |z| > 3 хотя бы по
                    одному стыковому метрику → rejected. Мощность доказана на
                    контролях word_shuffle / markov(cross_space=0) (FINDINGS §9).
  lexical_test    — лексика при выровненном объёме: mattr, hapax, длина слова,
                    H(w|prev), Zipf, повторы. Отказ при |z| > 3 по ≥2 метрикам
                    после поправки БХ.
  multisig_test   — совместный критерий (Parisel-стиль): одновременно воспроизвести
                    все четыре ключевые сигнатуры; частичный список несоответствий
                    попадает в scope.
  transfer_test   — проверка переноса (Schwartz/HYPOTHESES H1b): параметры/правила,
                    подобранные на fit-половине, должны давать те же сигнатуры на
                    hold-половине; «подгонка под половину» → rejected.
  reader_test     — калиброванный тест прочтения: сначала power_check (известный
                    латинский текст под тем же шифрованием должен восстанавливаться
                    решателем), затем декодирование hold-половины против
                    перестановочного контроля.
"""
from __future__ import annotations

import math
import random
from collections import Counter

from ..registry import register_test
from ..signatures import SIG_KEYS, mean_sd
from .base import PowerCheck, Test, TestResult

CORE = ["junction_obe", "mattr_500", "hapax_share_of_types", "mean_word_glyphs"]


def _bh_reject(pvals: list[float], q: float) -> list[bool]:
    """Бенджамини–Хохберг: список решений «отвергнуть» по p-значениям."""
    n = len(pvals)
    order = sorted(range(n), key=lambda i: pvals[i])
    rej = [False] * n
    prev = 1.0
    for rank, idx in enumerate(reversed(order), start=1):
        i = n - rank + 1
        thresh = q * i / n
        prev = min(prev, thresh)
        if pvals[idx] <= prev:
            rej[idx] = True
    return rej


def p_from_z(z: float) -> float:
    """Двусторонняя нормальная p-оценка (без scipy: приближение через erfc)."""
    return math.erfc(abs(z) / math.sqrt(2))


@register_test
class JunctionTest(Test):
    test_id = "junction_test"
    description = "стык y|q через пробел (obs/exp; один и два глифа в конце; условное отношение)"

    METRICS = ["junction_obe", "junction_obe2"]

    def power_check(self, ctx, corpus, targets) -> PowerCheck:
        """Мощность: тест должен отличать рукопись от заведомо «бесстыковых» контролов.

        Контроли генерируются на лету (перестановка и внутрисловная цепь без
        переноса контекста) и должны получить |z| > 2 по junction_obe.
        """
        from ..hypotheses.generators import GlyphMarkov, WordShuffle
        from ..signatures import signature_of_lines, zscores

        full = targets["full"]
        zmin = 99.0
        for fam, params in ((WordShuffle, {}), (GlyphMarkov, {"k": 2, "cross_space": 0})):
            cand = fam(params)
            lines = cand.generate(ctx)
            sig = mean_signature([signature_of_lines(lines, cand.glyph_fn())])
            z = zscores(sig["metrics"], full["metrics"], full["spread"])
            if z["junction_obe"] is None:
                continue
            zmin = min(zmin, abs(z["junction_obe"]))
        return PowerCheck(zmin > 2.0, f"контроли дают |z|={zmin:.1f} по junction_obe (порог мощности 2)")

    def run(self, hypothesis, cand_lines, cand_sig, zs, targets, ctx, corpus) -> TestResult:
        zs_j = {m: zs.get(m) for m in self.METRICS if zs.get(m) is not None}
        if not zs_j:
            return TestResult(self.test_id, "uninformative",
                              note="стыковые метрики не определены у кандидата (другой алфавит/нет глифа y|q)")
        worst = max(abs(z) for z in zs_j.values())
        worst_m = max(zs_j, key=lambda m: abs(zs_j[m]))
        if worst > 3.0:
            return TestResult(
                self.test_id, "rejected",
                detail={m: round(z, 2) for m, z in zs_j.items()},
                scope=f"стык y|q не воспроизводится ({worst_m})",
                note=f"правило решения: |z|>3 по стыковой метрике (хуже всех {worst_m}: z={zs_j[worst_m]:+.1f})",
            )
        if worst < 1.0:
            return TestResult(self.test_id, "passed", detail={m: round(z, 2) for m, z in zs_j.items()})
        return TestResult(self.test_id, "inconclusive",
                          detail={m: round(z, 2) for m, z in zs_j.items()},
                          note="стык в серой зоне при данном объёме")


@register_test
class LexicalTest(Test):
    test_id = "lexical_test"
    description = "лексика при выровненном объёме (mattr, hapax, длина слова, H(w|prev), Zipf, повторы)"

    METRICS = ["mattr_500", "hapax_share_of_types", "mean_word_glyphs",
               "word_cond_entropy_bits_H(w|prev)", "zipf_slope_top1000",
               "immediate_repeat_share", "word_len_entropy_bits"]

    def run(self, hypothesis, cand_lines, cand_sig, zs, targets, ctx, corpus) -> TestResult:
        avail = {m: zs[m] for m in self.METRICS if zs.get(m) is not None and math.isfinite(zs[m])}
        if len(avail) < 3:
            return TestResult(self.test_id, "uninformative",
                              note=f"определено только {len(avail)} лексических метрик")
        pvals = [p_from_z(z) for z in avail.values()]
        rej = _bh_reject(pvals, 0.05)
        failed = [m for m, r in zip(avail.keys(), rej) if r and abs(avail[m]) > 3.0]
        detail = {m: round(z, 2) for m, z in avail.items()}
        if len(failed) >= 2:
            return TestResult(self.test_id, "rejected", detail=detail,
                              scope="лексика не воспроизводится при N=5000",
                              note="правило решения: |z|>3 по ≥2 метрикам после поправки БХ; метрики: " + ", ".join(failed))
        if not failed:
            return TestResult(self.test_id, "passed", detail=detail)
        return TestResult(self.test_id, "inconclusive", detail=detail,
                          note=f"одна метрика за порогом ({failed[0]}): требуется больший объём")


@register_test
class MultiSignatureTest(Test):
    test_id = "multisig_test"
    description = "совместный критерий (Parisel-стиль): ключевые сигнатуры воспроизводятся одновременно"

    def run(self, hypothesis, cand_lines, cand_sig, zs, targets, ctx, corpus) -> TestResult:
        avail = {m: zs[m] for m in CORE if zs.get(m) is not None}
        if len(avail) < len(CORE) - 1:
            return TestResult(self.test_id, "uninformative",
                              note=f"определено {len(avail)} из {len(CORE)} ключевых сигнатур")
        miss = [m for m, z in avail.items() if abs(z) > 3.0]
        detail = {m: round(z, 2) for m, z in avail.items()}
        if not miss:
            return TestResult(self.test_id, "passed", detail=detail,
                              note="все ключевые сигнатуры в интервалах цели")
        return TestResult(self.test_id, "rejected", detail=detail,
                          scope="совместный критерий не выполнен",
                          note="правило решения: все ключевые сигнатуры одновременно в интервале; вне интервала: " + ", ".join(miss))


@register_test
class TransferTest(Test):
    """Проверка переноса fit→hold (анти-подгонка; зарегистрированное правило H1b).

    Кандидат, обученный на fit-половине, должен воспроизводить сигнатуры
    hold-половины. Допуск по метрике: max(3·sd_hold, 10%·|цель|) — узкие окна
    дают слишком маленькое sd, поэтому чистые z-порогы сверхчувствительны
    (урок FINDINGS §13: модель раздела воспроизводила hold с ошибкой ≤0.04).
    Отказ фиксируется, только если на fit-половине метрика была в допуске,
    а на hold-половине вышла за допуск: это именно «подгонка под половину».
    """

    test_id = "transfer_test"
    description = "перенос fit→hold: правило, подобранное на одной половине, работает на другой"

    METRICS = ["junction_obe", "mean_word_glyphs", "mattr_500"]

    def _within(self, cand: float, tgt: float, sd: float) -> bool:
        tol = max(3.0 * sd, 0.10 * abs(tgt))
        return abs(cand - tgt) <= tol

    def run(self, hypothesis, cand_lines, cand_sig, zs, targets, ctx, corpus) -> TestResult:
        if "hold" not in targets or "fit" not in targets:
            return TestResult(self.test_id, "uninformative", note="нет сплита fit/hold в targets")
        from ..signatures import apply_alphabet, signature_of_lines

        hold_sig = apply_alphabet(
            mean_signature([signature_of_lines(cand_lines, hypothesis.glyph_fn())])["metrics"],
            hypothesis.alphabet,
        )
        detail = {}
        fitted_ok_but_hold_bad = []
        for m in self.METRICS:
            cand = hold_sig.get(m)
            if cand is None:
                continue
            tgt_h = targets["hold"]["metrics"].get(m)
            sd_h = targets["hold"]["spread"].get(m, 0.0)
            tgt_f = targets["fit"]["metrics"].get(m)
            sd_f = targets["fit"]["spread"].get(m, 0.0)
            if tgt_h is None or tgt_f is None:
                continue
            ok_h = self._within(float(cand), float(tgt_h), float(sd_h))
            ok_f = self._within(float(cand_sig.get(m, cand)), float(tgt_f), float(sd_f))
            detail[m] = {"fit": round(float(cand_sig.get(m, cand)), 3), "hold_target": round(float(tgt_h), 3),
                         "candidate": round(float(cand), 3), "fit_ok": ok_f, "hold_ok": ok_h}
            if ok_f and not ok_h:
                fitted_ok_but_hold_bad.append(m)
        if fitted_ok_but_hold_bad:
            return TestResult(self.test_id, "rejected", detail=detail,
                              scope="не переносится fit→hold",
                              note="правило решения: fit в допуске, hold вне допуска → подгонка под половину; метрики: "
                                   + ", ".join(fitted_ok_but_hold_bad))
        if detail and all(d["hold_ok"] for d in detail.values()):
            return TestResult(self.test_id, "passed", detail=detail)
        return TestResult(self.test_id, "inconclusive", detail=detail,
                          note="перенос в серой зоне при данном объёме")


def mean_signature(sigs: list[dict]) -> dict:
    """Среднее и sd сигнатур по списку окон (None пропускаются).

    Возвращает {"metrics": {...}, "spread": {...}, "defined": [...]}.
    """
    metrics: dict[str, float] = {}
    spread: dict[str, float] = {}
    defined: list[str] = []
    for key in SIG_KEYS:
        vals = [s[key] for s in sigs if s.get(key) is not None and math.isfinite(s[key])]
        if len(vals) == len(sigs) and vals:
            m, sd = mean_sd(vals)
            metrics[key] = m
            spread[key] = sd if sd > 0 else abs(m) * 0.02 + 1e-9
            defined.append(key)
    return {"metrics": metrics, "spread": spread, "defined": defined}


def reader_score(text: str, bigrams: dict[str, float]) -> float:
    """Средняя лог-вероятность биграмм текста (модель естественного языка)."""
    t = [c for c in text.lower() if c.isalpha()]
    if len(t) < 2:
        return float("-inf")
    import math as _m

    total = 0.0
    for a, b in zip(t, t[1:]):
        total += bigrams.get(a + b, bigrams.get("_", -12.0))
    return total / (len(t) - 1)


def latin_bigram_model(external_dir) -> dict[str, float]:
    """Биграммная модель латинского языка (additive smoothing) из UD-корпуса."""
    from ..hypotheses.generators import _source_words

    words = _source_words(external_dir, "la", min_words=20000)
    stream = "".join(words)
    bg = Counter(zip(stream, stream[1:]))
    uni = Counter(stream)
    model: dict[str, float] = {}
    for (a, b), c in bg.items():
        model[a + b] = math.log((c + 0.1) / (uni[a] + 0.1 * len(uni)))
    model["_"] = math.log(0.1 / (sum(uni.values()) + 0.1 * len(uni)))
    return model
