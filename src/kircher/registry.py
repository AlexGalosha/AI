"""Реестр плагинов: семейства гипотез и тесты регистрируются декораторами.

Расширение:
  - встроенные семейства — src/kircher/hypotheses/*.py;
  - пользовательские — файлы *.py в корневой папке plugins/ (авто-импорт);
    заготовка: python -m kircher plugin --name my_family.
В реестре имена уникальны; повторная регистрация с тем же именем заменяет
старую (позволяет переопределять встроенные семейства плагином).
"""
from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Type, TypeVar

if TYPE_CHECKING:  # pragma: no cover — только аннотации, без цикла импорта
    from .hypotheses.base import Hypothesis
    from .tests.base import Test

_REG_FAMILIES: dict[str, "Type[Hypothesis]"] = {}
_REG_TESTS: dict[str, "Type[Test]"] = {}
_PACKAGES_LOADED = False


def register_family(cls):
    _REG_FAMILIES[cls.family_id] = cls
    return cls


def register_test(cls):
    _REG_TESTS[cls.test_id] = cls
    return cls


T = TypeVar("T")


def get_family(family_id: str) -> "Type[Hypothesis]":
    ensure_plugins()
    if family_id not in _REG_FAMILIES:
        raise KeyError(f"семейство '{family_id}' не зарегистрировано")
    return _REG_FAMILIES[family_id]


def get_test(test_id: str) -> "Type[Test]":
    ensure_plugins()
    if test_id not in _REG_TESTS:
        raise KeyError(f"тест '{test_id}' не зарегистрирован")
    return _REG_TESTS[test_id]


def families() -> dict[str, "Type[Hypothesis]"]:
    ensure_plugins()
    return dict(_REG_FAMILIES)


def tests() -> dict[str, "Type[Test]"]:
    ensure_plugins()
    return dict(_REG_TESTS)


def _import_package(name: str) -> None:
    try:
        importlib.import_module(name)
    except Exception as e:  # noqa: BLE001 — сбой плагина не должен ронять движок
        print(f"[registry] предупреждение: пакет {name} не загружен: {e}", file=sys.stderr)


def _import_file(path: Path) -> None:
    mod_name = f"kircher_plugin_{path.stem}"
    try:
        spec = importlib.util.spec_from_file_location(mod_name, path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)
    except Exception as e:  # noqa: BLE001
        print(f"[registry] предупреждение: плагин {path.name} не загружен: {e}", file=sys.stderr)


def ensure_plugins() -> None:
    """Загружает встроенные пакеты (идемпотентно) и пользовательские плагины."""
    global _PACKAGES_LOADED
    if not _PACKAGES_LOADED:
        _PACKAGES_LOADED = True
        _import_package("kircher.hypotheses")
        _import_package("kircher.tests")
        from .config import default_root

        pdir = default_root() / "plugins"
        if pdir.is_dir():
            for f in sorted(pdir.glob("*.py")):
                if f.stem != "__init__":
                    _import_file(f)


def scaffold_plugin(root: Path, name: str) -> Path:
    """Создаёт заготовку пользовательского семейства в plugins/."""
    pdir = root / "plugins"
    pdir.mkdir(parents=True, exist_ok=True)
    path = pdir / f"{name}.py"
    if path.exists():
        raise FileExistsError(path)
    class_name = "".join(p.capitalize() for p in name.split("_")) or "MyFamily"
    path.write_text(
        f'''"""Пользовательское семейство гипотез: {name}.

Семейство = способ породить текст (или правило прочтения). Движок сам
подставит параметры, прогонит батарею тестов и запишет вердикт в реестр.
"""
from __future__ import annotations

import random

from kircher.hypotheses.base import GenContext, Hypothesis
from kircher.registry import register_family


@register_family
class {class_name}(Hypothesis):
    family_id = "{name}"
    summary = "опишите механизм одним предложением"

    @classmethod
    def default_params(cls) -> dict:
        return {{"p_reuse": 0.7}}  # параметры, которые будет менять поиск

    @classmethod
    def param_space(cls) -> dict:
        # диапазоны для мутаций и суррогатной модели
        return {{"p_reuse": (0.0, 1.0)}}

    def generate(self, ctx: GenContext) -> list[list[str]]:
        """Вернуть список строк слов (как транскрипция: list[list[str]])."""
        rng = random.Random(ctx.seed)
        lines: list[list[str]] = []
        budget = ctx.n_tokens
        while budget > 0:
            line = []
            for _ in range(min(ctx.line_lengths[len(lines) % len(ctx.line_lengths)], budget)):
                line.append("daiin")  # TODO: ваш механизм
                budget -= 1
            lines.append(line)
        return lines
''',
        encoding="utf-8",
    )
    return path
