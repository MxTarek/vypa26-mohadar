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

    def test_skip_whitespace_stops_before_next_character(self):
        lexer = Lexer(" \t\r\nword")

        lexer.skip_whitespace()

        self.assertEqual(lexer.position, 4)
        self.assertEqual(lexer.peek(), "w")

    def test_skip_whitespace_handles_end_of_input(self):
        lexer = Lexer(" \n")

        lexer.skip_whitespace()

        self.assertIsNone(lexer.peek())

    def test_read_identifier_returns_name(self):
        lexer = Lexer("_shape2 ")

        token = lexer.read_identifier()

        self.assertEqual(token.kind, "IDENTIFIER")
        self.assertEqual(token.value, "_shape2")
        self.assertEqual(lexer.peek(), " ")

    def test_read_identifier_marks_keyword(self):
        lexer = Lexer("while")

        token = lexer.read_identifier()

        self.assertEqual(token.kind, "KEYWORD")
        self.assertEqual(token.value, "while")

    def test_keyword_matching_is_case_sensitive(self):
        lexer = Lexer("While")

        token = lexer.read_identifier()

        self.assertEqual(token.kind, "IDENTIFIER")
        self.assertEqual(token.value, "While")


if __name__ == "__main__":
    unittest.main()
