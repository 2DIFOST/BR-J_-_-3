"""Узлы синтаксического дерева учебного конфигурационного языка."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Number:
    """Целое число."""

    value: int


@dataclass(frozen=True)
class Text:
    """Строка без обрамляющих символов ``@"`` и ``"``."""

    value: str


@dataclass(frozen=True)
class Array:
    """Массив значений, возможно вложенный."""

    items: list = field(default_factory=list)


@dataclass(frozen=True)
class Reference:
    """Вычисление константы ``![ИМЯ]`` с позицией в тексте."""

    name: str
    line: int
    column: int


@dataclass(frozen=True)
class Declaration:
    """Объявление константы ``def ИМЯ := значение;``."""

    name: str
    value: object
    line: int
    column: int
