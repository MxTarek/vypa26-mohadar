"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Semantic analyzer: Mohammed Tarek (x246661)

Small helpers for reporting VYPlanguage semantic errors."""

TYPE_ERROR_CODE = 13
NAME_ERROR_CODE = 14
BUILTIN_FUNCTION_NAMES = {"print", "readInt", "readString", "length", "subStr"}
BUILTIN_FUNCTION_RETURN_TYPES = {
    "print": "void",
    "readInt": "int",
    "readString": "string",
    "length": "int",
    "subStr": "string",
}
BUILTIN_FUNCTION_PARAMETER_TYPES = {
    "readInt": [],
    "readString": [],
    "length": ["string"],
    "subStr": ["string", "int", "int"],
}

SemanticDiagnostic = tuple[int, str]


def type_error(message: str) -> SemanticDiagnostic:
    """Return a message and code 13 for a type-checking problem."""
    return (TYPE_ERROR_CODE, message)


def name_error(message: str) -> SemanticDiagnostic:
    """Return a message and code 14 for a name or declaration problem."""
    return (NAME_ERROR_CODE, message)


def collect_global_symbols(program: tuple) -> tuple[dict, list[SemanticDiagnostic]]:
    """Read top-level definitions and return function/class tables and errors.

    `program` is the tuple tree returned by the parser. Each function or class
    goes into its own dictionary, where later checks can look it up by name.
    The built-in Object class is added so its methods are available to checks.
    """
    symbols = {
        "functions": {},
        "classes": {
            "Object": {
                "parent": None,
                "members": [
                    ("method", "string", "toString", [], []),
                    ("method", "string", "getClass", [], []),
                ],
            }
        },
    }
    errors = []

    for definition in program[1]:
        if definition[0] == "function":
            _, return_type, name, parameters, body = definition
            table = symbols["functions"]
            details = {
                "return_type": return_type,
                "parameters": parameters,
                "body": body,
            }
            kind = "function"
        elif definition[0] == "class":
            _, name, parent, members = definition
            table = symbols["classes"]
            details = {"parent": parent, "members": members}
            kind = "class"
        else:
            continue

        is_builtin_function = kind == "function" and name in BUILTIN_FUNCTION_NAMES
        if name in table or is_builtin_function:
            errors.append(name_error(f"duplicate {kind} definition {name!r}"))
            continue

        table[name] = details

    return symbols, errors


def check_main_function(symbols: dict) -> list[SemanticDiagnostic]:
    """Check that the function table contains exactly the required main form.

    `symbols` comes from `collect_global_symbols`. That function already reports
    repeated function names; this check reports a missing or invalid main.
    """
    main = symbols["functions"].get("main")
    if main is None:
        return [name_error("program must define void main(void)")]

    if main["return_type"] != "void" or main["parameters"] != []:
        return [name_error("main must have signature void main(void)")]

    return []


def collect_class_members(
    symbols: dict,
) -> tuple[dict, list[SemanticDiagnostic]]:
    """Turn each class's parser member list into field and method dictionaries.

    The input is the global table from `collect_global_symbols`. The returned
    table keeps each class parent and makes members easy to look up by name.
    """
    updated_symbols = {
        "functions": symbols["functions"],
        "classes": {},
    }
    errors = []

    for class_name, class_info in symbols["classes"].items():
        class_details = {
            "parent": class_info["parent"],
            "fields": {},
            "methods": {},
        }
        member_names = set()

        for member in class_info["members"]:
            if member[0] == "var_def":
                _, data_type, field_names = member
                for field_name in field_names:
                    if field_name in member_names:
                        errors.append(
                            name_error(
                                f"duplicate member {field_name!r} in class {class_name!r}"
                            )
                        )
                        continue
                    member_names.add(field_name)
                    class_details["fields"][field_name] = data_type

            elif member[0] == "method":
                _, return_type, method_name, parameters, body = member
                if method_name in member_names:
                    errors.append(
                        name_error(
                            f"duplicate member {method_name!r} in class {class_name!r}"
                        )
                    )
                    continue
                member_names.add(method_name)
                class_details["methods"][method_name] = {
                    "return_type": return_type,
                    "parameters": parameters,
                    "body": body,
                }

        updated_symbols["classes"][class_name] = class_details

    return updated_symbols, errors


def check_parent_classes(symbols: dict) -> list[SemanticDiagnostic]:
    """Read the class table and return code 14 for parents with no definition."""
    errors = []
    classes = symbols["classes"]

    for class_name, class_info in classes.items():
        parent_name = class_info["parent"]
        if parent_name is not None and parent_name not in classes:
            errors.append(
                name_error(
                    f"class {class_name!r} extends unknown class {parent_name!r}"
                )
            )

    return errors


def check_inheritance_cycles(symbols: dict) -> list[SemanticDiagnostic]:
    """Read class parent links and return code 14 for any inheritance cycle."""
    errors = []
    classes = symbols["classes"]
    reported_cycles = set()

    for class_name in classes:
        path = []
        current = class_name

        while current in classes:
            if current in path:
                cycle_start = path.index(current)
                cycle = path[cycle_start:]
                cycle_key = frozenset(cycle)

                # The same cycle can be found again when starting at another class.
                if cycle_key not in reported_cycles:
                    cycle_path = " -> ".join(cycle + [current])
                    errors.append(name_error(f"inheritance cycle: {cycle_path}"))
                    reported_cycles.add(cycle_key)
                break

            path.append(current)
            current = classes[current]["parent"]

    return errors


def check_inherited_members(symbols: dict) -> list[SemanticDiagnostic]:
    """Check fields and method signatures against every class in each parent chain.

    `symbols` must be the class tables returned by `collect_class_members`.
    The result is a list of code/message pairs for invalid field redefinitions
    and incompatible method overrides.
    """
    errors = []
    classes = symbols["classes"]

    for class_name, class_info in classes.items():
        checked_fields = set()
        checked_methods = set()
        checked_ancestors = set()
        parent_name = class_info["parent"]

        while parent_name in classes and parent_name not in checked_ancestors:
            parent_info = classes[parent_name]

            for field_name in class_info["fields"]:
                if field_name in parent_info["fields"] and field_name not in checked_fields:
                    errors.append(
                        name_error(
                            f"field {field_name!r} in class {class_name!r} "
                            "redefines an inherited field"
                        )
                    )
                    checked_fields.add(field_name)

            for method_name, method_info in class_info["methods"].items():
                parent_method = parent_info["methods"].get(method_name)
                if parent_method is None or method_name in checked_methods:
                    continue

                checked_methods.add(method_name)
                parameter_types = [parameter[1] for parameter in method_info["parameters"]]
                parent_parameter_types = [
                    parameter[1] for parameter in parent_method["parameters"]
                ]
                same_signature = (
                    method_info["return_type"] == parent_method["return_type"]
                    and parameter_types == parent_parameter_types
                )
                if not same_signature:
                    errors.append(
                        type_error(
                            f"method {method_name!r} in class {class_name!r} "
                            "has an incompatible override signature"
                        )
                    )

            checked_ancestors.add(parent_name)
            parent_name = parent_info["parent"]

    return errors


def find_field_type(
    class_name: str,
    field_name: str,
    symbols: dict,
) -> str | None:
    """Find a field's type in a class or its parents, or return None.

    `symbols` is the class table after member collection. The first match is
    the closest declaration to `class_name`.
    """
    classes = symbols["classes"]
    visited_classes = set()

    while class_name in classes and class_name not in visited_classes:
        visited_classes.add(class_name)
        class_info = classes[class_name]
        if field_name in class_info["fields"]:
            return class_info["fields"][field_name]
        class_name = class_info["parent"]

    return None


def find_method(
    class_name: str,
    method_name: str,
    symbols: dict,
) -> dict | None:
    """Find a method record in a class or its parents, or return None.

    `symbols` is the class table after member collection. The first match is
    the closest declaration, so an overriding method is returned first.
    """
    classes = symbols["classes"]
    visited_classes = set()

    while class_name in classes and class_name not in visited_classes:
        visited_classes.add(class_name)
        class_info = classes[class_name]
        if method_name in class_info["methods"]:
            return class_info["methods"][method_name]
        class_name = class_info["parent"]

    return None


def _is_subclass_of(class_name: str, expected_class: str, symbols: dict) -> bool:
    """Check whether a class is the expected class or one of its descendants."""
    current_class = class_name
    visited_classes = set()
    while current_class in symbols["classes"]:
        if current_class == expected_class:
            return True
        if current_class in visited_classes:
            return False
        visited_classes.add(current_class)
        current_class = symbols["classes"][current_class]["parent"]
        if current_class is None:
            return False
    return False


def _is_type_compatible(actual_type: str, expected_type: str, symbols: dict) -> bool:
    """Apply VYPlanguage's exact-type and subclass-assignment rules."""
    if actual_type == expected_type:
        return True
    if actual_type in symbols["classes"] and expected_type in symbols["classes"]:
        return _is_subclass_of(actual_type, expected_type, symbols)
    return False


