"""Суррогатная модель: предсказание дистанции по (семейство, параметры).

Ridge-регрессия на признаках: one-hot семейства + нормированные параметры.
Переобучается после каждого поколения по реестру. Используется стратегией
для отбора параметров: из сетки кандидатов берутся те, у кого предсказанная
дистанция минимальна, с бонусом неопределённости (разброс бутстрэп-ансамбля).

Это и есть «самообучение» движка: чем больше испытаний, тем точнее
предсказание и тем целенаправленнее мутации.
"""
from __future__ import annotations

import math
import random

import numpy as np

from ..hypotheses.base import Hypothesis
from ..registry import families


class Surrogate:
    def __init__(self, l2: float = 1.0):
        self.l2 = l2
        self.w: np.ndarray | None = None
        self.mean: float = 0.0
        self.feature_names: list[str] = []
        self.family_names: list[str] = []

    # ---- представление ----
    def _vec(self, family_id: str, feats: dict[str, float]) -> list[float]:
        fam = [1.0 if f == family_id else 0.0 for f in self.family_names]
        pars = [float(feats.get(name, 0.0)) for name in self.feature_names]
        return [1.0, *fam, *pars]

    def fit(self, trials: list[dict]) -> bool:
        """trials — записи реестра с composite и признаками (params, family)."""
        rows: list[list[float]] = []
        ys: list[float] = []
        fams = sorted({r["family"] for r in trials if r.get("family")})
        names: set[str] = set()
        for r in trials:
            if r.get("composite") is None or r.get("composite") != r.get("composite"):
                continue
            names |= set(r.get("features", {}).keys())
        if len(trials) < 4 or not fams:
            return False
        self.family_names = fams
        self.feature_names = sorted(names)
        for r in trials:
            c = r.get("composite")
            if c is None or c != c:
                continue
            rows.append(self._vec(r["family"], r.get("features", {})))
            ys.append(float(c))
        X = np.array(rows, dtype=float)
        # выбросы (z-стык до +65 у случайных конфигураций) не должны диктовать регрессию
        y = np.array([min(v, 30.0) for v in ys], dtype=float)
        self.mean = float(y.mean())
        # ridge: (X^T X + λI)^-1 X^T (y - mean)
        lam = self.l2 * np.eye(X.shape[1]) * max(1.0, X.shape[0] / 10.0)
        A = X.T @ X + lam
        b = X.T @ (y - self.mean)
        try:
            self.w = np.linalg.solve(A, b)
        except np.linalg.LinAlgError:
            return False
        return True

    def predict(self, family_id: str, feats: dict[str, float]) -> float:
        if self.w is None:
            return float("nan")
        x = np.array(self._vec(family_id, feats), dtype=float)
        return float(self.mean + x @ self.w)

    def predict_with_noise(self, family_id: str, feats: dict[str, float],
                           rng: random.Random, n_boot: int = 8) -> tuple[float, float]:
        """Предсказание и разброс (джиттер весов) — бонус неопределённости."""
        if self.w is None:
            return float("nan"), 1.0
        preds = []
        x = np.array(self._vec(family_id, feats), dtype=float)
        scale = np.sqrt(self.l2) / max(1.0, math.sqrt(len(self.family_names)))
        for _ in range(n_boot):
            jitter = self.w + rng.gauss(0, scale * max(1e-3, float(np.std(self.w))))
            preds.append(float(self.mean + x @ jitter))
        mu = sum(preds) / len(preds)
        sd = (sum((p - mu) ** 2 for p in preds) / len(preds)) ** 0.5
        return mu, sd

    def propose_params(self, family_cls: type[Hypothesis], rng: random.Random,
                       n_samples: int = 24) -> dict:
        """Лучшие параметры из случайной сетки: min(предсказание) − 0.3·неопределённость."""
        if self.w is None:
            return family_cls.default_params()
        best, best_score = None, float("inf")
        for _ in range(n_samples):
            probe = family_cls({**family_cls.default_params()})
            params = probe.mutate(rng, scale=1.0)
            probe2 = family_cls(params)
            mu, sd = self.predict_with_noise(family_cls.family_id, probe2.feature_vector(), rng)
            if mu != mu:
                continue
            score = mu - 0.3 * sd
            if score < best_score:
                best, best_score = params, score
        return best or family_cls.default_params()
