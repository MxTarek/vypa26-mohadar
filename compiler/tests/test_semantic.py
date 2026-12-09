"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Semantic analyzer tests: Mohammed Tarek (x246661)

"""
import unittest

from compiler.parser import parse
from compiler.semantic import (
    BUILTIN_FUNCTION_NAMES,
    analyze_semantics,
    check_main_function,
    check_inheritance_cycles,
    check_inherited_members,
    check_expression_names,
    check_parent_classes,
    collect_class_members,
    collect_global_symbols,
    check_local_names,
    find_field_type,
    get_expression_type,
    find_method,
    find_variable_type,
    name_error,
    type_error,
)


class SemanticDiagnosticTests(unittest.TestCase):
    def test_type_error_returns_code_13_and_message(self):
        error = type_error("cannot assign a string to an int")

        self.assertEqual(error, (13, "cannot assign a string to an int"))

    def test_name_error_returns_code_14_and_message(self):
        error = name_error("variable 'count' is not defined")

        self.assertEqual(error, (14, "variable 'count' is not defined"))


class SemanticInputTests(unittest.TestCase):
    def test_parser_returns_class_and_function_definitions(self):
        source = "class Box : Object { int size; } void main(void) {}"

        program = parse(source)

        self.assertEqual(program[0], "program")
        definitions = program[1]
        self.assertEqual(
            definitions[0],
            ("class", "Box", "Object", [("var_def", "int", ["size"])]),
        )
        self.assertEqual(
            definitions[1],
            ("function", "void", "main", [], []),
        )


class GlobalSymbolTests(unittest.TestCase):
    def test_collects_function_signatures_and_classes(self):
        source = """
        class Box : Object { int size; }
        int getSize(Box box) { return box.size; }
        void main(void) {}
        """

        symbols, errors = collect_global_symbols(parse(source))

        self.assertEqual(errors, [])
        self.assertEqual(
            symbols["classes"]["Box"],
            {"parent": "Object", "members": [("var_def", "int", ["size"])]},
        )
        self.assertEqual(
            symbols["functions"]["getSize"],
            {
                "return_type": "int",
                "parameters": [("param", "Box", "box")],
                "body": [("return", ("field_access", ("var", "box"), "size"))],
            },
        )

    def test_reports_duplicate_function_and_keeps_first(self):
        source = "void main(void) {} int main(void) { return 0; }"

        symbols, errors = collect_global_symbols(parse(source))

        self.assertEqual(
            errors,
            [(14, "duplicate function definition 'main'")],
        )
        self.assertEqual(symbols["functions"]["main"]["return_type"], "void")

    def test_reports_duplicate_class_and_keeps_first(self):
        source = "class Box : Object {} class Box : Object { int size; }"

        symbols, errors = collect_global_symbols(parse(source))

        self.assertEqual(errors, [(14, "duplicate class definition 'Box'")])
        self.assertEqual(symbols["classes"]["Box"]["members"], [])


class MainFunctionTests(unittest.TestCase):
    def test_accepts_required_main_signature(self):
        symbols, _ = collect_global_symbols(parse("void main(void) {}"))

        self.assertEqual(check_main_function(symbols), [])


class SemanticAnalysisTests(unittest.TestCase):
    def test_runs_all_semantic_checks_and_returns_symbol_table(self):
        program = parse(
            'class Child : Missing {} int count(void) { return "wrong"; } '
            'int main(int argument) { return 0; }'
        )

        symbols, errors = analyze_semantics(program)

        self.assertIn("Child", symbols["classes"])
        self.assertEqual(
            errors,
            [
                (14, "main must have signature void main(void)"),
                (14, "class 'Child' extends unknown class 'Missing'"),
                (13, "return value in function 'count' has type 'string', "
                 "expected 'int'"),
            ],
        )

    def test_accepts_a_valid_program(self):
        program = parse("class Box : Object { int size; } void main(void) {}")

        _, errors = analyze_semantics(program)

        self.assertEqual(errors, [])

    def test_reports_missing_main(self):
        symbols, _ = collect_global_symbols(parse("int add(int a, int b) { return a + b; }"))

        self.assertEqual(
            check_main_function(symbols),
            [(14, "program must define void main(void)")],
        )

    def test_reports_main_with_wrong_return_type(self):
        symbols, _ = collect_global_symbols(parse("int main(void) { return 0; }"))

        self.assertEqual(
            check_main_function(symbols),
            [(14, "main must have signature void main(void)")],
        )

    def test_reports_main_with_parameters(self):
        symbols, _ = collect_global_symbols(parse("void main(int count) {}"))

        self.assertEqual(
            check_main_function(symbols),
            [(14, "main must have signature void main(void)")],
        )


class ClassSymbolTests(unittest.TestCase):
    def test_collects_fields_and_methods_by_name(self):
        source = "class Box : Object { int size; int getSize(void) { return this.size; } }"
        symbols, _ = collect_global_symbols(parse(source))

        symbols, errors = collect_class_members(symbols)

        self.assertEqual(errors, [])
        self.assertEqual(
            symbols["classes"]["Box"]["fields"],
            {"size": "int"},
        )
        self.assertEqual(
            symbols["classes"]["Box"]["methods"]["getSize"]["return_type"],
            "int",
        )

    def test_reports_repeated_field_names(self):
        source = "class Box : Object { int size, size; }"
        symbols, _ = collect_global_symbols(parse(source))

        _, errors = collect_class_members(symbols)

        self.assertEqual(errors, [(14, "duplicate member 'size' in class 'Box'")])

    def test_reports_field_and_method_with_same_name(self):
        source = "class Box : Object { int size; void size(void) {} }"
        symbols, _ = collect_global_symbols(parse(source))

        _, errors = collect_class_members(symbols)

        self.assertEqual(errors, [(14, "duplicate member 'size' in class 'Box'")])

    def test_accepts_object_as_parent(self):
        symbols, _ = collect_global_symbols(parse("class Box : Object {}"))

        self.assertEqual(check_parent_classes(symbols), [])

    def test_reports_unknown_parent(self):
        symbols, _ = collect_global_symbols(parse("class Box : Missing {}"))

        self.assertEqual(
            check_parent_classes(symbols),
            [(14, "class 'Box' extends unknown class 'Missing'")],
        )

    def test_accepts_a_parent_chain_without_cycles(self):
        source = "class Base : Object {} class Child : Base {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_inheritance_cycles(symbols), [])

    def test_reports_inheritance_cycle_once(self):
        source = "class First : Second {} class Second : First {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_inheritance_cycles(symbols),
            [(14, "inheritance cycle: First -> Second -> First")],
        )

    def test_object_has_its_builtin_methods(self):
        symbols, _ = collect_global_symbols(parse("void main(void) {}"))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            set(symbols["classes"]["Object"]["methods"]),
            {"toString", "getClass"},
        )

    def test_rejects_redefining_an_inherited_field(self):
        source = "class Base : Object { int id; } class Child : Base { int id; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_inherited_members(symbols),
            [(14, "field 'id' in class 'Child' redefines an inherited field")],
        )

    def test_accepts_method_override_with_same_types(self):
        source = """
        class Base : Object { int value(int oldName) { return oldName; } }
        class Child : Base { int value(int newName) { return newName; } }
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_inherited_members(symbols), [])

    def test_finds_a_field_on_its_class(self):
        source = "class Box : Object { int size; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(find_field_type("Box", "size", symbols), "int")

    def test_finds_an_inherited_field(self):
        source = "class Base : Object { string name; } class Child : Base {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(find_field_type("Child", "name", symbols), "string")

    def test_returns_none_for_a_missing_field(self):
        symbols, _ = collect_global_symbols(parse("class Box : Object {}"))
        symbols, _ = collect_class_members(symbols)

        self.assertIsNone(find_field_type("Box", "missing", symbols))

    def test_finds_a_method_on_its_class(self):
        source = "class Box : Object { int size(void) { return 1; } }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            find_method("Box", "size", symbols)["return_type"],
            "int",
        )

    def test_finds_an_inherited_method(self):
        source = "class Base : Object { int size(void) { return 1; } } class Child : Base {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(find_method("Child", "size", symbols)["return_type"], "int")

    def test_returns_none_for_a_missing_method(self):
        symbols, _ = collect_global_symbols(parse("class Box : Object {}"))
        symbols, _ = collect_class_members(symbols)

        self.assertIsNone(find_method("Box", "missing", symbols))

    def test_rejects_method_override_with_different_types(self):
        source = """
        class Base : Object { int value(int number) { return number; } }
        class Child : Base { string value(string text) { return text; } }
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_inherited_members(symbols),
            [(13, "method 'value' in class 'Child' has an incompatible override signature")],
        )

    def test_checks_override_of_builtin_object_method(self):
        source = "class Box : Object { int toString(void) { return 0; } }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_inherited_members(symbols),
            [(13, "method 'toString' in class 'Box' has an incompatible override signature")],
        )


class LocalDeclarationTests(unittest.TestCase):
    def test_reports_duplicate_local_in_same_scope(self):
        source = "void main(void) { int count; int count; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "duplicate variable 'count' in function 'main'")],
        )

    def test_reports_local_with_same_name_as_parameter(self):
        source = "void main(int count) { int count; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "duplicate variable 'count' in function 'main'")],
        )

    def test_allows_shadowing_in_nested_block(self):
        source = "void main(void) { int count; { int count; } }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_local_names(symbols), [])

    def test_each_if_branch_and_loop_has_its_own_scope(self):
        source = """
        void main(void) {
            int count;
            if (1) { int count; } else { int count; }
            while (1) { int count; }
        }
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_local_names(symbols), [])

    def test_reports_duplicate_parameters(self):
        source = "void main(int count, int count) {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "duplicate variable 'count' in function 'main'")],
        )

    def test_reports_local_name_that_conflicts_with_class(self):
        source = "class Box : Object {} void main(void) { int Box; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [
                (
                    14,
                    "variable 'Box' in function 'main' conflicts with a function or class name",
                )
            ],
        )

    def test_reports_local_name_that_conflicts_with_builtin_function(self):
        source = "void main(void) { int print; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [
                (
                    14,
                    "variable 'print' in function 'main' conflicts with a function or class name",
                )
            ],
        )


