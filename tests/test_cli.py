"""Тесты интерфейса командной строки."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from confconv.cli import EXIT_ERROR, EXIT_OK, convert, main

SRC_DIR = Path(__file__).resolve().parent.parent / "src"


class ConvertTests(unittest.TestCase):
    """Функция convert."""

    def test_convert(self):
        """Полный путь от текста до YAML."""
        text = "|| c\ndef A := ({ 1, @\"x\" });\n![A]"
        self.assertEqual(convert(text), '- 1\n- "x"\n')


class MainTests(unittest.TestCase):
    """Функция main с подменой потоков."""

    def setUp(self):
        """Создать временный каталог для выходных файлов."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out_path = Path(self.tmp.name) / "out.yaml"

    def call(self, text, flag="-o"):
        """Запустить main и вернуть код возврата и текст ошибок."""
        errors = io.StringIO()
        code = main(
            [flag, str(self.out_path)], io.StringIO(text), errors
        )
        return code, errors.getvalue()

    def test_success(self):
        """Успешное преобразование записывает файл."""
        code, errors = self.call("def A := 3; ({ ![A] })")
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(errors, "")
        content = self.out_path.read_text(encoding="utf-8")
        self.assertEqual(content, "- 3\n")

    def test_long_flag(self):
        """Длинная форма ключа ``--output``."""
        code, _ = self.call("1", flag="--output")
        self.assertEqual(code, EXIT_OK)
        self.assertTrue(self.out_path.exists())

    def test_utf8_output(self):
        """Файл записывается в UTF-8."""
        self.call('@"Привет"')
        data = self.out_path.read_bytes()
        self.assertEqual(data.decode("utf-8"), '"Привет"\n')

    def test_syntax_error(self):
        """Синтаксическая ошибка: код 1, сообщение, файла нет."""
        code, errors = self.call("def A := 1")
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("Ошибка: синтаксическая ошибка", errors)
        self.assertFalse(self.out_path.exists())

    def test_semantic_error(self):
        """Семантическая ошибка: код 1, сообщение, файла нет."""
        code, errors = self.call("![A]")
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("не объявлена", errors)
        self.assertFalse(self.out_path.exists())

    def test_unwritable_output(self):
        """Недоступный путь вывода: код 1 и сообщение."""
        errors = io.StringIO()
        bad_path = Path(self.tmp.name) / "no_dir" / "out.yaml"
        code = main(["-o", str(bad_path)], io.StringIO("1"), errors)
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("Ошибка ввода-вывода", errors.getvalue())

    def test_missing_output_option(self):
        """Без ключа ``-o`` разборщик аргументов завершает работу."""
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                main([], io.StringIO("1"), io.StringIO())


class SubprocessTests(unittest.TestCase):
    """Запуск как отдельного процесса: ``python -m confconv``."""

    def run_module(self, text, out_path):
        """Запустить модуль с текстом на стандартном вводе."""
        env = dict(os.environ, PYTHONPATH=str(SRC_DIR))
        return subprocess.run(
            [sys.executable, "-m", "confconv", "-o", str(out_path)],
            input=text.encode("utf-8"),
            capture_output=True,
            env=env,
            check=False,
        )

    def test_stdin_to_file(self):
        """Ввод из stdin, вывод в файл."""
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "out.yaml"
            result = self.run_module('({ @"я", 1 })', out_path)
            self.assertEqual(result.returncode, EXIT_OK)
            content = out_path.read_text(encoding="utf-8")
            self.assertEqual(content, '- "я"\n- 1\n')

    def test_error_exit_code(self):
        """Ошибка в тексте даёт ненулевой код и сообщение в stderr."""
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "out.yaml"
            result = self.run_module("({", out_path)
            self.assertEqual(result.returncode, EXIT_ERROR)
            self.assertIn("Ошибка".encode("utf-8"), result.stderr)


if __name__ == "__main__":
    unittest.main()
