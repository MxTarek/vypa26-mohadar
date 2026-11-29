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