class VariableLookupTests(unittest.TestCase):
    def test_finds_type_in_outer_scope(self):
        scopes = [{"count": "int"}, {}]

        self.assertEqual(find_variable_type("count", scopes), "int")

    def test_inner_scope_shadows_outer_scope(self):
        scopes = [{"count": "int"}, {"count": "string"}]

        self.assertEqual(find_variable_type("count", scopes), "string")

    def test_returns_none_for_unknown_name(self):
        scopes = [{"count": "int"}, {}]

        self.assertIsNone(find_variable_type("missing", scopes))

    def test_expression_finds_undefined_variable(self):
        expression = ("var", "missing")

        self.assertEqual(
            check_expression_names(
                expression, [{}], set(), set(), "function 'main'"
            ),
            [(14, "variable 'missing' is not defined in function 'main'")],
        )

    def test_expression_checks_variables_on_both_sides_of_operator(self):
        expression = ("binary", "+", ("var", "left"), ("var", "right"))

        self.assertEqual(
            check_expression_names(
                expression, [{"left": "int"}], set(), set(), "function 'main'"
            ),
            [(14, "variable 'right' is not defined in function 'main'")],
        )

    def test_expression_checks_function_call_arguments(self):
        expression = ("function_call_expr", "print", [("var", "missing")])

        self.assertEqual(
            check_expression_names(
                expression,
                [{}],
                BUILTIN_FUNCTION_NAMES,
                set(),
                "function 'main'",
            ),
            [(14, "variable 'missing' is not defined in function 'main'")],
        )

    def test_expression_checks_object_used_for_field_access(self):
        expression = ("field_access", ("var", "box"), "size")

        self.assertEqual(
            check_expression_names(
                expression, [{}], set(), set(), "function 'main'"
            ),
            [(14, "variable 'box' is not defined in function 'main'")],
        )

    def test_expression_check_rejects_an_unknown_tree_kind(self):
        with self.assertRaisesRegex(ValueError, "unsupported expression kind"):
            check_expression_names(
                ("new_expression_kind",), [{}], set(), set(), "test"
            )

    def test_expression_reports_undefined_function(self):
        expression = ("function_call_expr", "missing", [])

        self.assertEqual(
            check_expression_names(
                expression, [{}], set(), set(), "function 'main'"
            ),
            [(14, "function 'missing' is not defined")],
        )

    def test_expression_requires_cast_type_to_be_defined(self):
        expression = ("cast", "Missing", ("int_lit", "1"))

        self.assertEqual(
            check_expression_names(
                expression, [{}], set(), {"Object"}, "function 'main'"
            ),
            [(14, "type 'Missing' in function 'main' is not defined")],
        )

    def test_expression_requires_new_class_to_be_defined(self):
        expression = ("new", "Missing")

        self.assertEqual(
            check_expression_names(
                expression, [{}], set(), {"Object"}, "function 'main'"
            ),
            [(14, "class 'Missing' is not defined")],
        )


