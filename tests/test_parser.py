"""Тесты синтаксического разбора."""

import unittest

from confconv.errors import ConfigError
from confconv.nodes import Array, Declaration, Number, Reference, Text
from confconv.parser import parse


class CommentTests(unittest.TestCase):
    """Однострочные комментарии ``||``."""

    def test_only_comment(self):
        """Текст из одного комментария даёт пустой результат."""
        self.assertEqual(parse("|| просто комментарий\n"), [])

    def test_comment_at_end_without_newline(self):
        """Комментарий в конце текста без перевода строки."""
        self.assertEqual(parse("1 || хвост"), [Number(1)])

    def test_comment_after_value(self):
        """Комментарий после значения на той же строке."""
        self.assertEqual(parse("7 || семь\n8"), [Number(7), Number(8)])

    def test_comment_inside_array(self):
        """Комментарии между элементами массива."""
        text = "({ 1, || один\n 2 || два\n })"
        self.assertEqual(
            parse(text), [Array([Number(1), Number(2)])]
        )

    def test_comment_inside_declaration(self):
        """Комментарий внутри объявления константы."""
        items = parse("def A := || значение\n 5;")
        self.assertEqual(items[0].value, Number(5))

    def test_comment_marker_inside_string(self):
        """Маркер ``||`` внутри строки не начинает комментарий."""
        self.assertEqual(parse('@"a || b"'), [Text("a || b")])


class NumberTests(unittest.TestCase):
    """Числа ``[+-]?\\d+``."""

    def test_unsigned(self):
        """Число без знака."""
        self.assertEqual(parse("42"), [Number(42)])

    def test_plus_sign(self):
        """Число со знаком плюс."""
        self.assertEqual(parse("+7"), [Number(7)])

    def test_minus_sign(self):
        """Число со знаком минус."""
        self.assertEqual(parse("-13"), [Number(-13)])

    def test_zero_and_leading_zeros(self):
        """Ноль и число с ведущими нулями."""
        self.assertEqual(parse("0 007"), [Number(0), Number(7)])

    def test_big_number(self):
        """Число больше 64 бит сохраняется точно."""
        big = "12345678901234567890"
        self.assertEqual(parse(big), [Number(int(big))])

    def test_fraction_is_error(self):
        """Дробные числа не входят в язык."""
        with self.assertRaises(ConfigError):
            parse("1.5")


class StringTests(unittest.TestCase):
    """Строки ``@"..."``."""

    def test_simple(self):
        """Обычная строка."""
        self.assertEqual(parse('@"hello"'), [Text("hello")])

    def test_empty(self):
        """Пустая строка."""
        self.assertEqual(parse('@""'), [Text("")])

    def test_cyrillic(self):
        """Строка с кириллицей и пробелами."""
        self.assertEqual(parse('@"Это строка"'), [Text("Это строка")])

    def test_multiline(self):
        """Строка может содержать перевод строки."""
        self.assertEqual(parse('@"a\nb"'), [Text("a\nb")])

    def test_without_prefix_is_error(self):
        """Строка без префикса ``@`` недопустима."""
        with self.assertRaises(ConfigError):
            parse('"abc"')

    def test_unterminated_is_error(self):
        """Незакрытая строка недопустима."""
        with self.assertRaises(ConfigError):
            parse('@"abc')


class ArrayTests(unittest.TestCase):
    """Массивы ``({ ... })``."""

    def test_empty_variants(self):
        """Пустой массив с пробелом и без него."""
        self.assertEqual(parse("({}) ({ })"), [Array([]), Array([])])

    def test_flat(self):
        """Плоский массив из значений разных типов."""
        self.assertEqual(
            parse('({ 1, @"a", -2 })'),
            [Array([Number(1), Text("a"), Number(-2)])],
        )

    def test_nested(self):
        """Вложенные массивы нескольких уровней."""
        self.assertEqual(
            parse("({ ({ ({ 1 }) }), ({}) })"),
            [Array([Array([Array([Number(1)])]), Array([])])],
        )

    def test_multiline_elements(self):
        """Элементы на разных строках."""
        self.assertEqual(
            parse("({\n 1,\n 2\n})"), [Array([Number(1), Number(2)])]
        )

    def test_trailing_comma_is_error(self):
        """Запятая после последнего элемента недопустима."""
        with self.assertRaises(ConfigError):
            parse("({ 1, })")

    def test_missing_comma_is_error(self):
        """Элементы без запятой недопустимы."""
        with self.assertRaises(ConfigError):
            parse("({ 1 2 })")

    def test_unclosed_is_error(self):
        """Незакрытый массив недопустим."""
        with self.assertRaises(ConfigError):
            parse("({ 1, 2")

    def test_split_closing_is_error(self):
        """Закрывающая скобка ``})`` не может быть разделена пробелом."""
        with self.assertRaises(ConfigError):
            parse("({ 1 } )")


