"""Тесты вычисления констант."""

import unittest

from confconv.errors import ConfigError
from confconv.evaluator import evaluate
from confconv.parser import parse


def run(text):
    """Разобрать текст и вычислить значения верхнего уровня."""
    return evaluate(parse(text))


class EvaluateTests(unittest.TestCase):
    """Подстановка констант."""

    def test_plain_values(self):
        """Значения без констант возвращаются как есть."""
        self.assertEqual(
            run('1 @"a" ({ 2, ({ }) })'), [1, "a", [2, []]]
        )

    def test_declaration_produces_no_output(self):
        """Объявление само по себе ничего не выводит."""
        self.assertEqual(run("def A := 1;"), [])

    def test_number_constant(self):
        """Числовая константа."""
        self.assertEqual(run("def A := -4; ![A]"), [-4])

    def test_string_constant(self):
        """Строковая константа."""
        self.assertEqual(run('def S := @"s"; ![S]'), ["s"])

    def test_array_constant_nested(self):
        """Константа-массив с вложенностью."""
        self.assertEqual(
            run("def A := ({ ({ 1 }), 2 }); ![A]"), [[[1], 2]]
        )

    def test_reference_inside_arrays(self):
        """Обращения внутри вложенных массивов."""
        text = "def A := 1; def B := @\"b\"; ({ ({ ![A], ![B] }) })"
        self.assertEqual(run(text), [[[1, "b"]]])

    def test_constant_from_constant(self):
        """Константа может использовать ранее объявленную."""
        text = "def A := 1; def B := ({ ![A], ![A] }); ![B]"
        self.assertEqual(run(text), [[1, 1]])

    def test_chain_of_constants(self):
        """Цепочка констант через несколько объявлений."""
        text = "def A := 5; def B := ![A]; def C := ![B]; ![C]"
        self.assertEqual(run(text), [5])

    def test_order_of_results(self):
        """Порядок значений верхнего уровня сохраняется."""
        text = "1 def A := 2; ![A] 3"
        self.assertEqual(run(text), [1, 2, 3])


class SemanticErrorTests(unittest.TestCase):
    """Семантические ошибки."""

    def test_undefined_constant(self):
        """Обращение к необъявленной константе."""
        with self.assertRaises(ConfigError) as caught:
            run("![A]")
        self.assertIn("A не объявлена", str(caught.exception))
        self.assertIn("строка 1, столбец 1", str(caught.exception))

    def test_use_before_declaration(self):
        """Использование константы до объявления."""
        with self.assertRaises(ConfigError):
            run("![A] def A := 1;")

    def test_self_reference(self):
        """Константа не может ссылаться на саму себя."""
        with self.assertRaises(ConfigError):
            run("def A := ![A];")

    def test_undefined_in_nested_array(self):
        """Необъявленная константа во вложенном массиве."""
        with self.assertRaises(ConfigError):
            run("({ ({ ![Q] }) })")

    def test_redeclaration(self):
        """Повторное объявление константы."""
        with self.assertRaises(ConfigError) as caught:
            run("def A := 1;\ndef A := 2;")
        self.assertIn("уже объявлена", str(caught.exception))
        self.assertIn("строка 2", str(caught.exception))

    def test_names_are_case_sensitive(self):
        """Имена AB и A различаются."""
        with self.assertRaises(ConfigError):
            run("def AB := 1; ![A]")


if __name__ == "__main__":
    unittest.main()