class VariableReferenceTests(unittest.TestCase):
    def test_accepts_variable_declared_before_use(self):
        source = "void main(void) { int count; count = 1; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_local_names(symbols), [])

    def test_reports_undefined_assignment_target(self):
        source = "void main(void) { count = 1; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "variable 'count' is not defined in function 'main'")],
        )

    def test_reports_undefined_variable_in_expression(self):
        source = "void main(void) { int count; count = missing + 1; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "variable 'missing' is not defined in function 'main'")],
        )

    def test_variable_is_not_visible_before_its_declaration(self):
        source = "void main(void) { count = 1; int count; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "variable 'count' is not defined in function 'main'")],
        )

    def test_inner_variable_is_not_visible_after_its_block(self):
        source = "void main(void) { { int count; } count = 1; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "variable 'count' is not defined in function 'main'")],
        )

    def test_accepts_a_user_defined_function_call(self):
        source = "void greet(void) {} void main(void) { greet(); }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_local_names(symbols), [])

    def test_accepts_a_builtin_function_call(self):
        source = 'void main(void) { print("hello"); }'
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_local_names(symbols), [])

    def test_reports_undefined_function_call(self):
        source = "void main(void) { missing(); }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "function 'missing' is not defined")],
        )

    def test_rejects_user_redefinition_of_builtin_function(self):
        source = "void readInt(void) {} void main(void) {}"

        _, errors = collect_global_symbols(parse(source))

        self.assertEqual(errors, [(14, "duplicate function definition 'readInt'")])

    def test_reports_unknown_class_in_parameter_type(self):
        source = "void use(Missing value) {} void main(void) {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "type 'Missing' in function 'use' is not defined")],
        )

    def test_reports_unknown_class_in_return_type(self):
        source = "Missing create(void) {} void main(void) {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "type 'Missing' in function 'create' is not defined")],
        )

    def test_reports_unknown_class_in_field_type(self):
        source = "class Box : Object { Missing item; } void main(void) {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "type 'Missing' in field 'item' in class 'Box' is not defined")],
        )

    def test_reports_unknown_class_created_with_new(self):
        source = "void main(void) { Object item; item = new Missing; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "class 'Missing' is not defined")],
        )

    def test_accepts_a_declared_class_as_a_type(self):
        source = """
        class Box : Object {}
        Box create(Box input) { return input; }
        void main(void) { Box item; item = new Box; }
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_local_names(symbols), [])

    def test_statement_check_rejects_an_unknown_tree_kind(self):
        symbols = {
            "functions": {
                "main": {
                    "return_type": "void",
                    "parameters": [],
                    "body": [("new_statement_kind",)],
                }
            },
            "classes": {},
        }

        with self.assertRaisesRegex(ValueError, "unsupported statement kind"):
            check_local_names(symbols)


class ExpressionTypeTests(unittest.TestCase):
    def test_integer_and_string_literals_have_primitive_types(self):
        symbols, _ = collect_global_symbols(parse("void main(void) {}"))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(get_expression_type(("int_lit", "3"), [], symbols), "int")
        self.assertEqual(get_expression_type(("str_lit", "hello"), [], symbols), "string")

    def test_variable_type_comes_from_the_visible_scope(self):
        symbols, _ = collect_global_symbols(parse("void main(void) {}"))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            get_expression_type(("var", "name"), [{"name": "string"}], symbols),
            "string",
        )

    def test_string_addition_returns_string_type(self):
        symbols, _ = collect_global_symbols(parse("void main(void) {}"))
        symbols, _ = collect_class_members(symbols)
        expression = ("binary", "+", ("str_lit", "a"), ("str_lit", "b"))

        self.assertEqual(get_expression_type(expression, [], symbols), "string")

    def test_new_expression_returns_the_class_type(self):
        symbols, _ = collect_global_symbols(parse("class Box : Object {}"))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(get_expression_type(("new", "Box"), [], symbols), "Box")

    def test_this_and_super_use_the_current_class(self):
        source = "class Base : Object {} class Child : Base {}"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(get_expression_type(("this",), [], symbols, "Child"), "Child")
        self.assertEqual(get_expression_type(("super",), [], symbols, "Child"), "Base")

    def test_field_and_method_results_use_inherited_types(self):
        source = """
        class Base : Object {
            string name;
            int size(void) { return 1; }
        }
        class Child : Base {}
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)
        scopes = [{"child": "Child"}]

        self.assertEqual(
            get_expression_type(
                ("field_access", ("var", "child"), "name"), scopes, symbols
            ),
            "string",
        )
        self.assertEqual(
            get_expression_type(
                ("method_call_expr", ("var", "child"), "size", []),
                scopes,
                symbols,
            ),
            "int",
        )

    def test_function_and_builtin_calls_return_their_declared_types(self):
        source = 'string greeting(void) { return "hi"; } void main(void) {}'
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            get_expression_type(("function_call_expr", "greeting", []), [], symbols),
            "string",
        )
        self.assertEqual(
            get_expression_type(("function_call_expr", "readInt", []), [], symbols),
            "int",
        )


