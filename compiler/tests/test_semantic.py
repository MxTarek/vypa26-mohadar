import unittest

from compiler.parser import parse
from compiler.semantic import name_error, type_error


class SemanticDiagnosticTests(unittest.TestCase):
    def test_type_error_returns_code_13_and_message(self):
        error = type_error("cannot assign a string to an int")

        self.assertEqual(error, (13, "cannot assign a string to an int"))

    def test_name_error_returns_code_14_and_message(self):
        error = name_error("variable 'count' is not defined")

        self.assertEqual(error, (14, "variable 'count' is not defined"))


class SemanticInputTests(unittest.TestCase):
    def test_parser_returns_class_and_function_definitions(self):
        source = "class Box : Object { int size; } void main(void) {}"

        program = parse(source)

        self.assertEqual(program[0], "program")
        definitions = program[1]
        self.assertEqual(
            definitions[0],
            ("class", "Box", "Object", [("var_def", "int", ["size"])]),
        )
        self.assertEqual(
            definitions[1],
            ("function", "void", "main", [], []),
        )


if __name__ == "__main__":
    unittest.main()
