"""Small building blocks for the VYPlanguage lexer."""

from dataclasses import dataclass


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
            raise ValueError("identifier must start with a letter or underscore")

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
            raise ValueError("integer literal must start with a digit")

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
            raise ValueError("integer literal cannot have extra leading zeros")
        if int(digits) > self.MAX_INTEGER:
            raise ValueError("integer literal is too large for a signed 64-bit value")

        return Token("INTEGER", digits)
