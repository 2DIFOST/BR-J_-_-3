"""Вычисление констант на этапе трансляции."""

from confconv.errors import ConfigError, format_position
from confconv.nodes import Array, Declaration, Reference


def evaluate(items):
    """Выполнить объявления и вернуть значения верхнего уровня.

    Объявления обрабатываются строго по порядку, поэтому константу можно
    использовать только после её объявления.

    Аргументы:
        items: список узлов верхнего уровня, полученный от парсера.

    Возвращает:
        Список значений: целые числа, строки и вложенные списки.
    """
    constants = {}
    results = []
    for item in items:
        if isinstance(item, Declaration):
            declare(constants, item)
        else:
            results.append(resolve(item, constants))
    return results


def declare(constants, declaration):
    """Вычислить значение и сохранить константу в таблице.

    Исключения:
        ConfigError: константа с таким именем уже объявлена.
    """
    if declaration.name in constants:
        position = format_position(declaration.line, declaration.column)
        raise ConfigError(
            f"{position}: константа {declaration.name} уже объявлена"
        )
    constants[declaration.name] = resolve(declaration.value, constants)


def resolve(node, constants):
    """Преобразовать узел дерева в значение, подставив константы."""
    if isinstance(node, Reference):
        return lookup(constants, node)
    if isinstance(node, Array):
        return [resolve(item, constants) for item in node.items]
    return node.value


def lookup(constants, reference):
    """Найти значение константы по узлу обращения.

    Исключения:
        ConfigError: константа не объявлена выше по тексту.
    """
    try:
        return constants[reference.name]
    except KeyError:
        position = format_position(reference.line, reference.column)
        raise ConfigError(
            f"{position}: константа {reference.name} не объявлена"
        ) from None
