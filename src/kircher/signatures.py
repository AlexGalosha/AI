"""Сигнатуры: вектор метрик текста, целевые статистики, дистанция, веса.

Уровень — глиф EVA (docs/HYPOTHESES.md §1): глифовые и стыковые метрики
устойчивы к транскрипции, словные — вспомогательные. Сравнение всегда при
выровненном объёме (N=5000, FINDINGS §9).

Веса метрик адаптируются по истории испытаний (self-learning):
  weight(m) = prior(m) · reliability(m),
где reliability — доля испытаний в реестре, где метрика была определена и
конечна; метрики, постоянно отсутствующие у кандидатов, теряют вес.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from voynich.ivtff import glyphs_of
from voynich.metrics import Lines, metrics

from .corpus import bootstrap_windows

# Приоритет метрик (экспертный, до обучения; основания — FINDINGS §2, §9, §11)
PRIOR_WEIGHTS: dict[str, float] = {
    "junction_obe": 2.0,          # главный дискриминатор: стык y|q через пробел
    "junction_obe2": 1.5,         # то же, два глифа в конце
    "junction_profile_dist": 1.5,  # H8: расстояние lift-профиля пар, не скаляр (01.01.2027)
    "mattr_500": 1.0,
    "hapax_share_of_types": 1.0,
    "mean_word_glyphs": 1.0,
    "word_cond_entropy_bits_H(w|prev)": 0.75,
    "zipf_slope_top1000": 0.5,
    "glyph_cond_entropy_bits_H(g|prev)": 0.5,
    "glyph_entropy_bits": 0.5,
    "immediate_repeat_share": 0.5,
    "word_len_entropy_bits": 0.25,
}

# H8 (results/kircher/edge_coupling.json): топ-30 пар межсловного сцепления MS
# (последний глиф слова i | первый глиф слова i+1) и целевой lift
# log2((obs+1)/(exp+1)); exp — 200 перестановок порядка слов внутри строк.
# Пары фиксированы ДО новой кампании испытаний (см. HYPOTHESES H8, 01.01.2027).
TARGET_EDGES: dict[tuple[str, str], float] = {
    ("o", "r"): 2.13, ("o", "l"): 1.86, ("s", "a"): 1.73, ("r", "a"): 1.37,
    ("o", "k"): 1.25, ("k", "ch"): 0.93, ("l", "k"): 0.93, ("t", "ch"): 0.82,
    ("n", "cph"): 0.76, ("n", "cth"): 0.72, ("d", "a"): 0.66, ("y", "q"): 0.65,
    ("r", "e"): 0.64, ("o", "t"): 0.62, ("n", "sh"): 0.61, ("n", "ckh"): 0.59,
    ("r", "sh"): 0.57, ("d", "y"): 0.54, ("l", "e"): 0.53, ("n", "ch"): 0.52,
    ("d", "l"): 0.50, ("l", "sh"): 0.48, ("y", "l"): 0.47, ("n", "o"): 0.44,
    ("o", "cth"): 0.44, ("y", "r"): 0.43, ("l", "ch"): 0.43, ("r", "ch"): 0.42,
    ("l", "d"): 0.35, ("o", "s"): 0.33,
}

SIG_KEYS = list(PRIOR_WEIGHTS.keys())

# Метрики, не определённые для кандидатов в буквенном алфавите (буква ≠ глиф;
# FINDINGS §4): стыковые и глифовые показатели несопоставимы напрямую.
LETTERS_DROPPED = [
    "junction_obe", "junction_obe2", "mean_word_glyphs",
    "glyph_entropy_bits", "glyph_cond_entropy_bits_H(g|prev)", "word_len_entropy_bits",
    "junction_profile_dist",
]


def apply_alphabet(sig: dict[str, float | None], alphabet: str) -> dict[str, float | None]:
    """Для буквенных кандидатов убирает несопоставимые метрики."""
    if alphabet == "eva":
        return sig
    return {k: None if k in LETTERS_DROPPED else v for k, v in sig.items()}


def signature_of_lines(lines: Lines, glyph_fn=glyphs_of) -> dict[str, float | None]:
    """Сигнатура одного окна. None — метрика не определена (нет данных)."""
    m = metrics(lines, glyph_fn=glyph_fn)
    out: dict[str, float | None] = {}
    out["junction_obe"] = m.get("junction_yq_ratio")
    # стык с двумя глифами в конце: считаем отдельно (FINDINGS §7: dy→q, ey→q сильнее)
    pairs = end2 = yq2 = 0
    for line in lines:
        for a, b in zip(line, line[1:]):
            ga = glyph_fn(a)
            gb = glyph_fn(b)
            pairs += 1
            tail = "".join(ga[-2:]) if len(ga) >= 2 else None
            head = gb[:1]
            if tail is not None and tail.endswith("y"):
                end2 += 1
                if head == "q":
                    yq2 += 1
    start_q = sum(1 for line in lines for b in line[1:] if glyph_fn(b)[:1] == "q")
    out["junction_obe2"] = (yq2 / (end2 * start_q / pairs)) if (end2 and start_q and pairs) else None
    # H8: расстояние lift-профиля межсловных пар от целевого (TARGET_EDGES).
    # lift пары в окне = log2((obs+1)/(exp_indep+1)), exp_indep =
    # end_g * start_h / pairs (независимость краёв ≈ перестановочный ноль,
    # проверено edge_coupling). dist = среднее |lift_win − lift_target|.
    ends: Counter[str] = Counter()
    starts: Counter[str] = Counter()
    epairs = 0
    edge_obs: Counter = Counter()
    for line in lines:
        prev_g = None
        for w in line:
            gw = glyph_fn(w)
            if not gw:
                continue
            starts[gw[0]] += 1
            if prev_g is not None:
                ends[prev_g] += 1
                edge_obs[(prev_g, gw[0])] += 1
                epairs += 1
            prev_g = gw[-1]
    if epairs and edge_obs:
        dists = []
        for (g, h), tgt in TARGET_EDGES.items():
            exp = ends.get(g, 0) * starts.get(h, 0) / epairs
            lift = math.log2((edge_obs[(g, h)] + 1) / (exp + 1))
            dists.append(abs(lift - tgt))
        out["junction_profile_dist"] = sum(dists) / len(dists)
    else:
        out["junction_profile_dist"] = None
    out["mattr_500"] = m.get("mattr_500")
    out["hapax_share_of_types"] = m.get("hapax_share_of_types")
    out["mean_word_glyphs"] = m.get("mean_word_glyphs")
    out["word_cond_entropy_bits_H(w|prev)"] = m.get("word_cond_entropy_bits_H(w|prev)")
    out["zipf_slope_top1000"] = m.get("zipf_slope_top1000")
    out["glyph_cond_entropy_bits_H(g|prev)"] = m.get("glyph_cond_entropy_bits_H(g|prev)")
    out["glyph_entropy_bits"] = m.get("glyph_entropy_bits")
    out["immediate_repeat_share"] = m.get("immediate_repeat_share")
    out["word_len_entropy_bits"] = m.get("word_len_entropy_bits")
    return out


def mean_sd(values: list[float]) -> tuple[float, float]:
    n = len(values)
    if n == 0:
        return float("nan"), float("nan")
    mean = sum(values) / n
    if n < 2:
        return mean, 0.0
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return mean, math.sqrt(var)


@dataclass
class WeightModel:
    """Веса метрик: prior × reliability. Обучается по реестру испытаний."""

    weights: dict[str, float] = field(default_factory=lambda: dict(PRIOR_WEIGHTS))

    def learn(self, trials: list[tuple[dict[str, float | None], str]]) -> None:
        """reliability(m) = доля EVA-испытаний, где m определена (буквенные
        испытания не считаются против глифовых метрик — они для них «не в счёт»)."""
        eva = [m for m, alphabet in trials if alphabet == "eva"]
        if not eva:
            return
        for key in SIG_KEYS:
            defined = sum(1 for t in eva if t.get(key) is not None)
            rel = defined / len(eva)
            self.weights[key] = PRIOR_WEIGHTS[key] * (0.25 + 0.75 * rel)

    def of(self, key: str) -> float:
        return self.weights.get(key, PRIOR_WEIGHTS.get(key, 0.5))


def zscores(
    sig: dict[str, float | None],
    target_metrics: dict[str, float],
    target_spread: dict[str, float],
) -> dict[str, float | None]:
    """z-оценка кандидата относительно разброса целевых окон."""
    out: dict[str, float | None] = {}
    for key in SIG_KEYS:
        if sig.get(key) is None:
            out[key] = None
            continue
        sd = target_spread.get(key, 0.0)
        if not sd or not math.isfinite(sd) or sd <= 0:
            sd = abs(target_metrics.get(key, 1.0)) * 0.05 or 1e-6
        out[key] = (float(sig[key]) - target_metrics[key]) / sd
    return out


def composite_distance(zs: dict[str, float | None], weights: WeightModel) -> float:
    """Взвешенная средняя |z| по определённым метрикам. 0 = совпадение с целью."""
    num = den = 0.0
    for key, z in zs.items():
        if z is None or not math.isfinite(z):
            continue
        w = weights.of(key)
        num += w * abs(z)
        den += w
    return num / den if den else float("nan")


def distance_breakdown(zs: dict[str, float | None], weights: WeightModel) -> dict[str, float]:
    """Вклад метрик в дистанцию (для отчётов: что именно не воспроизводится)."""
    out = {}
    for key, z in zs.items():
        if z is None or not math.isfinite(z):
            continue
        out[key] = round(weights.of(key) * abs(z), 3)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def compute_targets(corpus, cfg) -> dict[str, dict]:
    """Целевые сигнатуры срезов: full, currier_A/B, fit, hold.

    Для каждого среза — cfg.windows бутстрэп-окон по cfg.volume токенов;
    сигнатура среза = среднее и sd по окнам. Результат кладётся в
    results/kircher/targets.json (команда prepare) и служит эталоном батареи.
    """
    from .tests.battery import mean_signature

    def one(lines: list[list[str]], name: str, n_tokens: int) -> dict:
        wins = bootstrap_windows(lines, min(n_tokens, cfg.volume), cfg.windows, cfg.seed + hash(name) % 1000)
        sig = mean_signature([signature_of_lines(w) for w in wins])
        sig["n_tokens"] = min(n_tokens, cfg.volume)
        sig["n_windows"] = len(wins)
        return sig

    out: dict[str, dict] = {}
    for sl in corpus.slices:
        total = sum(len(l) for l in sl.lines)
        if total < 500:
            continue  # срез слишком мал для стабильных оценок
        out[sl.name] = one(sl.lines, sl.name, total)
    fit_lines, hold_lines = corpus.fit_hold_lines()
    out["fit"] = one(fit_lines, "fit", sum(len(l) for l in fit_lines))
    out["hold"] = one(hold_lines, "hold", sum(len(l) for l in hold_lines))
    return out


def battery_selfcheck(targets: dict, alt_targets: dict) -> dict[str, bool]:
    """Проверка устойчивости метрик к транскрипции (docs/HYPOTHESES.md §1).

    Метрика считается устойчивой, если средние full по двум транскрипциям
    расходятся не больше чем на 2 объединённых sd. Неустойчивые метрики
    обнуляют вес (транскрипция — часть гипотезы; FINDINGS §2, ограничение).
    """
    stable: dict[str, bool] = {}
    a, b = targets.get("full"), alt_targets.get("full")
    if not a or not b:
        return {k: True for k in SIG_KEYS}
    for key in SIG_KEYS:
        if key not in a["metrics"] or key not in b["metrics"]:
            stable[key] = False
            continue
        pooled = (a["spread"][key] ** 2 + b["spread"][key] ** 2) ** 0.5 or 1e-9
        diff = abs(a["metrics"][key] - b["metrics"][key])
        stable[key] = diff / pooled <= 2.0
    return stable
