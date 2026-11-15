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

    def test_advance_returns_character_and_moves_forward(self):
        lexer = Lexer("int")

        self.assertEqual(lexer.advance(), "i")
        self.assertEqual(lexer.position, 1)
        self.assertEqual(lexer.peek(), "n")

    def test_advance_at_end_returns_none_without_moving(self):
        lexer = Lexer("")

        self.assertIsNone(lexer.advance())
        self.assertEqual(lexer.position, 0)


if __name__ == "__main__":
    unittest.main()