def _check_assignment_type(
    value: tuple,
    expected_type: str | None,
    target_description: str,
    scopes: list[dict],
    symbols: dict,
    current_class: str | None,
) -> list[SemanticDiagnostic]:
    """Compare an assigned expression with the type required by its target."""
    if expected_type is None:
        return []

    actual_type = get_expression_type(value, scopes, symbols, current_class)
    if actual_type is None or _is_type_compatible(actual_type, expected_type, symbols):
        return []

    return [
        type_error(
            f"cannot assign value of type {actual_type!r} to {target_description} "
            f"of type {expected_type!r}"
        )
    ]


def _check_return_type(
    return_type: str,
    value: tuple | None,
    context: str,
    scopes: list[dict],
    symbols: dict,
    current_class: str | None,
) -> list[SemanticDiagnostic]:
    """Check that one return statement matches its callable's declared type."""
    if value is None:
        if return_type == "void":
            return []
        return [
            type_error(
                f"{context} must return a value of type {return_type!r}"
            )
        ]

    if return_type == "void":
        return [type_error(f"void {context} cannot return a value")]

    actual_type = get_expression_type(value, scopes, symbols, current_class)
    if actual_type is None or _is_type_compatible(actual_type, return_type, symbols):
        return []

    return [
        type_error(
            f"return value in {context} has type {actual_type!r}, "
            f"expected {return_type!r}"
        )
    ]


