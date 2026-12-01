"""Формирование выходного текста в формате YAML."""

import json

DOCUMENT_SEPARATOR = "---\n"
LIST_MARKER = "- "
LIST_INDENT = "  "
EMPTY_LIST = "[]"


def render_scalar(value):
    """Вернуть YAML-представление числа или строки.

    Строки выводятся в двойных кавычках; экранирование JSON является
    допустимым экранированием YAML.
    """
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def render_list(items):
    """Вернуть строки блочной YAML-последовательности."""
    if not items:
        return [EMPTY_LIST]
    lines = []
    for item in items:
        nested = render_value(item)
        lines.append(LIST_MARKER + nested[0])
        lines.extend(LIST_INDENT + line for line in nested[1:])
    return lines


def render_value(value):
    """Вернуть строки YAML для значения произвольной вложенности."""
    if isinstance(value, list):
        return render_list(value)
    return [render_scalar(value)]


def to_yaml(values):
    """Преобразовать значения верхнего уровня в текст YAML.

    Каждое значение верхнего уровня становится отдельным YAML-документом.
    Документы разделяются строкой ``---``.

    Аргументы:
        values: список целых чисел, строк и вложенных списков.
    """
    documents = ["\n".join(render_value(value)) + "\n" for value in values]
    return DOCUMENT_SEPARATOR.join(documents)
