"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Parser tests: Adar Otieno (xotiena00)

"""
import unittest

from compiler.lexer import LexerError
from compiler.parser import ParserError, parse


FACTORIAL = """
void main(void) {
    int a, res;
    print("Enter an integer to compute its factorial:");
    a = readInt();
    if (a < 0) {
        print("\\nFactorial of a negative integer is undefined!\\n");
    } else {
        res = 1;
        while (a > 0) {
            res = res * a;
            a = a - 1;
        }
        print("\\nThe result is: ", res, "\\n");
    }
}
"""

FUNCTIONS = """
int add(int a, int b) {
    return a + b;
}

void main(void) {
    int x, y, sum;
    x = 5;
    y = 3;
    sum = add(x, y);
    print("Sum: ", sum, "\\n");
}
"""

CLASSES = """
class Shape : Object {
    int id;
    void Shape(void) { print("constructor of Shape"); }
    string toString(void) { return "instance of Shape " + (string)this.id; }
}

class Rectangle : Shape {
    int height, width;
    string toString(void) {
        return super.toString() + " - rectangle " + (string)(this.area());
    }
    int area(void) { return this.height * this.width; }
}

void main(void) {
    Rectangle r;
    r = new Rectangle;
    r.id = 42;
    r.width = readInt();
    r.height = readInt();
    Shape s;
    s = r;
    print(s.toString());
}
"""


class ParserTests(unittest.TestCase):
    def test_parses_factorial_program(self):
        tree = parse(FACTORIAL)

        self.assertEqual(tree[0], "program")
        self.assertEqual(len(tree[1]), 1)
        function = tree[1][0]
        self.assertEqual(function[0], "function")
        self.assertEqual(function[1], "void")
        self.assertEqual(function[2], "main")
        self.assertEqual(function[3], [])

    def test_parses_multiple_functions(self):
        tree = parse(FUNCTIONS)

        kinds = [item[0] for item in tree[1]]
        names = [item[2] for item in tree[1]]
        self.assertEqual(kinds, ["function", "function"])
        self.assertEqual(names, ["add", "main"])
        self.assertEqual(
            tree[1][0][3],
            [("param", "int", "a"), ("param", "int", "b")],
        )

    def test_parses_class_program_from_specification(self):
        tree = parse(CLASSES)

        kinds = [item[0] for item in tree[1]]
        self.assertEqual(kinds, ["class", "class", "function"])
        shape = tree[1][0]
        self.assertEqual(shape[1], "Shape")
        self.assertEqual(shape[2], "Object")
        member_kinds = [member[0] for member in shape[3]]
        self.assertEqual(member_kinds, ["var_def", "method", "method"])

    def test_operator_precedence_multiplies_before_add(self):
        tree = parse("void main(void) { int x; x = 1 + 2 * 3; }")
        assign = tree[1][0][4][1]
        self.assertEqual(assign[0], "assign")
        self.assertEqual(
            assign[2],
            ("binary", "+", ("int_lit", "1"), ("binary", "*", ("int_lit", "2"), ("int_lit", "3"))),
        )

    def test_cast_is_not_confused_with_grouping(self):
        tree = parse(
            "void main(void) { string s; int a; s = (string)a; a = (a); }"
        )
        body = tree[1][0][4]
        self.assertEqual(body[2][2], ("cast", "string", ("var", "a")))
        self.assertEqual(body[3][2], ("var", "a"))

    def test_if_requires_else(self):
        with self.assertRaises(ParserError):
            parse("void main(void) { if (1) { return; } }")

    def test_empty_parameter_list_must_be_void(self):
        with self.assertRaises(ParserError):
            parse("void main() { }")

    def test_syntax_error_on_missing_semicolon(self):
        with self.assertRaises(ParserError):
            parse("void main(void) { int a a = 1; }")

    def test_lexical_errors_still_come_from_lexer(self):
        with self.assertRaises(LexerError):
            parse("void main(void) { int a; a = 007; }")

    def test_method_and_field_statements(self):
        tree = parse(
            """
            class Box : Object {
                int value;
            }
            void main(void) {
                Box b;
                b = new Box;
                b.value = 1;
                print(b.value);
            }
            """
        )
        body = tree[1][1][4]
        self.assertEqual(body[2][0], "field_assign")
        self.assertEqual(body[2][2], "value")
        self.assertEqual(body[3][0], "function_call")


if __name__ == "__main__":
    unittest.main()
