# AI

Исследование манускрипта Войнича (Yale Beinecke MS 408): данные, базовая статистика, контрольные эксперименты.

**Статус:** расшифровка не получена. Ни одно прочтение не принято экспертами. Задача сейчас — воспроизводимые измерения и контроли.

## Структура

- `PLAN.md` — план работ и критерии успеха.
- `docs/sources.tsv` — каталог литературы.
- `docs/state-of-research.md` — обзор состояния исследований.
- `docs/DATA.md` — происхождение и лицензии данных.
- `data/manifest.tsv` — SHA-256 загруженных транскрипций.
- `src/voynich/` — парсер IVTFF (`ivtff.py`) и статистики (`stats.py`).
- `scripts/fetch_data.py` — загрузка транскрипций с проверкой хэшей.
- `scripts/baseline.py` — базовые статистики, результаты в `results/baseline/`.
- `scripts/section_analysis.py` — разделы рукописи (тег `$I`) × Currier, прогноз по разделам; результаты в `results/sections/`.
- `scripts/section_model.py` — цепь с параметрами по разделам, проверка на отложенных страницах; результаты в `results/sections/`.
- `tests/` — тесты парсера (`pytest`).

## Быстрый старт

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python scripts/fetch_data.py          # скачать и проверить транскрипции
.venv/bin/python -m pytest -q                   # тесты
.venv/bin/python scripts/baseline.py ZL3b-n.txt # базовые статистики
```

## Правила

- Сторонние данные не коммитятся (`data/raw/`, `data/external/`). В git — код, манифесты, результаты.
- Каждый вывод помечается: «установлено», «гипотеза», «не проверено».
