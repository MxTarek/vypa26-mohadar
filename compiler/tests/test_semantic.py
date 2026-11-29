import unittest

from compiler.semantic import name_error, type_error


class SemanticDiagnosticTests(unittest.TestCase):
    def test_type_error_returns_code_13_and_message(self):
        error = type_error("cannot assign a string to an int")

        self.assertEqual(error, (13, "cannot assign a string to an int"))

    def test_name_error_returns_code_14_and_message(self):
        error = name_error("variable 'count' is not defined")

        self.assertEqual(error, (14, "variable 'count' is not defined"))


if __name__ == "__main__":
    unittest.main()
