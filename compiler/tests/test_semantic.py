import unittest

from compiler.semantic import SemanticNameError, TypeMismatchError


class SemanticErrorTests(unittest.TestCase):
    def test_type_error_uses_exit_code_13(self):
        error = TypeMismatchError("cannot assign a string to an int")

        self.assertEqual(error.exit_code, 13)
        self.assertEqual(str(error), "cannot assign a string to an int")

    def test_name_error_uses_exit_code_14(self):
        error = SemanticNameError("variable 'count' is not defined")

        self.assertEqual(error.exit_code, 14)
        self.assertEqual(str(error), "variable 'count' is not defined")


if __name__ == "__main__":
    unittest.main()
