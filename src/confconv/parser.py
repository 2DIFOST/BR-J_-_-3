"""Синтаксический разбор учебного конфигурационного языка.

Разбор выполняется специализированной библиотекой pyparsing. Результатом
является список узлов верхнего уровня: объявлений и значений.
"""

from pyparsing import (
    Forward,
    Keyword,
    Literal,
    Optional,
    ParseBaseException,
    Regex,
    StringEnd,
    Suppress,
    ZeroOrMore,
    col,
    lineno,
)

from confconv.errors import ConfigError, format_position
from confconv.nodes import Array, Declaration, Number, Reference, Text

COMMENT_PATTERN = r"\|\|[^\n]*"
NUMBER_PATTERN = r"[+-]?\d+"
STRING_PATTERN = r'@"[^"]*"'
NAME_PATTERN = r"[A-Z]+"
STRING_PREFIX = '@"'
EXPECTED_PREFIX = "Expected "
FOUND_LIMIT = 20
END_OF_INPUT = "конец ввода"


def make_number(tokens):
    """Создать узел числа из токена."""
    return Number(int(tokens[0]))


def make_text(tokens):
    """Создать узел строки, отбросив префикс ``@"`` и закрывающую кавычку."""
    return Text(tokens[0][len(STRING_PREFIX):-1])


def make_array(tokens):
    """Создать узел массива из разобранных элементов."""
    return Array(list(tokens))


def make_reference(source, location, tokens):
    """Создать узел вычисления константы с позицией в тексте."""
    return Reference(
        tokens[0], lineno(location, source), col(location, source)
    )


def make_declaration(source, location, tokens):
    """Создать узел объявления константы с позицией в тексте."""
    name, value = tokens
    return Declaration(
        name, value, lineno(location, source), col(location, source)
    )


def build_value(name):
    """Собрать правило значения: число, строка, массив или обращение.

    Аргументы:
        name: правило имени константы.
    """
    value = Forward()
    number = Regex(NUMBER_PATTERN).set_name("число")
    number.set_parse_action(make_number)
    text = Regex(STRING_PATTERN).set_name("строка")
    text.set_parse_action(make_text)
    elements = Optional(value + ZeroOrMore(Suppress(",") - value))
    array = Suppress(Literal("({")) - elements - Suppress(Literal("})"))
    array.set_name("массив").set_parse_action(make_array)
    reference = Suppress(Literal("![")) - name - Suppress("]")
    reference.set_name("обращение к константе")
    reference.set_parse_action(make_reference)
    value <<= (number | text | array | reference).set_name("значение")
    return value


def build_grammar():
    """Собрать полную грамматику входного текста."""
    name = Regex(NAME_PATTERN).set_name("имя")
    value = build_value(name)
    declaration = (
        Suppress(Keyword("def")) - name - Suppress(":=") - value
        - Suppress(";")
    )
    declaration.set_name("объявление").set_parse_action(make_declaration)
    item = (declaration | value).set_name("объявление или значение")
    program = ZeroOrMore(item) + StringEnd().set_name(END_OF_INPUT)
    program.ignore(Regex(COMMENT_PATTERN))
    return program


GRAMMAR = build_grammar()


def describe_found(error):
    """Описать фрагмент текста, на котором остановился разбор."""
    rest = error.pstr[error.loc:].lstrip()
    if not rest:
        return END_OF_INPUT
    return repr(rest.split()[0][:FOUND_LIMIT])


def format_syntax_error(error):
    """Сформировать сообщение о синтаксической ошибке."""
    expected = error.msg
    if expected.startswith(EXPECTED_PREFIX):
        expected = expected[len(EXPECTED_PREFIX):]
    position = format_position(error.lineno, error.col)
    return (
        f"синтаксическая ошибка ({position}): "
        f"ожидается {expected}, найдено {describe_found(error)}"
    )


def parse(text):
    """Разобрать текст и вернуть список узлов верхнего уровня.

    Аргументы:
        text: входной текст на учебном конфигурационном языке.

    Исключения:
        ConfigError: текст не соответствует грамматике.
    """
    try:
        result = GRAMMAR.parse_string(text)
    except ParseBaseException as error:
        raise ConfigError(format_syntax_error(error)) from error
    return list(result)
