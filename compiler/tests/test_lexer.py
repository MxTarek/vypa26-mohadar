"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Lexer tests: Mohammed Tarek (x246661)

"""
import unittest

from compiler.lexer import Lexer, LexerError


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

    def test_read_integer_returns_digits_and_stops_at_next_character(self):
        lexer = Lexer("1234;")

        token = lexer.read_integer()

        self.assertEqual(token.kind, "INTEGER")
        self.assertEqual(token.value, "1234")
        self.assertEqual(lexer.peek(), ";")

    def test_zero_is_a_valid_integer(self):
        lexer = Lexer("0")

        self.assertEqual(lexer.read_integer().value, "0")

    def test_integer_cannot_have_extra_leading_zeros(self):
        lexer = Lexer("007")

        with self.assertRaisesRegex(LexerError, "leading zeros"):
            lexer.read_integer()

    def test_integer_must_fit_signed_64_bit_range(self):
        lexer = Lexer("9223372036854775808")

        with self.assertRaisesRegex(LexerError, "too large"):
            lexer.read_integer()

    def test_read_two_character_operators_as_one_token(self):
        for symbol in ("<=", ">=", "==", "!=", "&&", "||"):
            with self.subTest(symbol=symbol):
                lexer = Lexer(symbol)

                token = lexer.read_operator_or_punctuation()

                self.assertEqual(token.kind, "OPERATOR")
                self.assertEqual(token.value, symbol)
                self.assertIsNone(lexer.peek())

    def test_read_single_character_operators_and_punctuation(self):
        for symbol in ("!", "*", "/", "+", "-", "<", ">", "=", ";", "(", "}"):
            with self.subTest(symbol=symbol):
                lexer = Lexer(symbol)

                token = lexer.read_operator_or_punctuation()

                expected_kind = Lexer.ONE_CHARACTER_SYMBOLS[symbol]
                self.assertEqual(token.kind, expected_kind)
                self.assertEqual(token.value, symbol)
                self.assertIsNone(lexer.peek())

    def test_unrecognized_symbol_is_rejected(self):
        lexer = Lexer("&")

        with self.assertRaisesRegex(LexerError, "unexpected symbol"):
            lexer.read_operator_or_punctuation()

    def test_tokenize_skips_line_and_block_comments(self):
        lexer = Lexer("int/* field */ count; // done\nreturn")

        tokens = lexer.tokenize()

        self.assertEqual(
            [(token.kind, token.value) for token in tokens],
            [("KEYWORD", "int"), ("IDENTIFIER", "count"),
             ("PUNCTUATION", ";"), ("KEYWORD", "return")],
        )

    def test_read_string_keeps_valid_escape_sequences(self):
        lexer = Lexer('"line\\n\\t\\\\\\\" \\x000041"')

        token = lexer.next_token()

        self.assertEqual(token.kind, "STRING")
        self.assertEqual(token.value, 'line\\n\\t\\\\\\\" \\x000041')
        self.assertIsNone(lexer.next_token())

    def test_unclosed_string_is_a_lexical_error(self):
        lexer = Lexer('"not closed')

        with self.assertRaisesRegex(LexerError, "not closed"):
            lexer.tokenize()

    def test_invalid_string_escape_is_a_lexical_error(self):
        lexer = Lexer('"bad\\q"')

        with self.assertRaisesRegex(LexerError, "invalid string escape"):
            lexer.tokenize()

    def test_hex_escape_must_have_six_digits(self):
        lexer = Lexer('"\\x123"')

        with self.assertRaisesRegex(LexerError, "six hexadecimal digits"):
            lexer.tokenize()

    def test_unclosed_block_comment_is_a_lexical_error(self):
        lexer = Lexer("int /* not closed")

        with self.assertRaisesRegex(LexerError, "block comment was not closed"):
            lexer.tokenize()


if __name__ == "__main__":
    unittest.main()
