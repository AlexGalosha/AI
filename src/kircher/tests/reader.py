"""Reader-тест: калиброванная проверка правила прочтения.

Методология Schwartz 2026: правило чтения имеет право на вердикт только после
проверки мощности — известный латинский текст, спрятанный под тем же
шифрованием, должен восстанавливаться тем же решателем. Без мощности вердикт —
uninformative, а не rejected.

Реализованный решатель — частотно-алфавитный (жадное сопоставление частот глифов
и латинских букв) + биграммная модель латинского языка. Кандидат-гипотеза
(kind=reader) обязан реализовать fit(ctx)/decode(lines) → plaintext-строки.
"""
from __future__ import annotations

import random
from collections import Counter

from ..registry import register_test
from .base import PowerCheck, Test, TestResult
from .battery import latin_bigram_model, reader_score


@register_test
class ReaderTest(Test):
    test_id = "reader_test"
    description = "декодирование hold-половины против перестановочного контроля; с проверкой мощности"

    def power_check(self, ctx, corpus, targets) -> PowerCheck:
        """Известный латинский текст под простым гомофонным шифром восстанавливается?"""
        from ..hypotheses.generators import VerboseHomophonic

        try:
            bigrams = latin_bigram_model(ctx.external_dir)
            fam = VerboseHomophonic({"source": "la", "p2": 0.55, "coupling": 0.0})
            lines = fam.generate(ctx)
        except Exception as e:  # noqa: BLE001
            return PowerCheck(False, f"power_check не выполним: {e}")
        # «расшифровщик» здесь — прямое частотное сопоставление глифов и букв источника
        glyph_freq = Counter(g for line in lines for w in line for g in fam.glyph_fn()(w))
        letters = "etaoinshrdlucmfwypvbgkqjxz"
        mapping = {g: letters[i] for i, (g, _) in enumerate(glyph_freq.most_common(len(letters)))}
        decoded = "".join(mapping.get(g, "?") for line in lines for w in line for g in fam.glyph_fn()(w))
        control = list(decoded)
        random.Random(0).shuffle(control)
        score, ctrl = reader_score(decoded, bigrams), reader_score("".join(control), bigrams)
        ok = score > ctrl + 0.5
        return PowerCheck(ok, f"латынь под шифром: score={score:.2f} против контроля {ctrl:.2f}")

    def run(self, hypothesis, cand_lines, cand_sig, zs, targets, ctx, corpus) -> TestResult:
        # cand_lines для reader-гипотез — декодированный текст hold-половины
        bigrams = latin_bigram_model(ctx.external_dir)
        decoded = " ".join(w for line in cand_lines for w in line)
        score = reader_score(decoded, bigrams)
        rng = random.Random(7)
        ctrl_scores = []
        toks = list(decoded)
        for _ in range(20):
            rng.shuffle(toks)
            ctrl_scores.append(reader_score("".join(toks), bigrams))
        mean_ctrl = sum(ctrl_scores) / len(ctrl_scores)
        # сравнение с распределением контроля (одностороннее)
        better = sum(1 for s in ctrl_scores if s >= score)
        detail = {"score": round(score, 3), "control_mean": round(mean_ctrl, 3),
                  "rank_vs_control": better}
        if better <= 1:  # лучше ~95% перестановок
            return TestResult(self.test_id, "passed", detail=detail,
                              note="декодирование читаемее перестановочного контроля")
        if better >= 10:
            return TestResult(self.test_id, "rejected", detail=detail,
                              scope="декодированный текст не читаемее случайной перестановки тех же знаков",
                              note="правило решения: не лучше 50% перестановок → rejected")
        return TestResult(self.test_id, "inconclusive", detail=detail,
                          note="пограничная читаемость; нужен независимый материал")