class CallArgumentTests(unittest.TestCase):
    def _check_source(self, source):
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)
        return check_local_names(symbols)

    def test_checks_user_function_argument_count(self):
        source = "int add(int left, int right) { return left + right; } void main(void) { add(1); }"

        self.assertEqual(
            self._check_source(source),
            [(13, "function 'add' expects 2 arguments but got 1")],
        )

    def test_checks_user_function_argument_type(self):
        source = 'void use(int number) {} void main(void) { use("text"); }'

        self.assertEqual(
            self._check_source(source),
            [(13, "argument 1 of function 'use' expects 'int' but got 'string'")],
        )

    def test_accepts_a_subclass_as_an_object_argument(self):
        source = """
        class Base : Object {}
        class Child : Base {}
        void use(Base value) {}
        void main(void) { Child child; use(child); }
        """

        self.assertEqual(self._check_source(source), [])

    def test_checks_method_arguments(self):
        source = """
        class Box : Object { void setSize(int size) {} }
        void main(void) { Box box; box.setSize(); }
        """

        self.assertEqual(
            self._check_source(source),
            [(13, "method 'setSize' expects 1 arguments but got 0")],
        )

    def test_checks_builtin_signatures(self):
        source = 'void main(void) { length(1); readInt("extra"); print(); }'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "argument 1 of function 'length' expects 'string' but got 'int'"),
                (13, "function 'readInt' expects 0 arguments but got 1"),
                (13, "function 'print' expects at least 1 argument but got 0"),
            ],
        )

    def test_print_accepts_multiple_primitive_arguments(self):
        source = 'void main(void) { print("value=", 3); }'

        self.assertEqual(self._check_source(source), [])


