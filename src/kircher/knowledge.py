"""База знаний: исключённые семейства, перспективные направления, открытые вопросы.

Файл results/kircher/knowledge.json. Засев при первом запуске — состояние
на конец 2026: внутренние результаты этого репозитория (FINDINGS.md,
HYPOTHESES.md) и внешние работы (Schwartz 2026, Parisel 2026, Greshko 2025,
Layfield–Davis 2026, решения сообщества).

Принципы:
  - исключение всегда с областью действия (scope): отвергнут «официальный
    Naibbe с параметрами по умолчанию», а не «все гомофонные шифры»;
  - except_if — условия, при которых исключение не действует (новый вариант
    семейства снова допускается к испытанию);
  - uninformative ≠ rejected: неинформативный тест не исключает семейство,
    а переводит его в «открытые» с указанием, каких данных не хватает.
"""
from __future__ import annotations

import json
from pathlib import Path

SEED = {
    "version": "2026-12-31",
    "note": "Засев из FINDINGS.md / HYPOTHESES.md репозитория и обзора 2026 (docs/state-of-research.md).",
    "excluded": [
        {
            "family": "word_shuffle",
            "scope": "любые модели без порядка слов: стык y|q уничтожается (obs/exp 1.03 при цели ~1.7)",
            "except_if": {},
            "evidence": "FINDINGS §2, §9 (репо); воспроизводится движком как контроль мощности",
            "source": "внутренний результат",
        },
        {
            "family": "glyph_markov",
            "scope": "внутрисловные цепи без переноса контекста через пробел (cross_space=0)",
            "except_if": {"cross_space": 1},
            "evidence": "FINDINGS §2: стык 1.01 у внутрисловной цепи; 1.78–1.80 у цепи через пробел",
            "source": "внутренний результат",
        },
        {
            "family": "copy_modify",
            "scope": "упрощённая реализация copy-and-modify с параметрами по умолчанию",
            "except_if": {},
            "evidence": "FINDINGS §6: стык 1.00, hapax расходится; внешне: Schwartz 2026 — генератор Timm–Schinner не прошёл 7030 калиброванных испытаний",
            "source": "внутренний результат + Schwartz 2026 (preprint)",
        },
        {
            "family": "rugg_grille",
            "scope": "решётка Кардано с независимыми фрагментами",
            "except_if": {},
            "evidence": "FINDINGS §6: лексика и стык не совпадают; исторически решётка известна после датировки рукописи",
            "source": "внутренний результат + критика Rugg 2004",
        },
        {
            "family": "naive_monoalphabetic",
            "scope": "простые моноалфавитные подстановки в любых известных языках",
            "except_if": {},
            "evidence": "Schwartz 2026: 130 гипотез прочтения не прошли калиброванную проверку на отложенных страницах; state-of-research S09",
            "source": "Schwartz 2026 (preprint, BootLoops)",
        },
        {
            "family": "verbose_homophonic",
            "scope": "официальный шифр Naibbe с параметрами по умолчанию и без правила стыка (coupling=0)",
            "except_if": {"coupling": ">0"},
            "evidence": "FINDINGS §3, §9: лексика и стык не воспроизводятся; Schwartz 2026: опубликованное отображение Naibbe промахивается на ~1.5 бита/слово; свежие таблицы и правило стыка не исключены (H1b)",
            "source": "внутренний результат + Schwartz 2026 + Greshko 2025 (Cryptologia)",
        },
    ],
    "uninformative": [
        {
            "family": "anagram_cipher",
            "scope": "фиксированные анаграммы на известных языках",
            "why": "тест не отделяет верные прочтения от неверных (иврит/арабский): нужна мощность, а не отказ",
            "source": "Schwartz 2026 (октябрь): anagram-стадия неинформативна",
        },
    ],
    "promising": [
        {
            "topic": "гомофонный шифр с явным правилом стыка (H1b)",
            "why": "стык y|q воспроизводят только процессы, переносящие контекст через пробел; у гомофонного шифра такой механизм можно параметризовать (coupling) и проверить перенос fit→hold",
            "next_step": "калибровать coupling так, чтобы obs/exp попал в интервал цели; затем тест переноса между половинами и Currier A/B",
            "source": "HYPOTHESES.md H1b + FINDINGS §9",
        },
        {
            "topic": "цепь через пробел (cross_space) и её ограниченные варианты",
            "why": "единственный класс моделей, воспроизводящий стык (1.78–1.80); вопрос — воспроизводит ли он остальную сигнатуру и переносится ли между разделами",
            "next_step": "мутации k, ограничение контекста классами глифов; перенос по разделам",
            "source": "FINDINGS §9, §13",
        },
        {
            "topic": "генератор без ключа (повтор + копии + неологизмы)",
            "why": "Schwartz 2026: нарушает лишь 2–3 из 22 статистик — лучшее приближение среди бесстыковых генераторов",
            "next_step": "добавить позиционные привычки строки и сравнить по 22 статистикам Schwartz",
            "source": "Schwartz 2026 (preprint)",
        },
        {
            "topic": "порядок листов (сингулионы) и пересборка корпуса",
            "why": "Layfield–Davis 2026: тетрадь переплетена не в исходном порядке; контекстные статистики могли быть искажены переплётом",
            "next_step": "LSA-пересборка фолио (как у Layfield–Davis) и повтор целей; сравнить стабильность стыков",
            "source": "Layfield & Davis, Digital Medievalist 2026",
        },
        {
            "topic": "стратификация Currier A/B и разделы ($I)",
            "why": "Parisel 2026: разделение на два класса реально (89% на отложенных фолио); FINDINGS §13: параметры раздела переносятся внутри раздела",
            "next_step": "цели по разделам + перенос модели раздела на hold-страницы",
            "source": "Parisel 2026 (arXiv) + FINDINGS §13",
        },
        {
            "topic": "маргиналии первого листа (мультиспектр)",
            "why": "Davis 2025/2026: алфавиты Марци — попытка ключа XVI–XVII века; источник правил соответствия, которыми мог пользоваться владелец",
            "next_step": "получить мультиспектральные сканы (в песочнице недоступны); проверить, не описывают ли столбцы простой подстановочный класс",
            "source": "обзор 2026 (RBC-UA, Medieval Histories)",
        },
    ],
    "open": [
        {
            "topic": "корпус XV века той же тематики",
            "why": "для языковых гипотез (H3) нужен контроль «той же темы»; ProMeText есть, датировки не проверены",
        },
        {
            "topic": "независимая проверка транскрипции по скану",
            "why": "все транскрипции — одна традиция; скан Yale (GitHub Release) из песочницы недоступен",
        },
        {
            "topic": "физические зазоры между словами",
            "why": "стык на неуверенных пробелах (obs/exp 3.6, 30 пар) решает физическое измерение зазора",
        },
    ],
    "lessons": [
        "Тест без мощности не отвергает гипотезу (Schwartz 2026: калибровка решателем на скрытой латыни).",
        "Вердикт всегда с областью действия; новое значение параметра = новая гипотеза.",
        "Сравнение только при выровненном объёме; лексика сравнивается в окнах N=5000 (FINDINGS §9).",
        "Глифовый уровень устойчив к транскрипции, словный — нет (HYPOTHESES §1): неустойчивым метрикам вес 0.",
        "LLM-прочтения без воспроизводимого конвейера не рассматриваются (правило Voynich.Ninja; sysblok 2026).",
        "Контроль, подобранный после провала, не считается слепой проверкой (урок johnpippett, FINDINGS §15).",
    ],
}


