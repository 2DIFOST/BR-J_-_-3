"""Тесты формирования YAML."""

import unittest

from confconv.emitter import to_yaml


class ScalarTests(unittest.TestCase):
    """Числа и строки."""

    def test_numbers(self):
        """Положительное, нулевое и отрицательное числа."""
        self.assertEqual(to_yaml([5]), "5\n")
        self.assertEqual(to_yaml([0]), "0\n")
        self.assertEqual(to_yaml([-5]), "-5\n")

    def test_string_is_quoted(self):
        """Строка выводится в двойных кавычках."""
        self.assertEqual(to_yaml(["abc"]), '"abc"\n')

    def test_cyrillic_not_escaped(self):
        """Кириллица выводится как есть."""
        self.assertEqual(to_yaml(["Это строка"]), '"Это строка"\n')

    def test_special_characters_escaped(self):
        """Кавычки, обратная косая черта и перевод строки экранируются."""
        self.assertEqual(
            to_yaml(['a"b\\c\nd']), '"a\\"b\\\\c\\nd"\n'
        )

    def test_numeric_looking_string(self):
        """Строка из цифр остаётся строкой благодаря кавычкам."""
        self.assertEqual(to_yaml(["123"]), '"123"\n')

    def test_empty_string(self):
        """Пустая строка."""
        self.assertEqual(to_yaml([""]), '""\n')


class ListTests(unittest.TestCase):
    """Последовательности."""

    def test_flat_list(self):
        """Плоский список."""
        self.assertEqual(to_yaml([[1, "a"]]), '- 1\n- "a"\n')

    def test_empty_list(self):
        """Пустой список."""
        self.assertEqual(to_yaml([[]]), "[]\n")

    def test_nested_list(self):
        """Вложенный список с отступами."""
        self.assertEqual(
            to_yaml([[[1, 2], 3]]), "- - 1\n  - 2\n- 3\n"
        )

    def test_deeply_nested_list(self):
        """Три уровня вложенности."""
        self.assertEqual(
            to_yaml([[[[1], 2]]]), "- - - 1\n  - 2\n"
        )

    def test_empty_inside_list(self):
        """Пустой список внутри списка."""
        self.assertEqual(to_yaml([[[], 1]]), "- []\n- 1\n")


class DocumentTests(unittest.TestCase):
    """Несколько значений верхнего уровня."""

    def test_no_values(self):
        """Без значений выходной текст пустой."""
        self.assertEqual(to_yaml([]), "")

    def test_documents_separated(self):
        """Документы разделяются строкой ``---``."""
        self.assertEqual(to_yaml([1, [2]]), "1\n---\n- 2\n")


if __name__ == "__main__":
    unittest.main()
