"""Проверка примеров конфигураций из разных предметных областей."""

import unittest
from pathlib import Path

from confconv.cli import convert

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
EXPECTED_EXAMPLES = ("server", "recipe", "robot")


class ExamplesTests(unittest.TestCase):
    """Каждый пример преобразуется в ожидаемый YAML."""

    def test_examples_match_expected(self):
        """Результат совпадает с эталонным файлом ``.yaml``."""
        for name in EXPECTED_EXAMPLES:
            with self.subTest(name):
                source = (EXAMPLES_DIR / f"{name}.conf").read_text(
                    encoding="utf-8"
                )
                expected = (EXAMPLES_DIR / f"{name}.yaml").read_text(
                    encoding="utf-8"
                )
                self.assertEqual(convert(source), expected)


if __name__ == "__main__":
    unittest.main()