class DeclarationTests(unittest.TestCase):
    """Объявления ``def ИМЯ := значение;`` и обращения ``![ИМЯ]``."""

    def test_number_declaration(self):
        """Объявление числовой константы с позицией."""
        self.assertEqual(
            parse("def A := 1;"), [Declaration("A", Number(1), 1, 1)]
        )

    def test_string_declaration(self):
        """Объявление строковой константы."""
        items = parse('def NAME := @"x";')
        self.assertEqual(items[0].value, Text("x"))

    def test_array_declaration(self):
        """Объявление константы-массива с вложенностью."""
        items = parse("def A := ({ ({ 1 }), 2 });")
        self.assertEqual(
            items[0].value, Array([Array([Number(1)]), Number(2)])
        )

    def test_declaration_position(self):
        """Позиция объявления учитывает предшествующие строки."""
        items = parse("|| c\n\n  def A := 1;")
        self.assertEqual((items[0].line, items[0].column), (3, 3))

    def test_reference_top_level(self):
        """Обращение к константе на верхнем уровне с позицией."""
        self.assertEqual(parse("![AB]"), [Reference("AB", 1, 1)])

    def test_reference_in_array(self):
        """Обращение к константе внутри вложенного массива."""
        self.assertEqual(
            parse("({ ({ ![A] }) })"),
            [Array([Array([Reference("A", 1, 7)])])],
        )

    def test_reference_in_declaration(self):
        """Обращение к константе в значении объявления."""
        items = parse("def B := ![A];")
        self.assertEqual(items[0].value, Reference("A", 1, 10))

    def test_mixed_sequence(self):
        """Объявления и значения чередуются."""
        items = parse("def A := 1; ![A] def B := 2; ![B]")
        kinds = [type(item) for item in items]
        self.assertEqual(
            kinds, [Declaration, Reference, Declaration, Reference]
        )


class SyntaxErrorTests(unittest.TestCase):
    """Обнаружение синтаксических ошибок с сообщениями."""

    BAD_SOURCES = {
        "нет точки с запятой": "def A := 1",
        "имя в нижнем регистре": "def a := 1;",
        "имя с цифрой": "def A1 := 1;",
        "неверный оператор": "def A = 1;",
        "нет имени": "def := 1;",
        "нет значения": "def A := ;",
        "слитно с def": "defA := 1;",
        "одиночное имя": "A",
        "обращение в нижнем регистре": "![a]",
        "незакрытое обращение": "![A",
        "пустое обращение": "![]",
        "посторонний символ": "$",
        "лишняя закрывающая скобка": "})",
        "объявление внутри массива": "({ def A := 1; })",
    }

    def test_all_bad_sources(self):
        """Каждый некорректный текст даёт ConfigError."""
        for title, source in self.BAD_SOURCES.items():
            with self.subTest(title):
                with self.assertRaises(ConfigError):
                    parse(source)

    def test_message_has_position(self):
        """Сообщение содержит строку и столбец ошибки."""
        with self.assertRaises(ConfigError) as caught:
            parse("1\n\ndef A := ;")
        message = str(caught.exception)
        self.assertIn("строка 3, столбец 10", message)
        self.assertIn("найдено ';'", message)

    def test_message_at_end_of_input(self):
        """Сообщение об ошибке в конце ввода."""
        with self.assertRaises(ConfigError) as caught:
            parse("({ 1")
        self.assertIn("найдено конец ввода", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
