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
    """
    symbols = {"functions": {}, "classes": {}}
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
    """Report classes whose named parent is not defined in the class table."""
    errors = []
    classes = symbols["classes"]

    for class_name, class_info in classes.items():
        parent_name = class_info["parent"]
        if parent_name != "Object" and parent_name not in classes:
            errors.append(
                name_error(
                    f"class {class_name!r} extends unknown class {parent_name!r}"
                )
            )

    return errors


def check_inheritance_cycles(symbols: dict) -> list[SemanticDiagnostic]:
    """Report parent links that eventually lead back to the starting class."""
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