def _similar_params(a: dict, b: dict, rel: float = 0.1) -> bool:
    """Похожи ли конфигурации параметров (числовые — в пределах rel, остальные — равны)."""
    keys = set(a) | set(b)
    for k in keys:
        va, vb = a.get(k), b.get(k)
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool):
            if abs(float(va) - float(vb)) > rel * max(abs(float(va)), abs(float(vb)), 1.0):
                return False
        elif va != vb:
            return False
    return True


class Knowledge:
    def __init__(self, path: Path):
        self.path = path
        if not path.exists():
            self.data = json.loads(json.dumps(SEED))
            self.save()
        else:
            self.data = json.loads(path.read_text(encoding="utf-8"))

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- исключения ---
    def is_excluded(self, family_id: str, params: dict | None = None) -> tuple[bool, str]:
        """(исключено?, причина).

        Запись об исключении НЕ действует, если:
          - выполнен except_if (условия допуска нового варианта, по И); или
          - у записи есть rejected_params и предложенные параметры отличаются
            от каждой отвергнутой конфигурации (новая конфигурация — новая
            гипотеза); записи без rejected_params действуют всегда.
        """
        params = params or {}
        for rec in self.data.get("excluded", []):
            if rec.get("family") != family_id:
                continue
            except_if = rec.get("except_if") or {}
            if except_if:
                satisfied = True
                for key, want in except_if.items():
                    got = params.get(key)
                    if isinstance(want, str) and want.startswith(">"):
                        satisfied = satisfied and got is not None and float(got) > float(want[1:])
                    elif isinstance(want, str) and want.startswith("<"):
                        satisfied = satisfied and got is not None and float(got) < float(want[1:])
                    else:
                        satisfied = satisfied and got == want
                if satisfied:
                    continue  # запись допускает этот вариант
                return True, rec.get("scope", "")
            # запись без except_if: действует, если параметры похожи на отвергнутые
            rp = rec.get("rejected_params") or []
            if rp and not any(_similar_params(params, p) for p in rp):
                continue  # новая конфигурация — не отвергалась
            return True, rec.get("scope", "")
        return False, ""

    def exclude(self, family_id: str, scope: str, evidence: str,
                except_if: dict | None = None, generation: int | None = None,
                rejected_params: list[dict] | None = None) -> bool:
        for rec in self.data.get("excluded", []):
            if rec.get("family") == family_id and rec.get("scope") == scope:
                # дополняем список отвергнутых конфигураций; generation (момент
                # исключения / последней активности retest) здесь НЕ трогаем —
                # иначе TTL повторных попыток никогда не наступит
                if rejected_params:
                    old = rec.setdefault("rejected_params", [])
                    for p in rejected_params:
                        if p not in old:
                            old.append(p)
                    self.save()
                return False
        self.data.setdefault("excluded", []).append(
            {"family": family_id, "scope": scope, "except_if": except_if or {},
             "rejected_params": rejected_params or [],
             "generation": generation, "evidence": evidence, "source": "автоисключение движка"}
        )
        self.save()
        return True

    def block_config(self, family_id: str, params: dict) -> None:
        """Фиксирует отвергнутую конфигурацию в автоисключениях семейства."""
        changed = False
        for rec in self.data.get("excluded", []):
            if rec.get("family") == family_id and rec.get("source") == "автоисключение движка":
                old = rec.setdefault("rejected_params", [])
                if params and dict(params) not in old:
                    old.append(dict(params))
                    changed = True
        if changed:
            self.save()

    def lift_auto_exclusions(self, family_id: str) -> int:
        """Снимает автоисключения семейства (успешная повторная попытка).
        Засеянные записи (литература/репо) не трогаются."""
        recs = self.data.get("excluded", [])
        before = len(recs)
        self.data["excluded"] = [r for r in recs
                                 if not (r.get("family") == family_id and r.get("source") == "автоисключение движка")]
        removed = before - len(self.data["excluded"])
        if removed:
            self.save()
        return removed

    def touch_exclusion(self, family_id: str, generation: int) -> None:
        """Обновляет поколение исключения (повторная попытка не помогла)."""
        for rec in self.data.get("excluded", []):
            if rec.get("family") == family_id and rec.get("source") == "автоисключение движка":
                rec["generation"] = generation
        self.save()

    def note_uninformative(self, family_id: str, why: str) -> None:
        for rec in self.data.get("uninformative", []):
            if rec.get("family") == family_id:
                return
        self.data.setdefault("uninformative", []).append(
            {"family": family_id, "scope": "см. примечание", "why": why, "source": "движок"}
        )
        self.save()
