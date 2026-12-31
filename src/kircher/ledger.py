"""Реестр испытаний: append-only JSONL.

Каждая запись — одна попытка: гипотеза, параметры, сигнатуры, вердикты тестов,
итоговый вердикт, дистанция, область действия отказа. Реестр — память движка:
по нему обучаются веса метрик, бандит и суррогатная модель, из него выводятся
исключения в базу знаний.
"""
from __future__ import annotations

import json
import time
from pathlib import Path


class Ledger:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existing = self.load()
        self._next_id = max((r.get("id", 0) for r in existing), default=0) + 1

    def append(self, record: dict) -> int:
        record = {"id": self._next_id, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), **record}
        self._next_id += 1
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record["id"]

    def next_id(self) -> int:
        return self._next_id

    def load(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return out

    def family_records(self, family_id: str) -> list[dict]:
        return [r for r in self.load() if r.get("family") == family_id]

    def best_of_family(self, family_id: str) -> dict | None:
        recs = [r for r in self.family_records(family_id) if r.get("composite") is not None
                and not (isinstance(r.get("composite"), float) and r["composite"] != r["composite"])]
        if not recs:
            return None
        return min(recs, key=lambda r: r["composite"])

    def aggregate(self) -> dict[str, dict]:
        """Статистика по семействам: n, доля отказов, лучшая дистанция, лучший id."""
        out: dict[str, dict] = {}
        for r in self.load():
            fam = r.get("family")
            if fam is None or r.get("verdict") == "skipped":
                continue
            d = out.setdefault(fam, {"n": 0, "rejected": 0, "passed": 0,
                                     "uninformative": 0, "inconclusive": 0,
                                     "best_composite": None, "best_id": None})
            d["n"] += 1
            v = r.get("verdict")
            if v in ("rejected", "passed", "uninformative", "inconclusive"):
                d[v] += 1
            c = r.get("composite")
            if isinstance(c, (int, float)) and c == c:
                if d["best_composite"] is None or c < d["best_composite"]:
                    d["best_composite"] = c
                    d["best_id"] = r.get("id")
        return out

    def all_metric_vectors(self) -> list[dict]:
        return [r.get("metrics", {}) for r in self.load() if r.get("metrics")]