def _check_call_arguments(
    callable_name: str,
    arguments: list,
    parameters: list[str],
    scopes: list[dict],
    symbols: dict,
    callable_kind: str,
    current_class: str | None = None,
    variadic_primitive: bool = False,
) -> list[SemanticDiagnostic]:
    """Compare call arguments with the parameter types from a symbol record."""
    errors = []
    actual_count = len(arguments)
    expected_count = len(parameters)

    if variadic_primitive:
        if actual_count == 0:
            errors.append(
                type_error("function 'print' expects at least 1 argument but got 0")
            )
    elif actual_count != expected_count:
        errors.append(
            type_error(
                f"{callable_kind} {callable_name!r} expects {expected_count} arguments "
                f"but got {actual_count}"
            )
        )

    for index, (argument, expected_type) in enumerate(
        zip(arguments, parameters), start=1
    ):
        actual_type = get_expression_type(
            argument, scopes, symbols, current_class
        )
        if actual_type is None:
            continue
        if not _is_type_compatible(actual_type, expected_type, symbols):
            errors.append(
                type_error(
                    f"argument {index} of {callable_kind} {callable_name!r} "
                    f"expects {expected_type!r} but got {actual_type!r}"
                )
            )

    if variadic_primitive:
        for index, argument in enumerate(arguments, start=1):
            actual_type = get_expression_type(
                argument, scopes, symbols, current_class
            )
            if actual_type is not None and actual_type not in ("int", "string"):
                errors.append(
                    type_error(
                        f"argument {index} of function 'print' must be int or string, "
                        f"but got {actual_type!r}"
                    )
                )

    return errors


