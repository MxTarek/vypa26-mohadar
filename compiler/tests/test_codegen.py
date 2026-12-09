"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Code generator tests: Adar Otieno (xotiena00)

Run the code generator and check the VYPcode with vypint."""

import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from compiler.codegen import (
    TranslationError,
    compile_source,
    fold_int,
    next_use_table,
    split_blocks,
)
from compiler.lexer import LexerError
from compiler.parser import ParserError

ROOT = Path(__file__).resolve().parents[2]
JAR = ROOT / "Project info" / "vypint-1.0.jar"
EXAMPLES = ROOT / "Project info" / "VYPlanguage Examples-20261115.zip"


def run_program(source: str, stdin: str = ""):
    """Translate ``source`` and interpret it. Return the code and the process."""
    code = compile_source(source)
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".vc", delete=False, encoding="utf-8", newline="\n"
    ) as handle:
        handle.write(code)
        path = handle.name
    try:
        result = subprocess.run(
            ["java", "-jar", str(JAR), path],
            input=stdin,
            text=True,
            capture_output=True,
            timeout=20,
        )
    finally:
        Path(path).unlink(missing_ok=True)
    return code, result


def compiler_status(source: str) -> tuple[int, str | None]:
    """Return the compiler exit code and VYPcode, or None when translation fails."""
    try:
        return 0, compile_source(source)
    except LexerError:
        return 11, None
    except ParserError:
        return 12, None
    except TranslationError as exc:
        return exc.code, None


class LectureAnalysisTests(unittest.TestCase):
    def test_constant_folding_matches_vypcode_integer_division(self):
        self.assertEqual(fold_int("+", 1, 2), 3)
        self.assertEqual(fold_int("*", 2, 3), 6)
        self.assertEqual(fold_int("/", -7, 2), -3)
        self.assertIsNone(fold_int("/", 1, 0))
        self.assertEqual(fold_int("&&", 2, 3), 1)
        self.assertEqual(fold_int("||", 0, 4), 1)

    def test_leaders_split_jumps_and_labels(self):
        quads = [
            ("mov", "a", ("imm", 1)),
            ("ifz", "a", "Lelse"),
            ("writei", "a"),
            ("goto", "Lend"),
            ("label", "Lelse"),
            ("writei", ("imm", 0)),
            ("label", "Lend"),
        ]

        blocks = split_blocks(quads)

        self.assertEqual(
            [[quad[0] for quad in block] for block in blocks],
            [
                ["mov", "ifz"],
                ["writei", "goto"],
                ["label", "writei"],
                ["label"],
            ],
        )

    def test_next_use_keeps_a_temporary_live_until_its_last_read(self):
        block = [
            ("binop", "+", "t", "a", "b", "int"),
            ("mov", "c", "t"),
        ]

        facts = next_use_table(block, {"a", "b", "c", "t"}, {"a", "b", "c"})

        self.assertIn("t", facts[0].after_live)
        self.assertNotIn("t", facts[1].after_live)
        self.assertIn("c", facts[1].after_live)
        self.assertEqual(facts[0].before_next["a"], 0)
        self.assertEqual(facts[1].before_next["t"], 1)


class TranslationTests(unittest.TestCase):
    def test_header_names_vypcode_1_0(self):
        code = compile_source("void main(void) {}")

        self.assertTrue(code.startswith("# VYPcode: 1.0\n"))
        self.assertIn("ALIAS FP $7", code)
        self.assertIn("LABEL fn:main", code)
        self.assertIn("CALL [$SP], fn:main", code)

    def test_folded_arithmetic_is_printed_directly(self):
        code, result = run_program("void main(void) { print(1 + 2 * 3); }")

        self.assertEqual(result.returncode, 0, result.stderr + code)
        self.assertEqual(result.stdout, "7")
        self.assertIn("WRITEI 7", code)

    def test_name_and_type_errors_keep_their_exit_codes(self):
        with self.assertRaises(TranslationError) as missing:
            compile_source("void main(void) { print(a); }")
        self.assertEqual(missing.exception.code, 14)

        with self.assertRaises(TranslationError) as mismatch:
            compile_source('void main(void) { int a; a = "x"; }')
        self.assertEqual(mismatch.exception.code, 13)


class ExecutionTests(unittest.TestCase):
    def assert_output(self, source: str, expected: str, stdin: str = ""):
        code, result = run_program(source, stdin)
        self.assertEqual(result.returncode, 0, result.stderr + "\n" + code)
        self.assertEqual(result.stdout, expected, code)

    def test_locals_control_flow_and_calls(self):
        source = """
        int add(int a, int b) { return a + b; }
        void main(void) {
            int a; int b; int s; int i;
            a = 10;
            b = a + 1;
            print(add(b, 31));
            i = 1;
            while (i <= 3) { s = s + i; i = i + 1; }
            if (s == 6) { print(1); } else { print(0); }
            if (0) { print(9); } else { print(8); }
            print(!0);
            print(1 - 5);
            print(8 / 3);
            { int a; a = 2; print(a); }
            print(a);
        }
        """
        self.assert_output(source, "42181-42210")

    def test_recursive_factorial_from_the_specification(self):
        source = r"""
        void main(void) {
            int a; int res;
            print("Enter an integer to compute its factorial:");
            a = readInt();
            if (a < 0) {
                print("\nFactorial of a negative integer is undefined!\n");
            } else {
                print("\nThe result is: ", factorial(a), "\n");
            }
        }
        int factorial(int n) {
            int decremented_n, temp_result;
            if (n < 2) { return 1; }
            else { decremented_n = n - 1; temp_result = factorial(decremented_n); }
            return n * temp_result;
        }
        """
        self.assert_output(
            source,
            "Enter an integer to compute its factorial:\nThe result is: 120\n",
            "5\n",
        )
        self.assert_output(
            source,
            "Enter an integer to compute its factorial:\n"
            "Factorial of a negative integer is undefined!\n",
            "-1\n",
        )

    def test_strings_length_and_substring(self):
        source = r"""
        void main(void) {
            string s;
            s = "abcdef";
            print(s + "!");
            print(subStr(s, 2, 3));
            print(subStr(s, 4, 10));
            int neg;
            neg = 0 - 1;
            print(subStr(s, neg, 2));
            print("[");
            print(subStr(s, 0, 0));
            print("]");
            print(length("x\nz"));
            print(subStr(s, 6, 2));
            print(s < "abcdeg");
            print(s == "abcdef");
            print("b" > "a");
            string t;
            t = s;
            print(t);
        }
        """
        self.assert_output(source, "abcdef!cdeef[]3111abcdef")

    def test_string_program_from_the_specification(self):
        source = r"""
        void main(void) {
            string str1, str2;
            int p;
            str1 = "This is some text";
            str2 = str1 + " that can be a little longer.";
            print(str1, length(str2), str2, "\n");
            str1 = readString();
            while ((subStr(str1, p, 1)) != "") { p = p + 1; }
            print("\nThe length of \"", str1, "\", is ", p, " characters.\n");
        }
        """
        text = "This is some text"
        extra = " that can be a little longer."
        joined = text + extra
        expected = (
            f"{text}{len(joined)}{joined}\n"
            '\nThe length of "ab", is 2 characters.\n'
        )
        self.assert_output(source, expected, "ab\n")

    def test_objects_methods_super_and_cast(self):
        source = r"""
        class Shape : Object {
            int id;
            void Shape(void) { print("S"); }
            string name(void) { return "Shape"; }
            string toString(void) { return "instance of Shape " + (string)this.id; }
        }
        class Rectangle : Shape {
            int height, width;
            void Rectangle(void) { print("R"); }
            string name(void) { return super.name() + "Rectangle"; }
            int area(void) { return this.height * this.width; }
            string toString(void) {
                return super.toString() + " - rectangle " + (string)(this.area());
            }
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
            print(r.name());
            print(r.getClass());
            Rectangle q;
            q = (Rectangle)s;
            print(q.area());
            Rectangle other;
            Rectangle same;
            other = new Rectangle;
            same = r;
            print(r == other);
            print(r == same);
            print(r != other);
            Box b;
            if (b) { print(1); } else { print(0); }
            b = new Box;
            if (b && 1) { print(1); } else { print(0); }
        }
        class Box : Object { int x; }
        """
        # Input width 3, height 4. area = 12.
        # Constructors: Shape then Rectangle for r, then again for other.
        self.assert_output(
            source,
            "SRinstance of Shape 42 - rectangle 12ShapeRectangleRectangle12SR01101",
            "3\n4\n",
        )

    def test_failed_dynamic_cast_exits_28(self):
        source = """
        class Shape : Object { int id; }
        class Rectangle : Shape { int width; }
        void main(void) {
            Shape s;
            s = new Shape;
            Rectangle r;
            r = (Rectangle)s;
            print(1);
        }
        """
        _code, result = run_program(source)
        self.assertEqual(result.returncode, 28, result.stderr)
        self.assertNotIn("1", result.stdout)

    def test_string_assignment_copies_the_chunk(self):
        code = compile_source('void main(void) { string s; s = "ab"; print(s); }')
        self.assertIn("\nCOPY ", code)

    def test_missing_return_uses_the_default_value(self):
        source = """
        int zero(void) { int unused; }
        string blank(void) { int unused; }
        void main(void) {
            print(zero());
            print(blank());
        }
        """
        self.assert_output(source, "0")

    def test_string_argument_is_copied_and_object_argument_is_shared(self):
        source = """
        void setText(string value) { value = "changed"; }
        class Cell : Object { int value; }
        void setValue(Cell cell) { cell.value = 7; }
        void main(void) {
            string text;
            text = "a";
            setText(text);
            print(text);
            Cell cell;
            cell = new Cell;
            setValue(cell);
            print(cell.value);
        }
        """
        self.assert_output(source, "a7")


class SpecificationExampleTests(unittest.TestCase):
    def test_official_language_examples(self):
        with zipfile.ZipFile(EXAMPLES) as archive:
            sources = [name for name in archive.namelist() if name.endswith(".vyplang")]
            self.assertGreaterEqual(len(sources), 9)
            for name in sources:
                with self.subTest(example=name):
                    stem = name[: -len(".vyplang")]
                    source = archive.read(name).decode("utf-8")
                    status, code = compiler_status(source)
                    expected_status = 0
                    ret_name = f"{stem}.ret"
                    if ret_name in archive.namelist():
                        expected_status = int(archive.read(ret_name).decode("utf-8").strip())
                    self.assertEqual(status, expected_status)
                    if expected_status != 0:
                        continue
                    with tempfile.NamedTemporaryFile(
                        mode="w",
                        suffix=".vc",
                        delete=False,
                        encoding="utf-8",
                        newline="\n",
                    ) as handle:
                        handle.write(code)
                        path = handle.name
                    stdin = ""
                    in_name = f"{stem}.in"
                    if in_name in archive.namelist():
                        stdin = archive.read(in_name).decode("utf-8")
                    try:
                        result = subprocess.run(
                            ["java", "-jar", str(JAR), path],
                            input=stdin,
                            text=True,
                            capture_output=True,
                            timeout=20,
                        )
                    finally:
                        Path(path).unlink(missing_ok=True)
                    expected = archive.read(f"{stem}.out").decode("utf-8")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, expected)
