"""Error types shared by the VYPlanguage semantic checks."""


class SemanticError(ValueError):
    """Base class for mistakes found after the parser accepts the program."""


class TypeMismatchError(SemanticError):
    """A type check failed; the compiler should report exit code 13."""

    exit_code = 13


class SemanticNameError(SemanticError):
    """A name or declaration check failed; the compiler should report code 14."""

    exit_code = 14
