# H52: внешняя верификация на Referenzkorpus Mittelhochdeutsch (23.1 млн токенов)

03.01.2027. Источник: github.com/badw-dh/Mittelhochdeutsch-Korpus
(BAdW ReM, ветка arbeitsfassung, 103 текста, оригинальная орфография,
cp1252); + unimorph/gmh (739 парадигмных форм). Загрузка воспроизводима
через codeload.github.com.

## АТТЕСТАЦИИ НА 23.1М ТОКЕНОВ РЕАЛЬНОГО MHG

1. **-ol/-ole/-olen структуры существуют** (1872 токена): **olen 409**
   — дативы от ôl «МАСЛО» (главный носитель -ol в MHG); stuol 262
   «стул/трон»; schol 188; **chol 48** (см. ниже).
2. **ch/h ЧЕРЕДОВАНИЕ в MHG подтверждено**: chol/cholte/choln/cholde
   (48+49+22+16...) = holen/holte/holn «брать, доставать» в ch-
   орфографии (holn 14 — h-написание того же глагола). → VM ch-класс
   допускает h-чтение родного слоя; fonетика VM ch = MHG ch (H39)
   с h-вариантом.
3. **Причастия II на -an — ГЛАГОЛЬНЫЙ класс MHG** (getan 754, gewan
   311, gedan 122 — от tuon/gân/tuon): согласуется с H51 (al/am ρ0.96
   с глаголами); точное чтение al/am (причастие II? малый глагольный
   класс?) — открыто, но класс верифицирован внешне.
4. **-ant/-ande/-ende (26769)**: genant 793, kant 656 — причастия I/
   презентные — аттестация для VM -ant?-форм малых хвостов.
5. UniMorph/gmh: 739 парадигмных форм (N-категории NOM/GEN/DAT/ACC,
   V-формы) — методическая опора для будущих парадигмных тестов.

## ЧТЕНИЕ -ol: ДВЕ ВЕТКИ (открыто для Lexer-дефиниций)

- Ветка A (H49): -ol = номинализатор → «продукты операций»
  (chol = «тёрен-ое») — поддержана ρ=0.99 с native-классом.
- Ветка B (новая): -ol = ôl «МАСЛО» → chol = «тёрени-масло»,
  qokol = «варёное масло» (oleum coctum!), shol = «раствор-
  масло» — поддержана аттестацией olen (409) и lift'ом ol в
  B/P-жанрах (H30: масла в фарме/балнео!).
- Обе ветки НЕ противоречат materia medica; разрешение — полный
  Lexer (-ol дефиниции) + контекстный анализ ol-слов в VM.

## КАРТА РЕСУРСОВ (для будущих ходов)

- data/external/: mhg_plants.txt, mhg_lemmas.txt, mhg_verbs.txt,
  mhg_nouns.txt, an_latin.txt (AN ed.1491 ×19);
- Загрузчики: codeload.github.com (unimorph/gmh,
  badw-dh/Mittelhochdeutsch-Korpus@arbeitsfassung);
- woerterbuchnetz.de Lexer — недоступен из песочницы; обход — через
  GitHub-зеркала/CLARIN.
