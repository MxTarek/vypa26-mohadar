"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Parser: Adar Otieno (xotiena00)

Recursive-descent parser for VYPlanguage 
"""
from __future__ import annotations
from dataclasses import dataclass
from compiler.lexer import Lexer, Token


class ParserError(ValueError):
    """The token stream does not match the VYPlanguage syntax."""


@dataclass
class _Cursor:
    tokens: list[Token]
    index: int = 0

    def peek(self, offset: int = 0) -> Token | None:
        position = self.index + offset
        if position >= len(self.tokens):
            return None
        return self.tokens[position]

    def advance(self) -> Token:
        token = self.peek()
        if token is None:
            raise ParserError("unexpected end of input")
        self.index += 1
        return token


def collect_class_names(tokens: list[Token]) -> set[str]:
    """Find class names from `class Id` so casts can be recognized."""
    names = {"Object"}
    for index, token in enumerate(tokens):
        if token.kind != "KEYWORD" or token.value != "class":
            continue
        if index + 1 >= len(tokens):
            break
        name = tokens[index + 1]
        if name.kind == "IDENTIFIER":
            names.add(name.value)
    return names


def parse(source: str):
    """Tokenize and parse source text into a syntax tree."""
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse_program()


class Parser:
    """Parse a token list into a VYPlanguage syntax tree."""

    def __init__(self, tokens: list[Token]):
        self.cursor = _Cursor(tokens)
        self.class_names = collect_class_names(tokens)

    def parse_program(self):
        definitions = []
        while self.cursor.peek() is not None:
            definitions.append(self._parse_global_definition())
        return ("program", definitions)

    def _parse_global_definition(self):
        if self._check_keyword("class"):
            return self._parse_class_definition()
        return self._parse_function_definition()

    def _parse_function_definition(self):
        return_type = self._parse_type()
        name = self._expect_name("function name")
        self._expect_punct("(")
        params = self._parse_param_list()
        self._expect_punct(")")
        self._expect_punct("{")
        body = self._parse_statement_list()
        self._expect_punct("}")
        return ("function", return_type, name, params, body)

    def _parse_class_definition(self):
        self._expect_keyword("class")
        name = self._expect_name("class name")
        self._expect_punct(":")
        parent = self._expect_name("superclass name")
        self._expect_punct("{")
        members = []
        while not self._check_punct("}"):
            if self.cursor.peek() is None:
                raise ParserError("class body was not closed")
            members.append(self._parse_class_member())
        self._expect_punct("}")
        return ("class", name, parent, members)

    def _parse_class_member(self):
        if self._check_keyword("void"):
            return_type = self._expect_keyword("void")
            name = self._expect_name("method name")
            self._expect_punct("(")
            params = self._parse_param_list()
            self._expect_punct(")")
            self._expect_punct("{")
            body = self._parse_statement_list()
            self._expect_punct("}")
            return ("method", return_type, name, params, body)

        data_type = self._parse_data_type()
        name = self._expect_name("member name")
        if self._check_punct("("):
            self._expect_punct("(")
            params = self._parse_param_list()
            self._expect_punct(")")
            self._expect_punct("{")
            body = self._parse_statement_list()
            self._expect_punct("}")
            return ("method", data_type, name, params, body)

        names = [name]
        while self._match_punct(","):
            names.append(self._expect_name("field name"))
        self._expect_punct(";")
        return ("var_def", data_type, names)

    def _parse_param_list(self):
        if self._match_keyword("void"):
            return []
        first = self._parse_param()
        params = [first]
        while self._match_punct(","):
            params.append(self._parse_param())
        return params

    def _parse_param(self):
        data_type = self._parse_data_type()
        name = self._expect_name("parameter name")
        return ("param", data_type, name)

    def _parse_type(self):
        if self._check_keyword("void"):
            return self._expect_keyword("void")
        return self._parse_data_type()

    def _parse_data_type(self):
        if self._check_keyword("int") or self._check_keyword("string"):
            return self.cursor.advance().value
        if self._check_identifier():
            return self.cursor.advance().value
        raise ParserError(f"expected data type, found {self._describe(self.cursor.peek())}")

    def _parse_statement_list(self):
        statements = []
        while self.cursor.peek() is not None and not self._check_punct("}"):
            statements.append(self._parse_statement())
        return statements

    def _parse_statement(self):
        if self._check_keyword("if"):
            return self._parse_if_statement()
        if self._check_keyword("while"):
            return self._parse_while_statement()
        if self._check_keyword("return"):
            return self._parse_return_statement()
        if self._check_punct("{"):
            return self._parse_block_statement()
        if self._starts_variable_definition():
            return self._parse_variable_definition()
        return self._parse_expression_statement()

    def _starts_variable_definition(self) -> bool:
        token = self.cursor.peek()
        nxt = self.cursor.peek(1)
        if token is None or nxt is None:
            return False
        if token.kind == "KEYWORD" and token.value in ("int", "string"):
            return nxt.kind == "IDENTIFIER"
        if token.kind == "IDENTIFIER" and token.value in self.class_names:
            return nxt.kind == "IDENTIFIER"
        return False

    def _parse_variable_definition(self):
        data_type = self._parse_data_type()
        names = [self._expect_name("variable name")]
        while self._match_punct(","):
            names.append(self._expect_name("variable name"))
        self._expect_punct(";")
        return ("var_def", data_type, names)

    def _parse_if_statement(self):
        self._expect_keyword("if")
        self._expect_punct("(")
        condition = self._parse_expression()
        self._expect_punct(")")
        self._expect_punct("{")
        then_body = self._parse_statement_list()
        self._expect_punct("}")
        self._expect_keyword("else")
        self._expect_punct("{")
        else_body = self._parse_statement_list()
        self._expect_punct("}")
        return ("if_else", condition, then_body, else_body)

    def _parse_while_statement(self):
        self._expect_keyword("while")
        self._expect_punct("(")
        condition = self._parse_expression()
        self._expect_punct(")")
        self._expect_punct("{")
        body = self._parse_statement_list()
        self._expect_punct("}")
        return ("while", condition, body)

    def _parse_return_statement(self):
        self._expect_keyword("return")
        if self._match_punct(";"):
            return ("return", None)
        value = self._parse_expression()
        self._expect_punct(";")
        return ("return", value)

    def _parse_block_statement(self):
        self._expect_punct("{")
        body = self._parse_statement_list()
        self._expect_punct("}")
        return ("block", body)

    def _parse_expression_statement(self):
        expression = self._parse_expression()
        if self._match_assignment():
            if expression[0] == "var":
                value = self._parse_expression()
                self._expect_punct(";")
                return ("assign", expression[1], value)
            if expression[0] == "field_access":
                value = self._parse_expression()
                self._expect_punct(";")
                return ("field_assign", expression[1], expression[2], value)
            raise ParserError("assignment target must be a variable or field")
        if expression[0] in ("function_call_expr", "method_call_expr"):
            self._expect_punct(";")
            if expression[0] == "function_call_expr":
                return ("function_call", expression[1], expression[2])
            return ("method_call", expression[1], expression[2], expression[3])
        raise ParserError("expression statement must be an assignment or a call")

    def _parse_expression(self):
        return self._parse_or()

    def _parse_or(self):
        left = self._parse_and()
        while self._match_operator("||"):
            right = self._parse_and()
            left = ("binary", "||", left, right)
        return left

    def _parse_and(self):
        left = self._parse_equality()
        while self._match_operator("&&"):
            right = self._parse_equality()
            left = ("binary", "&&", left, right)
        return left

    def _parse_equality(self):
        left = self._parse_relational()
        while True:
            if self._match_operator("=="):
                right = self._parse_relational()
                left = ("binary", "==", left, right)
            elif self._match_operator("!="):
                right = self._parse_relational()
                left = ("binary", "!=", left, right)
            else:
                return left

    def _parse_relational(self):
        left = self._parse_additive()
        while True:
            for operator in ("<=", ">=", "<", ">"):
                if self._match_operator(operator):
                    right = self._parse_additive()
                    left = ("binary", operator, left, right)
                    break
            else:
                return left

    def _parse_additive(self):
        left = self._parse_multiplicative()
        while True:
            if self._match_operator("+"):
                right = self._parse_multiplicative()
                left = ("binary", "+", left, right)
            elif self._match_operator("-"):
                right = self._parse_multiplicative()
                left = ("binary", "-", left, right)
            else:
                return left

    def _parse_multiplicative(self):
        left = self._parse_unary()
        while True:
            if self._match_operator("*"):
                right = self._parse_unary()
                left = ("binary", "*", left, right)
            elif self._match_operator("/"):
                right = self._parse_unary()
                left = ("binary", "/", left, right)
            else:
                return left

    def _parse_unary(self):
        if self._match_operator("!"):
            return ("unary", "!", self._parse_unary())
        if self._match_keyword("new"):
            class_name = self._expect_name("class name after new")
            return ("new", class_name)
        return self._parse_postfix()

    def _parse_postfix(self):
        expression = self._parse_primary()
        while True:
            if self._match_punct("."):
                member = self._expect_name("member name")
                if self._check_punct("("):
                    self._expect_punct("(")
                    args = self._parse_arg_list()
                    self._expect_punct(")")
                    expression = ("method_call_expr", expression, member, args)
                else:
                    expression = ("field_access", expression, member)
                continue
            return expression

    def _parse_primary(self):
        token = self.cursor.peek()
        if token is None:
            raise ParserError("unexpected end of input in expression")

        if token.kind == "INTEGER":
            self.cursor.advance()
            return ("int_lit", token.value)

        if token.kind == "STRING":
            self.cursor.advance()
            return ("str_lit", token.value)

        if token.kind == "KEYWORD" and token.value == "this":
            self.cursor.advance()
            return ("this",)

        if token.kind == "KEYWORD" and token.value == "super":
            self.cursor.advance()
            return ("super",)

        if token.kind == "KEYWORD" and token.value in ("int", "string"):
            # A bare type name is not a primary expression.
            raise ParserError(f"unexpected type name {token.value!r} in expression")

        if token.kind == "IDENTIFIER":
            name = self.cursor.advance().value
            if self._check_punct("("):
                self._expect_punct("(")
                args = self._parse_arg_list()
                self._expect_punct(")")
                return ("function_call_expr", name, args)
            return ("var", name)

        if self._match_punct("("):
            cast_type = self._match_cast_type()
            if cast_type is not None:
                self._expect_punct(")")
                return ("cast", cast_type, self._parse_unary())
            expression = self._parse_expression()
            self._expect_punct(")")
            return expression

        raise ParserError(f"unexpected token in expression: {self._describe(token)}")

    def _match_cast_type(self) -> str | None:
        token = self.cursor.peek()
        closing = self.cursor.peek(1)
        if token is None or closing is None or not (
            closing.kind == "PUNCTUATION" and closing.value == ")"
        ):
            return None
        if token.kind == "KEYWORD" and token.value in ("int", "string"):
            self.cursor.advance()
            return token.value
        if token.kind == "IDENTIFIER" and token.value in self.class_names:
            self.cursor.advance()
            return token.value
        return None

    def _parse_arg_list(self):
        if self._check_punct(")"):
            return []
        args = [self._parse_expression()]
        while self._match_punct(","):
            args.append(self._parse_expression())
        return args

    def _expect_name(self, what: str) -> str:
        token = self.cursor.peek()
        if token is not None and token.kind == "IDENTIFIER":
            return self.cursor.advance().value
        # Constructors may reuse a class name that was already seen as an id.
        if token is not None and token.kind == "KEYWORD" and token.value in self.class_names:
            return self.cursor.advance().value
        raise ParserError(f"expected {what}, found {self._describe(token)}")

    def _check_identifier(self) -> bool:
        token = self.cursor.peek()
        return token is not None and token.kind == "IDENTIFIER"

    def _check_keyword(self, word: str) -> bool:
        token = self.cursor.peek()
        return token is not None and token.kind == "KEYWORD" and token.value == word

    def _match_keyword(self, word: str) -> bool:
        if self._check_keyword(word):
            self.cursor.advance()
            return True
        return False

    def _expect_keyword(self, word: str) -> str:
        if self._match_keyword(word):
            return word
        raise ParserError(
            f"expected keyword {word!r}, found {self._describe(self.cursor.peek())}"
        )

    def _check_punct(self, symbol: str) -> bool:
        token = self.cursor.peek()
        return token is not None and token.kind == "PUNCTUATION" and token.value == symbol

    def _match_punct(self, symbol: str) -> bool:
        if self._check_punct(symbol):
            self.cursor.advance()
            return True
        return False

    def _expect_punct(self, symbol: str) -> None:
        if not self._match_punct(symbol):
            raise ParserError(
                f"expected {symbol!r}, found {self._describe(self.cursor.peek())}"
            )

    def _match_operator(self, symbol: str) -> bool:
        token = self.cursor.peek()
        if token is not None and token.kind == "OPERATOR" and token.value == symbol:
            self.cursor.advance()
            return True
        return False

    def _match_assignment(self) -> bool:
        token = self.cursor.peek()
        if token is not None and token.kind == "ASSIGNMENT" and token.value == "=":
            self.cursor.advance()
            return True
        return False

    @staticmethod
    def _describe(token: Token | None) -> str:
        if token is None:
            return "end of input"
        return f"{token.kind}:{token.value!r}"