def _binary_result_type(
    operator: str,
    left_type: str,
    right_type: str,
    symbols: dict,
) -> str | None:
    """Return the result type when both operands are allowed for an operator."""
    if operator == "+":
        if left_type == right_type and left_type in ("int", "string"):
            return left_type
    elif operator in ("-", "*", "/"):
        if left_type == right_type == "int":
            return "int"
    elif operator in ("<", "<=", ">", ">="):
        if left_type == right_type and left_type in ("int", "string"):
            return "int"
    elif operator in ("==", "!="):
        same_primitive = left_type == right_type and left_type in ("int", "string")
        same_class = left_type == right_type and left_type in symbols["classes"]
        if same_primitive or same_class:
            return "int"
    elif operator in ("&&", "||"):
        valid_types = {"int", *symbols["classes"]}
        if left_type in valid_types and right_type in valid_types:
            return "int"
    return None


def _check_expression_operator_types(
    expression: tuple,
    scopes: list[dict],
    symbols: dict,
    context: str,
    current_class: str | None,
) -> list[SemanticDiagnostic]:
    """Report a type error when one operator has unsupported operand types."""
    expression_kind = expression[0]

    if expression_kind == "binary":
        operator, left, right = expression[1], expression[2], expression[3]
        left_type = get_expression_type(left, scopes, symbols, current_class)
        right_type = get_expression_type(right, scopes, symbols, current_class)
        if left_type is None or right_type is None:
            return []
        if _binary_result_type(operator, left_type, right_type, symbols) is not None:
            return []
        return [
            type_error(
                f"operator {operator!r} does not accept types "
                f"{left_type!r} and {right_type!r} in {context}"
            )
        ]

    if expression_kind == "unary":
        operator, operand = expression[1], expression[2]
        operand_type = get_expression_type(operand, scopes, symbols, current_class)
        if operand_type is None or operand_type == "int" or operand_type in symbols["classes"]:
            return []
        return [
            type_error(
                f"operator {operator!r} does not accept type {operand_type!r} in {context}"
            )
        ]

    if expression_kind == "cast":
        target_type, operand = expression[1], expression[2]
        operand_type = get_expression_type(operand, scopes, symbols, current_class)
        if operand_type is None:
            return []
        if _cast_result_type(target_type, operand_type, symbols) is not None:
            return []
        return [
            type_error(
                f"cannot cast type {operand_type!r} to {target_type!r} in {context}"
            )
        ]

    return []


def _cast_result_type(
    target_type: str,
    operand_type: str,
    symbols: dict,
) -> str | None:
    """Return the cast result type for conversions supported by VYPlanguage."""
    if target_type == "string" and operand_type == "int":
        return "string"
    if target_type in symbols["classes"] and operand_type in symbols["classes"]:
        return target_type
    return None


def _check_condition_type(
    expression: tuple,
    scopes: list[dict],
    symbols: dict,
    context: str,
    current_class: str | None,
) -> list[SemanticDiagnostic]:
    """Allow only integer or object expressions in if and while conditions."""
    condition_type = get_expression_type(expression, scopes, symbols, current_class)
    if condition_type is None or condition_type == "int":
        return []
    if condition_type in symbols["classes"]:
        return []
    return [
        type_error(
            f"condition in {context} must be int or an object, "
            f"but got {condition_type!r}"
        )
    ]