class AssignmentTypeTests(unittest.TestCase):
    def _check_source(self, source):
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)
        return check_local_names(symbols)

    def test_rejects_assigning_string_to_integer_variable(self):
        source = 'void main(void) { int count; count = "wrong"; }'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "cannot assign value of type 'string' to variable 'count' "
                 "of type 'int'")
            ],
        )

    def test_accepts_assigning_a_subclass_to_parent_variable(self):
        source = """
        class Base : Object {}
        class Child : Base {}
        void main(void) { Base item; Child child; item = child; }
        """

        self.assertEqual(self._check_source(source), [])

    def test_rejects_assigning_parent_to_child_variable(self):
        source = """
        class Base : Object {}
        class Child : Base {}
        void main(void) { Base item; Child child; child = item; }
        """

        self.assertEqual(
            self._check_source(source),
            [
                (13, "cannot assign value of type 'Base' to variable 'child' "
                 "of type 'Child'")
            ],
        )

    def test_checks_field_assignment_types(self):
        source = 'class Box : Object { int size; } void main(void) { Box box; box.size = "wrong"; }'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "cannot assign value of type 'string' to field 'size' "
                 "of type 'int'")
            ],
        )


class ReturnTypeTests(unittest.TestCase):
    def _check_source(self, source):
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)
        return check_local_names(symbols)

    def test_rejects_a_return_value_with_the_wrong_type(self):
        source = 'int getCount(void) { return "wrong"; } void main(void) {}'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "return value in function 'getCount' has type 'string', "
                 "expected 'int'")
            ],
        )

    def test_requires_a_value_when_return_type_is_not_void(self):
        source = "int getCount(void) { return; } void main(void) {}"

        self.assertEqual(
            self._check_source(source),
            [(13, "function 'getCount' must return a value of type 'int'")],
        )

    def test_rejects_a_value_from_a_void_method(self):
        source = 'class Box : Object { void clear(void) { return 1; } } void main(void) {}'

        self.assertEqual(
            self._check_source(source),
            [(13, "void method Box.clear cannot return a value")],
        )

    def test_accepts_a_subclass_as_an_object_return_value(self):
        source = """
        class Base : Object {}
        class Child : Base {}
        Base getItem(void) { return new Child; }
        void main(void) {}
        """

        self.assertEqual(self._check_source(source), [])

    def test_allows_a_non_void_callable_to_fall_through(self):
        source = "int useDefault(void) {} void main(void) {}"

        self.assertEqual(self._check_source(source), [])


