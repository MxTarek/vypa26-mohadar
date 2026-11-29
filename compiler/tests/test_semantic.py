import unittest

from compiler.parser import parse
from compiler.semantic import (
    check_main_function,
    collect_global_symbols,
    name_error,
    type_error,
)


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


class GlobalSymbolTests(unittest.TestCase):
    def test_collects_function_signatures_and_classes(self):
        source = """
        class Box : Object { int size; }
        int getSize(Box box) { return box.size; }
        void main(void) {}
        """

        symbols, errors = collect_global_symbols(parse(source))

        self.assertEqual(errors, [])
        self.assertEqual(
            symbols["classes"]["Box"],
            {"parent": "Object", "members": [("var_def", "int", ["size"])]},
        )
        self.assertEqual(
            symbols["functions"]["getSize"],
            {
                "return_type": "int",
                "parameters": [("param", "Box", "box")],
                "body": [("return", ("field_access", ("var", "box"), "size"))],
            },
        )

    def test_reports_duplicate_function_and_keeps_first(self):
        source = "void main(void) {} int main(void) { return 0; }"

        symbols, errors = collect_global_symbols(parse(source))

        self.assertEqual(
            errors,
            [(14, "duplicate function definition 'main'")],
        )
        self.assertEqual(symbols["functions"]["main"]["return_type"], "void")

    def test_reports_duplicate_class_and_keeps_first(self):
        source = "class Box : Object {} class Box : Object { int size; }"

        symbols, errors = collect_global_symbols(parse(source))

        self.assertEqual(errors, [(14, "duplicate class definition 'Box'")])
        self.assertEqual(symbols["classes"]["Box"]["members"], [])


class MainFunctionTests(unittest.TestCase):
    def test_accepts_required_main_signature(self):
        symbols, _ = collect_global_symbols(parse("void main(void) {}"))

        self.assertEqual(check_main_function(symbols), [])

    def test_reports_missing_main(self):
        symbols, _ = collect_global_symbols(parse("int add(int a, int b) { return a + b; }"))

        self.assertEqual(
            check_main_function(symbols),
            [(14, "program must define void main(void)")],
        )

    def test_reports_main_with_wrong_return_type(self):
        symbols, _ = collect_global_symbols(parse("int main(void) { return 0; }"))

        self.assertEqual(
            check_main_function(symbols),
            [(14, "main must have signature void main(void)")],
        )

    def test_reports_main_with_parameters(self):
        symbols, _ = collect_global_symbols(parse("void main(int count) {}"))

        self.assertEqual(
            check_main_function(symbols),
            [(14, "main must have signature void main(void)")],
        )


if __name__ == "__main__":
    unittest.main()
