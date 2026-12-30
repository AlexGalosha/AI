"""Парсер транскрипций в формате IVTFF 2.0 (EVA-алфавит).

Правила (по спецификации IVTFF 2.0 и docs/eva_alphabet.md репозитория voynich-data):
  .        уверенный пробел между словами
  ,        неуверенный пробел (transcriber сомневался)
  <->,<~>  разрыв текста рисунком; это пробел
  [a:b]    вариант чтения; берём первый (a), самый вероятный
  {ct}     лигатура; скобки убираем, глиф сохраняем
  @NNN;    высокий ASCII-глиф, один символ
  ?        нечитаемый символ (в словах сохраняем)
  /        перенос строки внутри одной записи (склеиваем)
  <!...>   комментарий, <%> и <$> — абзацы, <@X=y> — смена переменной со следующей строки
Строка локуса: <f1r.1,@P0>   текст;   заголовок страницы: <f1r>  <! $Q=A $L=A ... >
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

LOCUS_RE = re.compile(r"^<(?P<page>[^>.,\s]+)(?:\.(?P<line>[^,>\s]+))?(?:,(?P<para>[^>\s]+))?>\s*(?P<text>.*)$")
PAGE_HEADER_RE = re.compile(r"^<(?P<page>[^>.,\s]+)>\s*<!\s*(?P<vars>.*?)>\s*$")
VAR_RE = re.compile(r"\$([A-Z])=([^\s>]+)")
TAG_RE = re.compile(r"<@([A-Z])=([^>]*)>")
GLYPH_RE = re.compile(r"@\d+;|cth|ckh|cph|cfh|ch|sh|[a-z?'*!]")


@dataclass
class Locus:
    """Одна строка текста (локус), уже очищенная от разметки."""

    page: str                      # f1r, f1v, f57v2 ...
    locus: str                     # f1r.1
    line: str | None               # номер строки на странице
    raw: str                       # текст как в файле (после тегов локуса)
    text: str                      # текст с разметкой, очищенный от комментариев и вариантов
    currier: str | None = None     # $L: A или B
    hand: str | None = None        # $H
    illustration: str | None = None  # $I
    vars: dict[str, str] = field(default_factory=dict)


def _strip_markup(text: str, variant: int = 0) -> str:
    """Убирает комментарии, теги, абзацы; выбирает вариант [a:b] (variant=0 — первый)."""
    t = re.sub(r"<!.*?>", "", text)          # комментарии
    t = re.sub(r"<@[A-Z]=[^>]*>", "", t)     # теги переменных (обрабатываются отдельно)
    t = t.replace("<%>", "").replace("<$>", "")
    t = t.replace("<->", ".").replace("<~>", ".")
    def _pick(m: re.Match) -> str:
        opts = m.group(1).split(":")
        return opts[variant] if variant < len(opts) else opts[0]
    t = re.sub(r"\[([^\]]*)\]", _pick, t)  # [a:b] -> a (variant=0); variant=1 -> b; [:y] -> "" (первый)
    t = re.sub(r"\{([^}]*)\}", r"\1", t)     # {ct} -> ct
    t = re.sub(r"\s+", "", t)
    t = t.replace("/", "")                   # перенос строки склеиваем
    return t


def load_ivtff(path: str | Path, variant: int = 0) -> list[Locus]:
    """Читает IVTFF-файл и возвращает список локусов в порядке файла.

    variant: какой вариант чтения [a:b:c] брать (0 — первый, самый вероятный; 1 — второй; ...)."""
    path = Path(path)
    loci: list[Locus] = []
    page_vars: dict[str, dict[str, str]] = {}
    cur: dict[str, str] = {}
    current_page: str | None = None

    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.rstrip()
        if not line or line.startswith("#"):
            continue

        header = PAGE_HEADER_RE.match(line)
        if header:
            current_page = header.group("page")
            cur = dict(VAR_RE.findall(header.group("vars")))
            page_vars[current_page] = cur
            continue

        m = LOCUS_RE.match(line)
        if not m:
            continue
        page = m.group("page")
        line_no = m.group("line")
        locus_id = f"{page}.{line_no}" if line_no else page
        if page != current_page:
            current_page = page

        body = m.group("text")
        # теги <@X=y> меняют переменные со следующих строк
        for var, val in TAG_RE.findall(body):
            cur = dict(cur)
            cur[var] = val
        text = _strip_markup(body, variant)
        loci.append(
            Locus(
                page=page,
                locus=locus_id,
                line=line_no,
                raw=body.strip(),
                text=text,
                currier=cur.get("L"),
                hand=cur.get("H"),
                illustration=cur.get("I"),
                vars=dict(cur),
            )
        )
    return loci


def words_of(text: str, uncertain_spaces: str = "split") -> list[str]:
    """Слова из очищенного текста.

    uncertain_spaces: 'split' — неуверенный пробел (,) разделяет слова;
                      'join'  — не разделяет (слово продолжается).
    """
    pattern = r"[.,]" if uncertain_spaces == "split" else r"\."
    # слово без единого глифа (только «?» или пусто) не считаем — так же, как voynich-data
    return [w for w in re.split(pattern, text) if re.search(r"[a-z@]", w)]


def glyphs_of(word: str) -> list[str]:
    """Глифы слова: сложные (ch, sh, cth...) — одним элементом, @NNN; — одним."""
    return GLYPH_RE.findall(word)