class ExpressionOperatorTests(unittest.TestCase):
    def _check_source(self, source):
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)
        return check_local_names(symbols)

    def test_accepts_supported_primitive_and_object_operators(self):
        source = """
        class Item : Object {}
        void main(void) {
            Item left;
            Item right;
            int number;
            string text;
            number = 2 * 3 + 4 / 2;
            text = "a" + "b";
            if (left && !right) {} else {}
            if (text < "z") {} else {}
            if (left == right) {} else {}
        }
        """

        self.assertEqual(self._check_source(source), [])

    def test_rejects_unsupported_arithmetic_operands(self):
        source = 'void main(void) { int result; result = 1 + "text"; }'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "operator '+' does not accept types 'int' and 'string' "
                 "in function 'main'")
            ],
        )

    def test_rejects_comparing_different_types(self):
        source = 'void main(void) { if (1 == "one") {} else {} }'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "operator '==' does not accept types 'int' and 'string' "
                 "in function 'main'")
            ],
        )

    def test_rejects_ordering_objects(self):
        source = "class Item : Object {} void main(void) { Item item; if (item < item) {} else {} }"

        self.assertEqual(
            self._check_source(source),
            [
                (13, "operator '<' does not accept types 'Item' and 'Item' "
                 "in function 'main'")
            ],
        )

    def test_rejects_negating_a_string(self):
        source = 'void main(void) { if (!"yes") {} else {} }'

        self.assertEqual(
            self._check_source(source),
            [(13, "operator '!' does not accept type 'string' in function 'main'")],
        )

    def test_rejects_string_logical_operands(self):
        source = 'void main(void) { if ("yes" && 1) {} else {} }'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "operator '&&' does not accept types 'string' and 'int' "
                 "in function 'main'")
            ],
        )

    def test_conditions_must_be_integer_or_object(self):
        source = 'void main(void) { if ("yes") {} else {} while ("no") {} }'

        self.assertEqual(
            self._check_source(source),
            [
                (13, "condition in function 'main' must be int or an object, "
                 "but got 'string'"),
                (13, "condition in function 'main' must be int or an object, "
                 "but got 'string'"),
            ],
        )

    def test_allows_integer_to_string_cast_and_rejects_string_to_integer(self):
        valid_source = 'void main(void) { string text; text = (string) 12; }'
        invalid_source = 'void main(void) { int number; number = (int) "12"; }'

        self.assertEqual(self._check_source(valid_source), [])
        self.assertEqual(
            self._check_source(invalid_source),
            [(13, "cannot cast type 'string' to 'int' in function 'main'")],
        )


