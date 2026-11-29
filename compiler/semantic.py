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
