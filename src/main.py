"""Перевод простого учебного конфигурационного языка в JSON."""

import argparse
import json
import sys
from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput
from lark.exceptions import VisitError


GRAMMAR = r"""
    start: declaration* value
    declaration: value "->" NAME
    ?value: NUMBER -> number
          | dictionary
          | "|" expr "|"
    dictionary: "{" pair* "}"
    pair: NAME "=" value ";"
    ?expr: expr "+" term -> add
         | expr "-" term -> subtract
         | term
    ?term: term "*" atom -> multiply
         | atom
    ?atom: NUMBER -> number
         | NAME -> constant
         | "(" expr ")"
         | "min" "(" expr "," expr ")" -> minimum
         | "abs" "(" expr ")" -> absolute
    NUMBER: /[1-9][0-9]*/
    NAME: /[_a-zA-Z][_a-zA-Z0-9]*/
    %import common.WS
    %ignore WS
"""


class Convert(Transformer):
    """Преобразовать разобранные данные в числа и словари Python."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def declaration(self, items):
        """Сохранить значение константы."""
        value, name = items
        name = str(name)
        if name in self.constants:
            raise ValueError(f"Константа уже объявлена: {name}")
        self.constants[name] = value

    def constant(self, items):
        """Получить значение известной константы."""
        name = str(items[0])
        if name not in self.constants:
            raise ValueError(f"Неизвестная константа: {name}")
        return self.constants[name]

    def add(self, items):
        """Сложить значения."""
        return items[0] + items[1]

    def subtract(self, items):
        """Вычесть значения."""
        return items[0] - items[1]

    def multiply(self, items):
        """Перемножить значения."""
        return items[0] * items[1]

    def minimum(self, items):
        """Найти меньшее значение."""
        return min(items)

    def absolute(self, items):
        """Найти абсолютное значение."""
        return abs(items[0])

    def start(self, items):
        """Вернуть итоговое значение."""
        return items[-1]

    def number(self, items):
        """Преобразовать число."""
        return int(items[0])

    def pair(self, items):
        """Преобразовать имя и значение."""
        return str(items[0]), items[1]

    def dictionary(self, items):
        """Собрать пары в словарь."""
        result = {}
        for name, value in items:
            if name in result:
                raise ValueError(f"Повторяющееся имя: {name}")
            result[name] = value
        return result


def main():
    """Прочитать входной файл и вывести результат в JSON."""
    parser = argparse.ArgumentParser(description="Учебный язык в JSON")
    parser.add_argument("--input", required=True, help="Путь к входному файлу")
    args = parser.parse_args()
    try:
        source = Path(args.input).read_text(encoding="utf-8")
        tree = Lark(GRAMMAR, parser="lalr").parse(source)
        result = Convert().transform(tree)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, UnicodeError, UnexpectedInput, VisitError) as error:
        detail = error.orig_exc if isinstance(error, VisitError) else error
        print(f"Ошибка: {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
