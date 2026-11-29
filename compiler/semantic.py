"""Small helpers for reporting VYPlanguage semantic errors."""

TYPE_ERROR_CODE = 13
NAME_ERROR_CODE = 14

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

        if name in table:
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


def _check_statement_scope(
    statements: list,
    scope_names: set,
    global_names: set,
    context: str,
) -> list[SemanticDiagnostic]:
    """Read one block's statements and return duplicate-name diagnostics.

    `scope_names` contains names already declared in this block. Each nested
    block gets a fresh set, which allows it to shadow names from the outer one.
    """
    errors = []

    for statement in statements:
        if statement[0] == "var_def":
            for variable_name in statement[2]:
                if variable_name in scope_names:
                    errors.append(
                        name_error(
                            f"duplicate variable {variable_name!r} in {context}"
                        )
                    )
                elif variable_name in global_names:
                    errors.append(
                        name_error(
                            f"variable {variable_name!r} in {context} "
                            "conflicts with a function or class name"
                        )
                    )
                scope_names.add(variable_name)

        elif statement[0] == "block":
            errors.extend(
                _check_statement_scope(statement[1], set(), global_names, context)
            )

        elif statement[0] == "if_else":
            errors.extend(
                _check_statement_scope(statement[2], set(), global_names, context)
            )
            errors.extend(
                _check_statement_scope(statement[3], set(), global_names, context)
            )

        elif statement[0] == "while":
            errors.extend(
                _check_statement_scope(statement[2], set(), global_names, context)
            )

    return errors


def _check_callable_scope(
    parameters: list,
    body: list,
    global_names: set,
    context: str,
) -> list[SemanticDiagnostic]:
    """Read one function/method signature and body, returning name diagnostics.

    Parameters and declarations in the function body share `scope_names`;
    nested blocks are checked separately by `_check_statement_scope`.
    """
    errors = []
    scope_names = set()

    for parameter in parameters:
        parameter_name = parameter[2]
        if parameter_name in scope_names:
            errors.append(
                name_error(f"duplicate variable {parameter_name!r} in {context}")
            )
        elif parameter_name in global_names:
            errors.append(
                name_error(
                    f"variable {parameter_name!r} in {context} "
                    "conflicts with a function or class name"
                )
            )
        scope_names.add(parameter_name)

    errors.extend(
        _check_statement_scope(body, scope_names, global_names, context)
    )
    return errors


def check_local_declarations(symbols: dict) -> list[SemanticDiagnostic]:
    """Check parameter/local names in every function and class method.

    `symbols` is the table from the global and class-member collectors. The
    result lists duplicate declarations and names that conflict with globals.
    """
    errors = []
    global_names = set(symbols["functions"]) | set(symbols["classes"])

    for function_name, function_info in symbols["functions"].items():
        context = f"function {function_name!r}"
        errors.extend(
            _check_callable_scope(
                function_info["parameters"],
                function_info["body"],
                global_names,
                context,
            )
        )

    for class_name, class_info in symbols["classes"].items():
        for method_name, method_info in class_info["methods"].items():
            context = f"method {class_name}.{method_name}"
            errors.extend(
                _check_callable_scope(
                    method_info["parameters"],
                    method_info["body"],
                    global_names,
                    context,
                )
            )

    return errors


def find_variable_type(name: str, scopes: list[dict]) -> str | None:
    """Find a variable's type, searching from the innermost scope outward.

    `scopes` is an outer-to-inner list of name-to-type dictionaries. The result
    is the nearest matching type, or None when no scope defines `name`.
    """
    for scope in reversed(scopes):
        if name in scope:
            return scope[name]
    return None


def check_expression_variables(
    expression: tuple,
    scopes: list[dict],
    context: str,
) -> list[SemanticDiagnostic]:
    """Find undefined local variables inside one parser expression tuple.

    `expression` comes from the parser tree and `scopes` holds visible local
    names. The result is a list of code/message pairs for missing variables.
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
        errors = check_expression_variables(expression[2], scopes, context)
        errors.extend(check_expression_variables(expression[3], scopes, context))
        return errors

    if expression_kind in ("unary", "cast"):
        return check_expression_variables(expression[-1], scopes, context)

    if expression_kind == "field_access":
        return check_expression_variables(expression[1], scopes, context)

    if expression_kind == "function_call_expr":
        errors = []
        for argument in expression[2]:
            errors.extend(check_expression_variables(argument, scopes, context))
        return errors

    if expression_kind == "method_call_expr":
        errors = check_expression_variables(expression[1], scopes, context)
        for argument in expression[3]:
            errors.extend(check_expression_variables(argument, scopes, context))
        return errors

    return []


def _check_statement_references(
    statements: list,
    scopes: list[dict],
    context: str,
) -> list[SemanticDiagnostic]:
    """Read statements in order and find local names used before definition."""
    errors = []

    for statement in statements:
        statement_kind = statement[0]

        if statement_kind == "var_def":
            data_type, names = statement[1], statement[2]
            for name in names:
                scopes[-1][name] = data_type

        elif statement_kind == "assign":
            variable_name, value = statement[1], statement[2]
            if find_variable_type(variable_name, scopes) is None:
                errors.append(
                    name_error(
                        f"variable {variable_name!r} is not defined in {context}"
                    )
                )
            errors.extend(check_expression_variables(value, scopes, context))

        elif statement_kind == "field_assign":
            object_expression, value = statement[1], statement[3]
            errors.extend(
                check_expression_variables(object_expression, scopes, context)
            )
            errors.extend(check_expression_variables(value, scopes, context))

        elif statement_kind == "if_else":
            condition, then_body, else_body = statement[1], statement[2], statement[3]
            errors.extend(check_expression_variables(condition, scopes, context))
            errors.extend(
                _check_statement_references(then_body, scopes + [{}], context)
            )
            errors.extend(
                _check_statement_references(else_body, scopes + [{}], context)
            )

        elif statement_kind == "while":
            condition, body = statement[1], statement[2]
            errors.extend(check_expression_variables(condition, scopes, context))
            errors.extend(_check_statement_references(body, scopes + [{}], context))

        elif statement_kind == "block":
            errors.extend(
                _check_statement_references(statement[1], scopes + [{}], context)
            )

        elif statement_kind == "return" and statement[1] is not None:
            errors.extend(check_expression_variables(statement[1], scopes, context))

        elif statement_kind == "function_call":
            for argument in statement[2]:
                errors.extend(check_expression_variables(argument, scopes, context))

        elif statement_kind == "method_call":
            errors.extend(check_expression_variables(statement[1], scopes, context))
            for argument in statement[3]:
                errors.extend(check_expression_variables(argument, scopes, context))

    return errors


def check_variable_references(symbols: dict) -> list[SemanticDiagnostic]:
    """Check variable uses in every function and method body.

    `symbols` comes from the global and class-member collectors. Each body is
    read in source order, so a variable is visible only after its declaration.
    """
    errors = []

    for function_name, function_info in symbols["functions"].items():
        parameter_scope = {
            parameter[2]: parameter[1]
            for parameter in function_info["parameters"]
        }
        context = f"function {function_name!r}"
        errors.extend(
            _check_statement_references(
                function_info["body"], [parameter_scope], context
            )
        )

    for class_name, class_info in symbols["classes"].items():
        for method_name, method_info in class_info["methods"].items():
            parameter_scope = {
                parameter[2]: parameter[1]
                for parameter in method_info["parameters"]
            }
            context = f"method {class_name}.{method_name}"
            errors.extend(
                _check_statement_references(
                    method_info["body"], [parameter_scope], context
                )
            )

    return errors
