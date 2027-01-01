# Данные: происхождение, лицензии, как получить

Сторонние данные не хранятся в git. Они скачиваются скриптами; в репозитории лежат манифест с SHA-256 и это описание.

## Транскрипции (data/raw/, скачиваются `python scripts/fetch_data.py`)

| Файл | Что это | Источник | Лицензия |
|---|---|---|---|
| ZL3b-n.txt | Zandbergen–Landini, EVA, v3b (13.05.2025). **Основная** | voynich.nu (зеркало: noah-chelednik/voynich-data) | CC0 (заявлено voynich.nu) |
| IT2a-n.txt | Takahashi, EVA, v2a | voynich.nu | CC0 (заявлено) |
| IT_ivtff_1a.txt | Takahashi, v1a | voynich.nu | CC0 (заявлено) |
| RF1b-e.txt | Референсная транскрипция (GC+ZL) | voynich.nu | уточнить |
| VT0e-n.txt | Takahashi для voynichese.com | voynich.nu | CC0 (заявлено) |
| CD2a-n.txt | Currier (алфавит Currier) | voynich.nu | CC0 (заявлено) |
| FG2a-n.txt | First Study Group (алфавит FSG) | voynich.nu | CC0 (заявлено) |
| GC2a-n.txt | Glen Claston | voynich.nu | CC0 (заявлено) |
| LSI_ivtff_0d.txt | Landini–Stolfi Interlinear (несколько читателей на строку) | voynich.nu / зеркало lobsterflo/voynich-manuscript | уточнить |

Лицензия CC0 указана со слов voynich.nu (см. `license_statement` в `sources.yaml` репозитория noah-chelednik/voynich-data). Перед публикацией стоит перепроверить на сайте.

Формат: IVTFF 2.0 (спецификация внутри voynich-data, `docs/eva_alphabet.md`). Правила разбора — в `src/voynich/ivtff.py`.

## Контрольные тексты (data/external/, `git clone` вручную или через скрипт)

| Репозиторий | Что | Лицензия | Для чего |
|---|---|---|---|
| greshko/naibbe-cipher | Реализация шифра Naibbe (Greshko 2025) | MIT (с условием цитирования) | контроль: «подделка», которая воспроизводит часть статистик |
| UniversalDependencies/UD_Latin-PROIEL | Латинский корпус (CoNLL-U, текст) | CC BY-NC-SA | контроль: естественный латинский текст |
| UniversalDependencies/UD_Italian-ISDT | Итальянский корпус | CC BY-NC-SA | контроль: естественный итальянский текст |
| ProMeText/multilingual-segmentation-dataset | Средневековые тексты XIII–XVI вв. (raw + segmented); пути: data/external/ProMeText-segmentation/data/training_data/raw/{it,la,...} (23 файла it, 26 la) | CC BY-NC-SA 4.0 (заявлено авторами, перепроверить) | контроль «той же темы» для H3 и калибровка мощности reader-теста (клонирован 31.12.2026, git clone --depth 1) |

Корпусы UD — только для локального некоммерческого исследования, в git не коммитятся.

## Скан манускрипта Yale (Beinecke MS 408)

- Файл: `beinecke-ms408-yale.pdf`, 118 428 581 байт (~117 МБ). Больше лимита git, поэтому в репозитории не хранится.
- Хранится как **GitHub Release** `2002046` (asset `2002046.pdf`) в AlexGalosha/AI. Размер совпадает с зеркалом lobsterflo/voynich-manuscript (тот же размер, предположительно тот же файл; хэш не сверен).
- Загрузка: `python scripts/fetch_data.py --scan` (нужен `gh`).
- Из песочницы скачать asset нельзя: `release-assets.githubusercontent.com` недоступен. Поэтому скан в анализе пока не используется.
- Источник: https://collections.library.yale.edu/catalog/2002046
- **voynich.nu напрямую** и **raw.githubusercontent.com** недоступны. Файлы берутся через `git clone` зеркал на github.com.

## Постраничные сканы (scripts/fetch_scans.py, запускается у оператора)

Источники на выбор: Wikimedia Commons (по умолчанию, полный комплект Beinecke 2016),
официальный IIIF Yale (каталог https://collections.library.yale.edu/catalog/2002046,
если URI манифеста изменился — передать через --manifest), произвольный item archive.org.
Разрешение: --width N | --full. Имена результата: f1r.jpg … f116v.jpg (как в docs/).
Докачка при повторном запуске; --list — сухой прогон; --self-test — офлайн-проверка парсеров.

- Для коммита в репозиторий: `python scripts/fetch_scans.py --width 1200 --out docs/pages_hi`
  (~60–80 МБ на 232 страницы; docs/ не в игноре).
- Для локального анализа без коммита: `--width 4000 --out data/raw/pages_hi` (data/raw/ в .gitignore).

## Сканы оператора (data/pageNNN.jpg, 213 шт. = ПОЛНЫЙ комплект Yale)

Набор полон: цифровая коллекция Beinecke содержит 213 изображений (обложки,
204 страницы текста/рисунков, форзацы, обрезы, корешок). Авторитетная карта
«страница -> фолио»: data/voynich_yale_page_folio.csv (от оператора, 01.01.2027);
применение: scripts/apply_folio_map.py -> results/scans/pages_map.{json,md},
копии с именами фолио в data/raw/pages_hi/ (gitignored).

- 102 фолио присутствуют (204 стороны: single 185, разворотов 5, частей 11,
  смешанных 3); утраченные листы (нет в коллекции): **12, 59-64, 74, 91-92,
  97-98, 109-110** (14 листов);
- развороты одним изображением: p126=f69v+f70r, p130=f71v+f72r, p156=f85r+f86v,
  p158=f85v+f86r (розетки), p162=f88v+f89r (+ ещё p164=f89v+f90r);
  «части» (part1/part2) — в основном АЛЬТЕРНАТИВНЫЕ снимки (сложенное состояние
  листа), не продолжения: сшиты только проверенные сегменты f70v, f72v
  (scripts/stitch_foldouts.py -> results/scans/foldouts.md, файлы .full.jpg);
  f90v — единственная часть; у f85r/f86v/f89v/f101v/f102v сшивки нет,
  привязка панелей к локусам — ручная работа;
- фолд-ауты f67/f68: в ZL3b текст делится на панели (f67r1, f67r2, f68v1…),
  Yale снимает лист целиком — при сличении кропить по локусам;
- NCC-спот-проверка карты: 9/9 совпадений с миниатюрами docs/; f116v (page206)
  верифицирована визуально по маргиналиям.