def get_expression_type(
    expression: tuple,
    scopes: list[dict],
    symbols: dict,
    current_class: str | None = None,
) -> str | None:
    """Find an expression's type from its parser tuple and visible symbols.

    `scopes` supplies local variable types, `symbols` supplies functions and
    classes, and `current_class` supplies the meaning of this/super in methods.
    Return None when a name or member has not been resolved yet.
    """
    expression_kind = expression[0]

    if expression_kind == "int_lit":
        return "int"
    if expression_kind == "str_lit":
        return "string"
    if expression_kind == "var":
        return find_variable_type(expression[1], scopes)
    if expression_kind == "new":
        class_name = expression[1]
        if class_name in symbols["classes"]:
            return class_name
        return None
    if expression_kind == "this":
        return current_class
    if expression_kind == "super":
        if current_class is None:
            return None
        return symbols["classes"][current_class]["parent"]
    if expression_kind == "cast":
        operand_type = get_expression_type(
            expression[2], scopes, symbols, current_class
        )
        if operand_type is None:
            return None
        return _cast_result_type(expression[1], operand_type, symbols)
    if expression_kind == "unary":
        operand_type = get_expression_type(
            expression[2], scopes, symbols, current_class
        )
        if operand_type == "int" or operand_type in symbols["classes"]:
            return "int"
        return None
    if expression_kind == "binary":
        left_type = get_expression_type(
            expression[2], scopes, symbols, current_class
        )
        right_type = get_expression_type(
            expression[3], scopes, symbols, current_class
        )
        if left_type is None or right_type is None:
            return None
        return _binary_result_type(expression[1], left_type, right_type, symbols)
    if expression_kind == "field_access":
        object_type = get_expression_type(
            expression[1], scopes, symbols, current_class
        )
        if object_type is not None:
            return find_field_type(object_type, expression[2], symbols)
        return None
    if expression_kind == "method_call_expr":
        object_type = get_expression_type(
            expression[1], scopes, symbols, current_class
        )
        if object_type is not None:
            method = find_method(object_type, expression[2], symbols)
            if method is not None:
                return method["return_type"]
        return None
    if expression_kind == "function_call_expr":
        function = symbols["functions"].get(expression[1])
        if function is not None:
            return function["return_type"]
        return BUILTIN_FUNCTION_RETURN_TYPES.get(expression[1])

    raise ValueError(f"unsupported expression kind: {expression_kind!r}")


def find_variable_type(name: str, scopes: list[dict]) -> str | None:
    """Find a variable's type, searching from the innermost scope outward.

    `scopes` is an outer-to-inner list of name-to-type dictionaries. The result
    is the nearest matching type, or None when no scope defines `name`.
    """
    for scope in reversed(scopes):
        if name in scope:
            return scope[name]
    return None


def _check_type_name(
    type_name: str,
    class_names: set[str],
    context: str,
    allow_void: bool = False,
) -> list[SemanticDiagnostic]:
    """Return a code-14 diagnostic when a declared type name is unknown."""
    if type_name in ("int", "string") or type_name in class_names:
        return []
    if allow_void and type_name == "void":
        return []
    return [name_error(f"type {type_name!r} in {context} is not defined")]


