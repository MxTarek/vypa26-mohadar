"""Small building blocks for the VYPlanguage lexer."""


class Lexer:
    """Keep track of the source text and the character being examined."""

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