class MemberAccessTests(unittest.TestCase):
    def test_accepts_members_found_on_a_parent_class(self):
        source = """
        class Base : Object {
            int id;
            int getId(void) { return this.id; }
        }
        class Child : Base {
            void useParentMethod(void) { super.getId(); }
        }
        void main(void) {
            Child child;
            child.id = 1;
            child.getId();
        }
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(check_local_names(symbols), [])

    def test_rejects_member_access_through_another_object_in_a_method(self):
        source = """
        class Box : Object {
            int size;
            int read(Box other) { return other.size; }
        }
        void main(void) {}
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [
                (14, "member access in method Box.read must use this or super directly")
            ],
        )

    def test_rejects_cascaded_member_access_in_a_method(self):
        source = """
        class Node : Object {
            Node child;
            int size;
            int read(void) { return this.child.size; }
        }
        void main(void) {}
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [
                (14, "member access in method Node.read must use this or super directly")
            ],
        )

    def test_rejects_member_access_on_a_function_result_outside_a_method(self):
        source = """
        class Box : Object { int size; }
        Box make(void) { return new Box; }
        void main(void) { make().size = 1; }
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [
                (14, "member access in function 'main' must start from an object variable")
            ],
        )

    def test_rejects_chained_member_access_outside_a_method(self):
        source = """
        class Child : Object { int size; }
        class Box : Object { Child child; }
        void main(void) { Box box; box.child.size = 1; }
        """
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [
                (14, "member access in function 'main' must start from an object variable")
            ],
        )

    def test_reports_missing_field_on_object(self):
        source = "class Box : Object {} void main(void) { Box box; box.missing = 1; }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "field 'missing' is not defined in class 'Box'")],
        )

    def test_reports_missing_method_on_object(self):
        source = "class Box : Object {} void main(void) { Box box; box.missing(); }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "method 'missing' is not defined in class 'Box'")],
        )

    def test_reports_member_access_on_primitive(self):
        source = "void main(void) { int number; number.foo(); }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(13, "cannot access a method through non-object type 'int' in function 'main'")],
        )

    def test_rejects_this_outside_a_method(self):
        source = 'void main(void) { print(this); }'
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "this is only available inside a class method")],
        )

    def test_rejects_super_outside_a_method(self):
        source = "void main(void) { print(super); }"
        symbols, _ = collect_global_symbols(parse(source))
        symbols, _ = collect_class_members(symbols)

        self.assertEqual(
            check_local_names(symbols),
            [(14, "super is not available in this method")],
        )


if __name__ == "__main__":
    unittest.main()