def check_expression_names(
    expression: tuple,
    scopes: list[dict],
    function_names: set[str],
    class_names: set[str],
    context: str,
    symbols: dict | None = None,
    current_class: str | None = None,
) -> list[SemanticDiagnostic]:
    """Check names and class types used inside one expression tuple.

    The tuple comes from the parser tree. `scopes`, `function_names`, and
    `class_names` tell the check which variables, functions, and types exist.
    The result contains code/message pairs for any missing names.
    """
    expression_kind = expression[0]

    if expression_kind == "var":
        variable_name = expression[1]
        if find_variable_type(variable_name, scopes) is None:
            return [
                name_error(
                    f"variable {variable_name!r} is not defined in {context}"
                )
            ]
        return []

    if expression_kind == "binary":
        errors = check_expression_names(
            expression[2], scopes, function_names, class_names, context,
            symbols, current_class,
        )
        errors.extend(
            check_expression_names(
                expression[3], scopes, function_names, class_names, context,
                symbols, current_class,
            )
        )
        if symbols is not None:
            errors.extend(
                _check_expression_operator_types(
                    expression, scopes, symbols, context, current_class
                )
            )
        return errors

    if expression_kind in ("unary", "cast"):
        errors = []
        if expression_kind == "cast":
            cast_type = expression[1]
            errors.extend(_check_type_name(cast_type, class_names, context))
        errors.extend(
            check_expression_names(
                expression[-1], scopes, function_names, class_names, context,
                symbols, current_class,
            )
        )
        if symbols is not None:
            errors.extend(
                _check_expression_operator_types(
                    expression, scopes, symbols, context, current_class
                )
            )
        return errors

    if expression_kind == "field_access":
        object_expression, field_name = expression[1], expression[2]
        errors = check_expression_names(
            object_expression, scopes, function_names, class_names, context,
            symbols, current_class,
        )
        if symbols is None:
            return errors

        object_type, receiver_errors = _check_member_receiver(
            object_expression, scopes, symbols, current_class, context, "field"
        )
        errors.extend(receiver_errors)
        if object_type is not None and find_field_type(object_type, field_name, symbols) is None:
            errors.append(
                name_error(f"field {field_name!r} is not defined in class {object_type!r}")
            )
        return errors

    if expression_kind == "function_call_expr":
        errors = []
        function_name = expression[1]
        arguments = expression[2]
        if function_name not in function_names:
            errors.append(name_error(f"function {function_name!r} is not defined"))
        for argument in arguments:
            errors.extend(
                check_expression_names(
                    argument, scopes, function_names, class_names, context,
                    symbols, current_class,
                )
            )
        if symbols is not None:
            function = symbols["functions"].get(function_name)
            if function is not None:
                parameter_types = [
                    parameter[1] for parameter in function["parameters"]
                ]
                errors.extend(
                    _check_call_arguments(
                        function_name,
                        arguments,
                        parameter_types,
                        scopes,
                        symbols,
                        "function",
                        current_class,
                    )
                )
            elif function_name == "print":
                errors.extend(
                    _check_call_arguments(
                        function_name, arguments, [], scopes, symbols,
                        "function", current_class, variadic_primitive=True,
                    )
                )
            elif function_name in BUILTIN_FUNCTION_PARAMETER_TYPES:
                errors.extend(
                    _check_call_arguments(
                        function_name,
                        arguments,
                        BUILTIN_FUNCTION_PARAMETER_TYPES[function_name],
                        scopes,
                        symbols,
                        "function",
                        current_class,
                    )
                )
        return errors

    if expression_kind == "method_call_expr":
        object_expression, method_name, arguments = (
            expression[1], expression[2], expression[3]
        )
        errors = check_expression_names(
            object_expression, scopes, function_names, class_names, context,
            symbols, current_class,
        )
        if symbols is not None:
            object_type, receiver_errors = _check_member_receiver(
                object_expression, scopes, symbols, current_class, context, "method"
            )
            errors.extend(receiver_errors)
            if object_type is not None:
                method = find_method(object_type, method_name, symbols)
                if method is None:
                    errors.append(
                        name_error(
                            f"method {method_name!r} is not defined in class {object_type!r}"
                        )
                    )
                else:
                    parameter_types = [
                        parameter[1] for parameter in method["parameters"]
                    ]
                    errors.extend(
                        _check_call_arguments(
                            method_name,
                            arguments,
                            parameter_types,
                            scopes,
                            symbols,
                            "method",
                            current_class,
                        )
                    )
        for argument in arguments:
            errors.extend(
                check_expression_names(
                    argument, scopes, function_names, class_names, context,
                    symbols, current_class,
                )
            )
        return errors

    if expression_kind == "new":
        class_name = expression[1]
        if class_name not in class_names:
            return [name_error(f"class {class_name!r} is not defined")]
        return []

    if expression_kind == "this":
        if symbols is not None and current_class is None:
            return [name_error("this is only available inside a class method")]
        return []

    if expression_kind == "super":
        if symbols is None:
            return []
        if current_class is None or symbols["classes"][current_class]["parent"] is None:
            return [name_error("super is not available in this method")]
        return []

    if expression_kind in ("int_lit", "str_lit"):
        return []

    raise ValueError(f"unsupported expression kind: {expression_kind!r}")


def _check_member_receiver(
    expression: tuple,
    scopes: list[dict],
    symbols: dict,
    current_class: str | None,
    context: str,
    member_kind: str,
) -> tuple[str | None, list[SemanticDiagnostic]]:
    """Return an object's class name, or a type error for primitive receivers."""
    if current_class is not None and expression[0] not in ("this", "super"):
        return None, [
            name_error(
                f"member access in {context} must use this or super directly"
            )
        ]
    if (
        current_class is None
        and expression[0] not in ("var", "this", "super")
    ):
        return None, [
            name_error(
                f"member access in {context} must start from an object variable"
            )
        ]

    object_type = get_expression_type(expression, scopes, symbols, current_class)
    if object_type is None:
        return None, []
    if object_type not in symbols["classes"]:
        return None, [
            type_error(
                f"cannot access a {member_kind} through non-object type "
                f"{object_type!r} in {context}"
            )
        ]
    return object_type, []


