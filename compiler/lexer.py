"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Lexer: Mohammed Tarek (x246661)

Small building blocks for the VYPlanguage lexer."""

from dataclasses import dataclass


class LexerError(ValueError):
    """An invalid character sequence was found in the source code."""


@dataclass
class Token:
    """A token's kind and the word or symbol found in the source."""

    kind: str
    value: str


class Lexer:
    """Keep track of the source text and the character being examined."""

    MAX_INTEGER = 9223372036854775807

    KEYWORDS = {
        "class", "else", "if", "int", "new", "return",
        "string", "super", "this", "void", "while",
    }
    TWO_CHARACTER_OPERATORS = {"<=", ">=", "==", "!=", "&&", "||"}
    ONE_CHARACTER_SYMBOLS = {
        "!": "OPERATOR",
        "*": "OPERATOR",
        "/": "OPERATOR",
        "+": "OPERATOR",
        "-": "OPERATOR",
        "<": "OPERATOR",
        ">": "OPERATOR",
        "=": "ASSIGNMENT",
        ".": "PUNCTUATION",
        "(": "PUNCTUATION",
        ")": "PUNCTUATION",
        "{": "PUNCTUATION",
        "}": "PUNCTUATION",
        ":": "PUNCTUATION",
        ";": "PUNCTUATION",
        ",": "PUNCTUATION",
    }

    def __init__(self, source: str):
        self.source = source
        self.position = 0

    def peek(self) -> str | None:
        """Return the current character without advancing, or None at EOF."""
        if self.position >= len(self.source):
            return None
        return self.source[self.position]

    def advance(self) -> str | None:
        """Consume and return the current character, or return None at EOF."""
        current = self.peek()
        if current is not None:
            self.position += 1
        return current

    def skip_whitespace(self) -> None:
        """Move past spaces, tabs, and line breaks before the next token."""
        while self.peek() in (" ", "\t", "\n", "\r"):
            self.advance()

    def read_identifier(self) -> Token:
        """Read a name and mark it as a keyword when the language defines it."""
        first_character = self.peek()
        if first_character is None or not (
            (first_character.isascii() and first_character.isalpha())
            or first_character == "_"
        ):
            raise LexerError("identifier must start with a letter or underscore")

        start_position = self.position
        while True:
            character = self.peek()
            is_name_character = character is not None and (
                (character.isascii() and character.isalnum())
                or character == "_"
            )
            if not is_name_character:
                break
            self.advance()

        word = self.source[start_position:self.position]
        if word in self.KEYWORDS:
            return Token("KEYWORD", word)
        return Token("IDENTIFIER", word)

    def read_integer(self) -> Token:
        """Read a decimal integer and check its spelling and size."""
        first_character = self.peek()
        if first_character is None or not (
            first_character.isascii() and first_character.isdigit()
        ):
            raise LexerError("integer literal must start with a digit")

        start_position = self.position
        while True:
            character = self.peek()
            is_digit = character is not None and (
                character.isascii() and character.isdigit()
            )
            if not is_digit:
                break
            self.advance()

        digits = self.source[start_position:self.position]
        if len(digits) > 1 and digits.startswith("0"):
            raise LexerError("integer literal cannot have extra leading zeros")
        if int(digits) > self.MAX_INTEGER:
            raise LexerError("integer literal is too large for a signed 64-bit value")

        return Token("INTEGER", digits)

    def read_operator_or_punctuation(self) -> Token:
        """Read one operator or punctuation symbol from the source."""
        two_characters = self.source[self.position:self.position + 2]
        if two_characters in self.TWO_CHARACTER_OPERATORS:
            self.advance()
            self.advance()
            return Token("OPERATOR", two_characters)

        character = self.peek()
        if character in self.ONE_CHARACTER_SYMBOLS:
            kind = self.ONE_CHARACTER_SYMBOLS[character]
            self.advance()
            return Token(kind, character)

        raise LexerError(f"unexpected symbol: {character!r}")

    def skip_ignored_text(self) -> None:
        """Skip whitespace and comments before the next token."""
        while True:
            self.skip_whitespace()

            if self.source[self.position:self.position + 2] == "//":
                while self.peek() not in (None, "\n", "\r"):
                    self.advance()
                continue

            if self.source[self.position:self.position + 2] == "/*":
                self.advance()
                self.advance()
                while self.peek() is not None and self.source[self.position:self.position + 2] != "*/":
                    self.advance()
                if self.peek() is None:
                    raise LexerError("block comment was not closed")
                self.advance()
                self.advance()
                continue

            return

    def read_string(self) -> Token:
        """Read a quoted string and check its characters and escape sequences."""
        if self.peek() != '"':
            raise LexerError('string literal must start with a double quote')

        self.advance()
        value_start = self.position

        while True:
            character = self.peek()
            if character is None:
                raise LexerError("string literal was not closed")

            if character == '"':
                value = self.source[value_start:self.position]
                self.advance()
                return Token("STRING", value)

            if character == "\\":
                self.advance()
                escape = self.peek()
                if escape in ("n", "t", "\\", '"'):
                    self.advance()
                    continue
                if escape == "x":
                    self.advance()
                    for _ in range(6):
                        digit = self.peek()
                        if digit is None or digit not in "0123456789abcdefABCDEF":
                            raise LexerError("\\x escape must have six hexadecimal digits")
                        self.advance()
                    continue
                raise LexerError(f"invalid string escape: {escape!r}")

            if ord(character) <= 31:
                raise LexerError("string literal contains a non-printable character")
            self.advance()

    def next_token(self) -> Token | None:
        """Read the next token, or return None when the source has ended."""
        self.skip_ignored_text()
        character = self.peek()
        if character is None:
            return None

        is_letter = character.isascii() and character.isalpha()
        if is_letter or character == "_":
            return self.read_identifier()
        if character.isascii() and character.isdigit():
            return self.read_integer()
        if character == '"':
            return self.read_string()
        return self.read_operator_or_punctuation()

    def tokenize(self) -> list[Token]:
        """Read and return every token in the source, from start to end."""
        tokens = []
        while True:
            token = self.next_token()
            if token is None:
                return tokens
            tokens.append(token)
