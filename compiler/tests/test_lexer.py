import unittest

from compiler.lexer import Lexer


class LexerPositionTests(unittest.TestCase):
    def test_peek_returns_first_character_without_advancing(self):
        lexer = Lexer("int")

        self.assertEqual(lexer.peek(), "i")
        self.assertEqual(lexer.position, 0)

    def test_peek_returns_none_at_end_of_input(self):
        lexer = Lexer("")

        self.assertIsNone(lexer.peek())


if __name__ == "__main__":
    unittest.main()