def _check_statement_names(
    statements: list,
    scopes: list[dict],
    global_names: set,
    function_names: set[str],
    class_names: set[str],
    context: str,
    symbols: dict,
    current_class: str | None,
    return_type: str,
) -> list[SemanticDiagnostic]:
    """Read one block and check declarations, types, and uses in source order.

    The parser supplies `statements`; the scope and symbol-name sets come from
    the caller. The returned diagnostics go back to `check_local_names`.
    """
    errors = []

    for statement in statements:
        statement_kind = statement[0]

        if statement_kind == "var_def":
            data_type, names = statement[1], statement[2]
            errors.extend(_check_type_name(data_type, class_names, context))
            for name in names:
                if name in scopes[-1]:
                    errors.append(name_error(f"duplicate variable {name!r} in {context}"))
                elif name in global_names:
                    errors.append(
                        name_error(
                            f"variable {name!r} in {context} "
                            "conflicts with a function or class name"
                        )
                    )
                scopes[-1][name] = data_type

        elif statement_kind == "assign":
            variable_name, value = statement[1], statement[2]
            variable_type = find_variable_type(variable_name, scopes)
            if variable_type is None:
                errors.append(
                    name_error(
                        f"variable {variable_name!r} is not defined in {context}"
                    )
                )
            errors.extend(
                check_expression_names(
                    value, scopes, function_names, class_names, context,
                    symbols, current_class,
                )
            )
            errors.extend(
                _check_assignment_type(
                    value,
                    variable_type,
                    f"variable {variable_name!r}",
                    scopes,
                    symbols,
                    current_class,
                )
            )

        elif statement_kind == "field_assign":
            object_expression, field_name, value = (
                statement[1], statement[2], statement[3]
            )
            errors.extend(
                check_expression_names(
                    ("field_access", object_expression, field_name),
                    scopes,
                    function_names,
                    class_names,
                    context,
                    symbols,
                    current_class,
                )
            )
            field_type = get_expression_type(
                ("field_access", object_expression, field_name),
                scopes,
                symbols,
                current_class,
            )
            errors.extend(
                _check_assignment_type(
                    value,
                    field_type,
                    f"field {field_name!r}",
                    scopes,
                    symbols,
                    current_class,
                )
            )
            errors.extend(
                check_expression_names(
                    value, scopes, function_names, class_names, context,
                    symbols, current_class,
                )
            )

        elif statement_kind == "if_else":
            condition, then_body, else_body = statement[1], statement[2], statement[3]
            errors.extend(
                check_expression_names(
                    condition, scopes, function_names, class_names, context,
                    symbols, current_class,
                )
            )
            errors.extend(
                _check_condition_type(
                    condition, scopes, symbols, context, current_class
                )
            )
            errors.extend(
                _check_statement_names(
                    then_body,
                    scopes + [{}],
                    global_names,
                    function_names,
                    class_names,
                    context,
                    symbols,
                    current_class,
                    return_type,
                )
            )
            errors.extend(
                _check_statement_names(
                    else_body,
                    scopes + [{}],
                    global_names,
                    function_names,
                    class_names,
                    context,
                    symbols,
                    current_class,
                    return_type,
                )
            )

        elif statement_kind == "while":
            condition, body = statement[1], statement[2]
            errors.extend(
                check_expression_names(
                    condition, scopes, function_names, class_names, context,
                    symbols, current_class,
                )
            )
            errors.extend(
                _check_condition_type(
                    condition, scopes, symbols, context, current_class
                )
            )
            errors.extend(
                _check_statement_names(
                    body,
                    scopes + [{}],
                    global_names,
                    function_names,
                    class_names,
                    context,
                    symbols,
                    current_class,
                    return_type,
                )
            )

        elif statement_kind == "block":
            errors.extend(
                _check_statement_names(
                    statement[1],
                    scopes + [{}],
                    global_names,
                    function_names,
                    class_names,
                    context,
                    symbols,
                    current_class,
                    return_type,
                )
            )

        elif statement_kind == "return":
            value = statement[1]
            if value is not None:
                errors.extend(
                    check_expression_names(
                        value, scopes, function_names, class_names, context,
                        symbols, current_class,
                    )
                )
            errors.extend(
                _check_return_type(
                    return_type,
                    value,
                    context,
                    scopes,
                    symbols,
                    current_class,
                )
            )

        elif statement_kind == "function_call":
            errors.extend(
                check_expression_names(
                    ("function_call_expr", statement[1], statement[2]),
                    scopes,
                    function_names,
                    class_names,
                    context,
                    symbols,
                    current_class,
                )
            )

        elif statement_kind == "method_call":
            errors.extend(
                check_expression_names(
                    ("method_call_expr", statement[1], statement[2], statement[3]),
                    scopes,
                    function_names,
                    class_names,
                    context,
                    symbols,
                    current_class,
                )
            )

        else:
            raise ValueError(f"unsupported statement kind: {statement_kind!r}")

    return errors


