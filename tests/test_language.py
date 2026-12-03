"""Проверки перевода учебного конфигурационного языка."""

import sys
import json
import subprocess
import unittest
from pathlib import Path

from lark import Lark, UnexpectedInput
from lark.exceptions import VisitError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from main import Convert, GRAMMAR


def translate(source):
    """Разобрать входной текст и вычислить его значения."""
    tree = Lark(GRAMMAR, parser="lalr").parse(source)
    return Convert().transform(tree)


class LanguageTests(unittest.TestCase):
    """Проверки значений, выражений и обработки ошибок."""

    def test_number(self):
        self.assertEqual(translate("42"), 42)

    def test_nested_dictionary(self):
        result = translate("{server = {workers = 4;}; port = 8080;}")
        self.assertEqual(result, {"server": {"workers": 4}, "port": 8080})

    def test_operations(self):
        source = "10 -> n {a = |n + 1|; b = |n - 3|; c = |n * 2|;}"
        self.assertEqual(translate(source), {"a": 11, "b": 7, "c": 20})

    def test_functions_and_priority(self):
        source = (
            "10 -> n {a = |min(n, 4)|; b = |abs(3 - n)|; "
            "c = |2 + 3 * 4|;}"
        )
        self.assertEqual(translate(source), {"a": 4, "b": 7, "c": 14})

    def test_unknown_constant(self):
        with self.assertRaises(VisitError):
            translate("{a = |missing + 1|;}")

    def test_invalid_syntax(self):
        with self.assertRaises(UnexpectedInput):
            translate("{port = 8080}")

    def test_zero_is_not_a_number(self):
        with self.assertRaises(UnexpectedInput):
            translate("0")

    def test_parentheses_and_chained_constants(self):
        source = "3 -> x |x + 1| -> y {a = |(x + y) * 2|;}"
        self.assertEqual(translate(source), {"a": 14})

    def test_dictionary_constant(self):
        source = "{x = 5;} -> saved {copy = |saved|;}"
        self.assertEqual(translate(source), {"copy": {"x": 5}})

    def test_duplicate_names(self):
        for source in ("1 -> x 2 -> x {}", "{x = 1; x = 2;}"):
            with self.subTest(source=source), self.assertRaises(VisitError):
                translate(source)

    def test_nested_expressions_and_identifiers(self):
        source = "8 -> _x1 {answer_2 = |min(abs(2 - _x1), 9) * 3|;}"
        self.assertEqual(translate(source), {"answer_2": 18})

    def test_invalid_input_cases(self):
        for source in ("01", "{1x = 2;}", "{x = 1", "|min(1)|"):
            with self.subTest(source=source):
                with self.assertRaises(UnexpectedInput):
                    translate(source)

    def test_cli_examples(self):
        root = Path(__file__).resolve().parents[1]
        examples = {"server": "port", "shop": "product",
                    "greenhouse": "temperature"}
        for name, key in examples.items():
            with self.subTest(name=name):
                command = [sys.executable, str(root / "src/main.py"),
                           "--input", str(root / f"examples/{name}.txt")]
                result = subprocess.run(
                    command, capture_output=True, text=True, encoding="utf-8"
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(key, json.loads(result.stdout))

    def test_cli_error(self):
        root = Path(__file__).resolve().parents[1]
        command = [sys.executable, str(root / "src/main.py"),
                   "--input", str(root / "examples/error.txt")]
        result = subprocess.run(command, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertTrue(result.stderr)


if __name__ == "__main__":
    unittest.main()
