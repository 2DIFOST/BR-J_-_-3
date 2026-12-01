"""Интерфейс командной строки транслятора."""

import argparse
import sys

from confconv.emitter import to_yaml
from confconv.errors import ConfigError
from confconv.evaluator import evaluate
from confconv.parser import parse

EXIT_OK = 0
EXIT_ERROR = 1
ENCODING = "utf-8"


def convert(text):
    """Преобразовать текст конфигурации в текст YAML.

    Исключения:
        ConfigError: во входном тексте найдена ошибка.
    """
    return to_yaml(evaluate(parse(text)))


def build_arg_parser():
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="confconv",
        description=(
            "Преобразует учебный конфигурационный язык из стандартного "
            "ввода в YAML-файл."
        ),
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        metavar="FILE",
        help="путь к выходному YAML-файлу",
    )
    return parser


def write_output(path, content):
    """Записать результат в файл в кодировке UTF-8."""
    with open(path, "w", encoding=ENCODING, newline="\n") as handle:
        handle.write(content)


def main(argv=None, stdin=None, stderr=None):
    """Точка входа: прочитать ввод, преобразовать, записать файл.

    Аргументы:
        argv: список аргументов; по умолчанию берётся из sys.argv.
        stdin: текстовый поток ввода; по умолчанию sys.stdin.
        stderr: поток сообщений об ошибках; по умолчанию sys.stderr.

    Возвращает:
        Код возврата процесса: 0 при успехе, 1 при ошибке.
    """
    args = build_arg_parser().parse_args(argv)
    source = stdin if stdin is not None else sys.stdin
    errors = stderr if stderr is not None else sys.stderr
    if hasattr(source, "reconfigure"):
        source.reconfigure(encoding=ENCODING)
    try:
        write_output(args.output, convert(source.read()))
    except ConfigError as error:
        print(f"Ошибка: {error}", file=errors)
        return EXIT_ERROR
    except (OSError, UnicodeDecodeError) as error:
        print(f"Ошибка ввода-вывода: {error}", file=errors)
        return EXIT_ERROR
    return EXIT_OK