def _check_callable_names(
    parameters: list,
    body: list,
    global_names: set,
    function_names: set[str],
    class_names: set[str],
    return_type: str,
    context: str,
    symbols: dict,
    current_class: str | None,
) -> list[SemanticDiagnostic]:
    """Read one signature/body and check its names and declared types."""
    errors = []
    parameter_scope = {}
    errors.extend(_check_type_name(return_type, class_names, context, allow_void=True))

    for parameter in parameters:
        name, data_type = parameter[2], parameter[1]
        errors.extend(_check_type_name(data_type, class_names, context))
        if name in parameter_scope:
            errors.append(name_error(f"duplicate variable {name!r} in {context}"))
        elif name in global_names:
            errors.append(
                name_error(
                    f"variable {name!r} in {context} "
                    "conflicts with a function or class name"
                )
            )
        parameter_scope[name] = data_type

    errors.extend(
        _check_statement_names(
            body,
            [parameter_scope],
            global_names,
            function_names,
            class_names,
            context,
            symbols,
            current_class,
            return_type,
        )
    )
    return errors


def check_local_names(symbols: dict) -> list[SemanticDiagnostic]:
    """Check declared types and variable/function names in all callables.

    `symbols` comes from the global and class-member collectors. Each body is
    read in source order, so a variable is visible only after its declaration.
    The result is the list of diagnostics for the later compiler driver.
    """
    errors = []
    function_names = set(symbols["functions"]) | BUILTIN_FUNCTION_NAMES
    class_names = set(symbols["classes"])
    global_names = (
        set(symbols["functions"])
        | set(symbols["classes"])
        | BUILTIN_FUNCTION_NAMES
    )

    for function_name, function_info in symbols["functions"].items():
        context = f"function {function_name!r}"
        errors.extend(
            _check_callable_names(
                function_info["parameters"],
                function_info["body"],
                global_names,
                function_names,
                class_names,
                function_info["return_type"],
                context,
                symbols,
                None,
            )
        )

    for class_name, class_info in symbols["classes"].items():
        for method_name, method_info in class_info["methods"].items():
            context = f"method {class_name}.{method_name}"
            errors.extend(
                _check_callable_names(
                    method_info["parameters"],
                    method_info["body"],
                    global_names,
                    function_names,
                    class_names,
                    method_info["return_type"],
                    context,
                    symbols,
                    class_name,
                )
            )

        for field_name, data_type in class_info["fields"].items():
            context = f"field {field_name!r} in class {class_name!r}"
            errors.extend(_check_type_name(data_type, class_names, context))

    return errors


def analyze_semantics(program: tuple) -> tuple[dict, list[SemanticDiagnostic]]:
    """Run every semantic check for the parsed program and return its symbols.

    The parser supplies `program`. The symbol table passes from global
    definitions to class members and then to the body checks; all diagnostics
    are returned together for the compiler driver.
    """
    symbols, errors = collect_global_symbols(program)

    symbols, member_errors = collect_class_members(symbols)
    errors.extend(member_errors)

    errors.extend(check_main_function(symbols))
    errors.extend(check_parent_classes(symbols))
    errors.extend(check_inheritance_cycles(symbols))
    errors.extend(check_inherited_members(symbols))
    errors.extend(check_local_names(symbols))

    return symbols, errors
