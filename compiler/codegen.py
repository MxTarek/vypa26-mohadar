"""Translate a checked VYPlanguage program into VYPcode 1.0.

Target rules come from the VYPa26 specification: the VYPcode machine in
chapter 6 and the statement, expression, and class rules in chapter 4.
Register allocation follows the code-generation lecture (VYPa08):

1. Lower the program to three-address instructions.
2. Split those instructions into basic blocks. A leader is the first
   instruction, the target of a jump, or the instruction after a jump.
3. Fill each block's next-use table by scanning backward. Programmer
   variables start live; temporaries start dead.
4. Generate VYPcode with GetReg and GenCode. A value that is already in
   a register and is not used again stays in that register. At the end of
   a block every live programmer variable is stored.
5. Fold an operation whose operands are both integer constants.

``$FP`` (register ``$7``) is the frame pointer. ``$6`` is scratch.
``$0`` through ``$5`` are the registers GetReg may assign.

```text
[$FP - n] ... [$FP - 1]   arguments, left to right (``this`` is first)
[$FP]                     return address written by CALL
[$FP + 1]                 saved frame pointer
[$FP + 2] ...             locals and temporaries
```

An object chunk stores the method table at word 0, the runtime class name
at word 1, and then instance variables, parents first. A method table entry
is a string chunk that holds the label ``CALL`` jumps to. ``super`` calls
the parent method by that label and does not consult the table.

Strings are chunks of character code points. Assignment and string
arguments copy the chunk. ``&&`` and ``||`` evaluate both sides; leaving
the right side unevaluated is the SHORTEVAL extension.
"""

from __future__ import annotations

from compiler.parser import parse
from compiler.semantic import (
    BUILTIN_FUNCTION_NAMES,
    analyze_semantics,
    get_expression_type,
)

REGISTER_COUNT = 6


class TranslationError(Exception):
    """A program could not be translated. ``code`` is the compiler exit status."""

    def __init__(self, message: str, code: int = 15):
        super().__init__(message)
        self.code = code


class BlockFacts:
    """Next-use facts for one three-address instruction.

    ``after_live`` is the set of names still needed after the instruction.
    ``before_next`` maps a name to the instruction index of its next use
    before this instruction runs, or None when it has no use in the block.
    """

    def __init__(self, after_live: set[str], before_next: dict[str, int | None]):
        self.after_live = after_live
        self.before_next = before_next


def compile_source(source: str) -> str:
    """Lex, parse, check, and translate one VYPlanguage program into VYPcode."""
    program = parse(source)
    symbols, errors = analyze_semantics(program)
    if errors:
        code, message = errors[0]
        raise TranslationError(message, code)
    return generate_code(program, symbols)


def generate_code(program: tuple, symbols: dict) -> str:
    """Return the VYPcode translation of a program that already passed checking."""
    if program[0] != "program":
        raise TranslationError("code generator expected a parsed program")
    if "main" not in symbols["functions"]:
        raise TranslationError("program must define void main(void)", 14)
    return CodeGenerator(symbols).generate()


def quote_string(raw: str) -> str:
    """Quote string text that is already in VYPlanguage source spelling."""
    return '"' + raw + '"'


def indexed_address(register: str, offset: int) -> str:
    """Format a stack operand such as ``[$FP-1]`` or ``[$SP+2]``."""
    if offset == 0:
        return f"[${register}]"
    if offset > 0:
        return f"[${register}+{offset}]"
    return f"[${register}{offset}]"


def fold_int(operator: str, left: int, right: int) -> int | None:
    """Fold one integer operation. Division by zero is left for the interpreter."""
    if operator == "+":
        result = left + right
    elif operator == "-":
        result = left - right
    elif operator == "*":
        result = left * right
    elif operator == "/":
        if right == 0:
            return None
        result = int(left / right)
    elif operator == "<":
        result = 1 if left < right else 0
    elif operator == ">":
        result = 1 if left > right else 0
    elif operator == "<=":
        result = 1 if left <= right else 0
    elif operator == ">=":
        result = 1 if left >= right else 0
    elif operator == "==":
        result = 1 if left == right else 0
    elif operator == "!=":
        result = 1 if left != right else 0
    elif operator == "&&":
        result = 1 if left and right else 0
    elif operator == "||":
        result = 1 if left or right else 0
    else:
        return None
    if result < -2**63 or result >= 2**63:
        return None
    return result


def operand_names(operand) -> list[str]:
    """Return the variable name held by an operand, if it has one."""
    if isinstance(operand, str):
        return [operand]
    return []


def instruction_defs_uses(quad: tuple) -> tuple[str | None, list[str]]:
    """Return the name defined by a three-address instruction and the names it uses."""
    kind = quad[0]
    if kind in ("mov", "copy", "int2str", "getsize"):
        return quad[1], operand_names(quad[2])
    if kind == "binop":
        return quad[2], operand_names(quad[3]) + operand_names(quad[4])
    if kind == "not":
        return quad[1], operand_names(quad[2])
    if kind in ("ifz", "writes", "writei"):
        return None, operand_names(quad[1])
    if kind == "ret":
        return None, operand_names(quad[1]) if quad[1] is not None else []
    if kind == "param":
        return None, operand_names(quad[1])
    if kind in ("call", "vcall", "reads", "readi", "new"):
        return quad[1], []
    if kind == "getword":
        return quad[1], operand_names(quad[2])
    if kind == "setword":
        return None, operand_names(quad[1]) + operand_names(quad[3])
    if kind == "concat":
        return quad[1], operand_names(quad[2]) + operand_names(quad[3])
    if kind == "substr":
        return quad[1], operand_names(quad[2]) + operand_names(quad[3]) + operand_names(quad[4])
    if kind == "cast":
        return quad[1], operand_names(quad[3])
    return None, []


def split_blocks(quads: list[tuple]) -> list[list[tuple]]:
    """Split three-address code into basic blocks using the lecture's leaders."""
    if not quads:
        return []
    leaders = {0}
    label_at = {}
    for index, quad in enumerate(quads):
        if quad[0] == "label":
            leaders.add(index)
            label_at[quad[1]] = index
        if quad[0] in ("goto", "ifz", "ret") and index + 1 < len(quads):
            leaders.add(index + 1)
    for quad in quads:
        if quad[0] == "goto":
            leaders.add(label_at[quad[1]])
        elif quad[0] == "ifz":
            leaders.add(label_at[quad[2]])
    ordered = sorted(leaders)
    blocks = []
    for position, start in enumerate(ordered):
        end = ordered[position + 1] if position + 1 < len(ordered) else len(quads)
        blocks.append(quads[start:end])
    return blocks


def next_use_table(
    block: list[tuple],
    names: set[str],
    programmer: set[str],
) -> list[BlockFacts]:
    """Fill one block's next-use table by scanning from its end toward its start."""
    live = {name: name in programmer for name in names}
    nxt = {name: None for name in names}
    facts = []
    for index in reversed(range(len(block))):
        after_live = {name for name, is_live in live.items() if is_live}
        dest, uses = instruction_defs_uses(block[index])
        if dest is not None:
            live[dest] = False
            nxt[dest] = None
        for use in uses:
            live[use] = True
            nxt[use] = index
        facts.append(BlockFacts(after_live, dict(nxt)))
    facts.reverse()
    return facts


def build_layouts(symbols: dict) -> tuple[dict, int]:
    """Lay out every class's fields and virtual method table.

    Word 0 is the method table and word 1 is the class-name string.
    Inherited fields come next, then the class's own fields. An override
    keeps the parent's method index; a new method takes the next index.
    """
    classes = symbols["classes"]
    field_cache: dict[str, list[tuple[str, str]]] = {}
    vmt_cache: dict[str, list[tuple[str, str]]] = {}

    def fields_of(class_name: str, visiting: set[str]) -> list[tuple[str, str]]:
        if class_name in field_cache:
            return field_cache[class_name]
        if class_name in visiting:
            raise TranslationError(f"inheritance cycle at {class_name}")
        visiting.add(class_name)
        info = classes[class_name]
        parent = info["parent"]
        collected = fields_of(parent, visiting) if parent else []
        collected = list(collected)
        collected.extend(info["fields"].items())
        visiting.remove(class_name)
        field_cache[class_name] = collected
        return collected

    def methods_of(class_name: str, visiting: set[str]) -> list[tuple[str, str]]:
        if class_name in vmt_cache:
            return vmt_cache[class_name]
        if class_name in visiting:
            raise TranslationError(f"inheritance cycle at {class_name}")
        visiting.add(class_name)
        info = classes[class_name]
        parent = info["parent"]
        entries = list(methods_of(parent, visiting)) if parent else []
        index = {name: position for position, (name, _owner) in enumerate(entries)}
        for method_name in info["methods"]:
            if method_name in index:
                entries[index[method_name]] = (method_name, class_name)
            else:
                index[method_name] = len(entries)
                entries.append((method_name, class_name))
        visiting.remove(class_name)
        vmt_cache[class_name] = entries
        return entries

    layouts = {}
    next_slot = 0
    for class_name in classes:
        field_entries = fields_of(class_name, set())
        field_map = {}
        for position, (field_name, field_type) in enumerate(field_entries):
            field_map[field_name] = {"type": field_type, "offset": position + 2}
        method_entries = methods_of(class_name, set())
        method_map = {
            method_name: {"index": position, "owner": owner}
            for position, (method_name, owner) in enumerate(method_entries)
        }
        layouts[class_name] = {
            "fields": field_map,
            "methods": method_map,
            "vmt": method_entries,
            "vmt_slot": next_slot,
            "name_slot": next_slot + 1,
            "object_size": 2 + len(field_entries),
        }
        next_slot += 2
    return layouts, next_slot


class Lowerer:
    """Lower one function or method body to three-address instructions."""

    def __init__(self, symbols: dict, layouts: dict, current_class: str | None, prefix: str):
        self.symbols = symbols
        self.layouts = layouts
        self.current_class = current_class
        self.prefix = prefix
        self.quads: list[tuple] = []
        self.offset_of: dict[str, int] = {}
        self.type_of: dict[str, str] = {}
        self.kind_of: dict[str, str] = {}
        self.locals_to_init: list[str] = []
        self.scopes: list[dict] = []
        self.type_scopes: list[dict] = []
        self._ids = 0
        self.local_count = 0
        self._labels = 0

    def lower(self, parameters: list, body: list) -> None:
        self.scopes = [{}]
        self.type_scopes = [{}]
        count = len(parameters)
        for index, parameter in enumerate(parameters):
            _kind, data_type, source_name = parameter
            symbol = self._add(data_type, "param", -count + index)
            self.scopes[-1][source_name] = symbol
            self.type_scopes[-1][source_name] = data_type
        self._statements(body)

    def programmer_names(self) -> set[str]:
        return {name for name, kind in self.kind_of.items() if kind == "user"}

    def _add(self, data_type: str, kind: str, offset: int | None = None) -> str:
        name = f"v{self._ids}"
        self._ids += 1
        if kind != "param":
            offset = 2 + self.local_count
            self.local_count += 1
        self.offset_of[name] = offset
        self.type_of[name] = data_type
        self.kind_of[name] = "user" if kind in ("user", "param") else "temp"
        if kind == "user":
            self.locals_to_init.append(name)
        return name

    def _label(self) -> str:
        name = f"{self.prefix}:b{self._labels}"
        self._labels += 1
        return name

    def _lookup(self, source_name: str) -> str:
        for scope in reversed(self.scopes):
            if source_name in scope:
                return scope[source_name]
        raise TranslationError(f"variable {source_name} was not allocated")

    def _operand_type(self, operand) -> str:
        if isinstance(operand, tuple):
            return "int" if operand[0] == "imm" else "string"
        return self.type_of[operand]

    def _statements(self, statements: list) -> None:
        for statement in statements:
            kind = statement[0]
            if kind == "var_def":
                self._var_def(statement[1], statement[2])
            elif kind == "assign":
                self._assign(statement[1], statement[2])
            elif kind == "field_assign":
                self._field_assign(statement[1], statement[2], statement[3])
            elif kind == "if_else":
                self._if(statement[1], statement[2], statement[3])
            elif kind == "while":
                self._while(statement[1], statement[2])
            elif kind == "return":
                value = None if statement[1] is None else self._expr(statement[1])
                self.quads.append(("ret", value))
            elif kind == "block":
                self.scopes.append({})
                self.type_scopes.append({})
                self._statements(statement[1])
                self.scopes.pop()
                self.type_scopes.pop()
            elif kind == "function_call":
                self._function_call(statement[1], statement[2], False)
            elif kind == "method_call":
                self._method_call(statement[1], statement[2], statement[3], False)
            else:
                raise TranslationError(f"unsupported statement {kind}")

    def _var_def(self, data_type: str, names: list[str]) -> None:
        for source_name in names:
            symbol = self._add(data_type, "user")
            self.scopes[-1][source_name] = symbol
            self.type_scopes[-1][source_name] = data_type

    def _assign(self, source_name: str, value: tuple) -> None:
        src = self._expr(value)
        dest = self._lookup(source_name)
        if self.type_of[dest] == "string":
            self.quads.append(("copy", dest, src))
        else:
            self.quads.append(("mov", dest, src))

    def _field_assign(self, object_expr: tuple, field_name: str, value: tuple) -> None:
        field = self._field(object_expr, field_name)
        obj = self._expr(object_expr)
        src = self._expr(value)
        if field["type"] == "string":
            copied = self._add("string", "temp")
            self.quads.append(("copy", copied, src))
            src = copied
        self.quads.append(("setword", obj, field["offset"], src))

    def _if(self, condition: tuple, then_body: list, else_body: list) -> None:
        cond = self._as_name(self._expr(condition), "int")
        else_label = self._label()
        end_label = self._label()
        self.quads.append(("ifz", cond, else_label))
        self._nested(then_body)
        self.quads.append(("goto", end_label))
        self.quads.append(("label", else_label))
        self._nested(else_body)
        self.quads.append(("label", end_label))

    def _while(self, condition: tuple, body: list) -> None:
        start_label = self._label()
        end_label = self._label()
        self.quads.append(("label", start_label))
        cond = self._as_name(self._expr(condition), "int")
        self.quads.append(("ifz", cond, end_label))
        self._nested(body)
        self.quads.append(("goto", start_label))
        self.quads.append(("label", end_label))

    def _nested(self, statements: list) -> None:
        self.scopes.append({})
        self.type_scopes.append({})
        self._statements(statements)
        self.scopes.pop()
        self.type_scopes.pop()

    def _as_name(self, operand, data_type: str) -> str:
        if isinstance(operand, str):
            return operand
        name = self._add(data_type, "temp")
        self.quads.append(("mov", name, operand))
        return name

    def _expr(self, expression: tuple):
        kind = expression[0]
        if kind == "int_lit":
            return ("imm", int(expression[1]))
        if kind == "str_lit":
            # A literal is a real chunk, so it gets a name before any later
            # instruction. That keeps the scratch register out of the literal.
            dest = self._add("string", "temp")
            self.quads.append(("mov", dest, ("str", expression[1])))
            return dest
        if kind == "var":
            return self._lookup(expression[1])
        if kind in ("this", "super"):
            return self._lookup("this")
        if kind == "new":
            dest = self._add(expression[1], "temp")
            self.quads.append(("new", dest, expression[1]))
            return dest
        if kind == "unary":
            src = self._expr(expression[2])
            if isinstance(src, tuple) and src[0] == "imm":
                return ("imm", 0 if src[1] else 1)
            dest = self._add("int", "temp")
            self.quads.append(("not", dest, src))
            return dest
        if kind == "binary":
            return self._binary(expression)
        if kind == "cast":
            return self._cast(expression[1], expression[2])
        if kind == "field_access":
            field = self._field(expression[1], expression[2])
            obj = self._expr(expression[1])
            dest = self._add(field["type"], "temp")
            self.quads.append(("getword", dest, obj, field["offset"]))
            return dest
        if kind == "function_call_expr":
            return self._function_call(expression[1], expression[2], True)
        if kind == "method_call_expr":
            return self._method_call(expression[1], expression[2], expression[3], True)
        raise TranslationError(f"unsupported expression {kind}")

    def _binary(self, expression: tuple):
        operator, left_expr, right_expr = expression[1], expression[2], expression[3]
        left = self._expr(left_expr)
        right = self._expr(right_expr)
        left_type = self._operand_type(left)
        if operator == "+" and left_type == "string":
            dest = self._add("string", "temp")
            self.quads.append(("concat", dest, left, right))
            return dest
        if (
            isinstance(left, tuple)
            and left[0] == "imm"
            and isinstance(right, tuple)
            and right[0] == "imm"
        ):
            folded = fold_int(operator, left[1], right[1])
            if folded is not None:
                return ("imm", folded)
        dest = self._add("int", "temp")
        if left_type == "string":
            value_kind = "string"
        elif left_type == "int":
            value_kind = "int"
        else:
            value_kind = "object"
        self.quads.append(("binop", operator, dest, left, right, value_kind))
        return dest

    def _cast(self, target_type: str, operand: tuple):
        src = self._expr(operand)
        if target_type == "string":
            dest = self._add("string", "temp")
            self.quads.append(("int2str", dest, src))
            return dest
        dest = self._add(target_type, "temp")
        self.quads.append(("cast", dest, target_type, src))
        return dest

    def _field(self, object_expr: tuple, field_name: str) -> dict:
        object_type = get_expression_type(
            object_expr, self.type_scopes, self.symbols, self.current_class
        )
        fields = self.layouts[object_type]["fields"]
        if field_name not in fields:
            raise TranslationError(f"field {field_name} was not laid out for {object_type}")
        return fields[field_name]

    def _function_call(self, name: str, arguments: list, as_value: bool):
        if name in BUILTIN_FUNCTION_NAMES:
            return self._builtin(name, arguments, as_value)
        function = self.symbols["functions"][name]
        values = [self._expr(argument) for argument in arguments]
        parameter_types = [parameter[1] for parameter in function["parameters"]]
        for value, parameter_type in zip(values, parameter_types):
            self.quads.append(("param", value, parameter_type))
        dest = None
        if as_value and function["return_type"] != "void":
            dest = self._add(function["return_type"], "temp")
        self.quads.append(("call", dest, f"fn:{name}", len(values)))
        return dest

    def _method_call(self, receiver_expr: tuple, method_name: str, arguments: list, as_value: bool):
        receiver_type = get_expression_type(
            receiver_expr, self.type_scopes, self.symbols, self.current_class
        )
        method_info = self.layouts[receiver_type]["methods"][method_name]
        owner = method_info["owner"]
        method = self.symbols["classes"][owner]["methods"][method_name]
        receiver = self._expr(receiver_expr)
        values = [self._expr(argument) for argument in arguments]
        parameter_types = [parameter[1] for parameter in method["parameters"]]
        return_type = method["return_type"]
        dest = None
        if as_value and return_type != "void":
            dest = self._add(return_type, "temp")
        self.quads.append(("param", receiver, receiver_type))
        for value, parameter_type in zip(values, parameter_types):
            self.quads.append(("param", value, parameter_type))
        slots = 1 + len(values)
        if receiver_expr[0] == "super":
            self.quads.append(("call", dest, f"method:{owner}:{method_name}", slots))
        else:
            self.quads.append(("vcall", dest, method_info["index"], slots))
        return dest

    def _builtin(self, name: str, arguments: list, as_value: bool):
        if name == "print":
            for argument in arguments:
                value = self._expr(argument)
                kind = "writes" if self._operand_type(value) == "string" else "writei"
                self.quads.append((kind, value))
            return None
        if name == "readInt":
            dest = self._add("int", "temp")
            self.quads.append(("readi", dest))
            return dest
        if name == "readString":
            dest = self._add("string", "temp")
            self.quads.append(("reads", dest))
            return dest
        if name == "length":
            src = self._expr(arguments[0])
            dest = self._add("int", "temp")
            self.quads.append(("getsize", dest, src))
            return dest
        if name == "subStr":
            src = self._expr(arguments[0])
            start = self._expr(arguments[1])
            count = self._expr(arguments[2])
            dest = self._add("string", "temp")
            self.quads.append(("substr", dest, src, start, count))
            return dest
        raise TranslationError(f"unknown built-in function {name}")


class RegisterAllocator:
    """Generate VYPcode for one function using GetReg and an address table.

    The register association table (``rat``) says which name occupies each of
    ``$0``..``$5``. The address table (``at``) says whether a name's current
    value is in a register, in its frame slot, or nowhere yet.
    """

    def __init__(self, generator: CodeGenerator, lowered: Lowerer, epilogue: str):
        self.gen = generator
        self.offset = lowered.offset_of
        self.programmer = lowered.programmer_names()
        self.epilogue = epilogue
        self.rat: list[str | None] = [None] * REGISTER_COUNT
        self.at: dict[str, tuple] = {}
        self.view = BlockFacts(set(), {})

    def emit_block(self, block: list[tuple], facts: list[BlockFacts]) -> None:
        self._begin_block()
        terminators = {"goto", "ifz", "ret"}
        for index, quad in enumerate(block):
            self.view = facts[index]
            if quad[0] in terminators:
                self._store_live_variables()
            self._quad(quad)
        if not block or block[-1][0] not in terminators:
            self._store_live_variables()

    def _begin_block(self) -> None:
        self.rat = [None] * REGISTER_COUNT
        self.at = {}
        for name, offset in self.offset.items():
            if name in self.programmer:
                self.at[name] = ("mem", offset)
            else:
                self.at[name] = ("nowhere",)

    def _store_live_variables(self) -> None:
        """Store programmer variables kept in registers. Temporaries die here."""
        for reg, name in enumerate(self.rat):
            if name is not None and name in self.programmer:
                self.gen.emit(f"SET {indexed_address('FP', self.offset[name])}, ${reg}")

    def _quad(self, quad: tuple) -> None:
        kind = quad[0]
        if kind == "mov":
            self._mov(quad[1], quad[2])
        elif kind == "binop":
            self._binop(quad[1], quad[2], quad[3], quad[4], quad[5])
        elif kind == "not":
            self._unary(quad[1], quad[2], "NOT")
        elif kind == "int2str":
            self._unary(quad[1], quad[2], "INT2STRING")
        elif kind == "getsize":
            self._unary(quad[1], quad[2], "GETSIZE")
        elif kind == "getword":
            self._getword(quad[1], quad[2], quad[3])
        elif kind == "setword":
            self._setword(quad[1], quad[2], quad[3])
        elif kind == "copy":
            self._copy(quad[1], quad[2])
        elif kind == "concat":
            self._concat(quad[1], quad[2], quad[3])
        elif kind == "substr":
            self._substr(quad[1], quad[2], quad[3], quad[4])
        elif kind == "new":
            self._new(quad[1], quad[2])
        elif kind == "cast":
            self._cast(quad[1], quad[2], quad[3])
        elif kind == "param":
            self._param(quad[1], quad[2])
        elif kind == "call":
            self._call(quad[1], quad[2], quad[3], None)
        elif kind == "vcall":
            self._call(quad[1], None, quad[3], quad[2])
        elif kind == "writei":
            self.gen.emit(f"WRITEI {self._operand(quad[1])}")
        elif kind == "writes":
            self.gen.emit(f"WRITES {self._operand(quad[1])}")
        elif kind == "readi":
            self._read(quad[1], "READI")
        elif kind == "reads":
            self._read(quad[1], "READS")
        elif kind == "ifz":
            self.gen.emit(f"JUMPZ {quad[2]}, {self._operand(quad[1])}")
        elif kind == "goto":
            self.gen.emit(f"JUMP {quad[1]}")
        elif kind == "label":
            self.gen.emit(f"LABEL {quad[1]}")
        elif kind == "ret":
            self._return(quad[1])
        else:
            raise TranslationError(f"unsupported instruction {kind}")

    def _mov(self, dest: str, src) -> None:
        if not isinstance(src, str):
            reg = self._alloc_reg()
            self._set_literal(reg, src)
            self._assign(dest, reg)
            return
        reg = self._get_reg(src)
        if self._holding(src) != reg:
            self._load(reg, src)
        self._assign(dest, reg)
        self._free_if_dead(src, reg)

    def _binop(self, operator: str, dest: str, left, right, value_kind: str) -> None:
        if isinstance(left, str):
            reg = self._get_reg(left)
            if self._holding(left) != reg:
                self._load(reg, left)
        else:
            reg = self._alloc_reg()
            self._set_literal(reg, left)
        right_text = self._operand(right)
        self._operate(operator, reg, right_text, value_kind)
        self._assign(dest, reg)
        self._free_if_dead(left, reg)
        self._free_if_dead(right, reg)

    def _operate(self, operator: str, reg: int, right: str, value_kind: str) -> None:
        integer_ops = {"+": "ADDI", "-": "SUBI", "*": "MULI", "/": "DIVI"}
        if operator == "&&":
            opcode, negate = "AND", False
        elif operator == "||":
            opcode, negate = "OR", False
        elif operator in integer_ops:
            opcode, negate = integer_ops[operator], False
        elif operator == "<":
            opcode, negate = ("LTS" if value_kind == "string" else "LTI"), False
        elif operator == ">":
            opcode, negate = ("GTS" if value_kind == "string" else "GTI"), False
        elif operator == "==":
            opcode, negate = ("EQS" if value_kind == "string" else "EQI"), False
        elif operator == "!=":
            opcode, negate = ("EQS" if value_kind == "string" else "EQI"), True
        elif operator == "<=":
            opcode, negate = ("GTS" if value_kind == "string" else "GTI"), True
        else:
            opcode, negate = ("LTS" if value_kind == "string" else "LTI"), True
        self.gen.emit(f"{opcode} $6, ${reg}, {right}")
        if negate:
            self.gen.emit(f"NOT ${reg}, $6")
        else:
            self.gen.emit(f"SET ${reg}, $6")

    def _unary(self, dest: str, src, opcode: str) -> None:
        reg = self._get_reg(src) if isinstance(src, str) else self._alloc_reg()
        if isinstance(src, str):
            if self._holding(src) != reg:
                self._load(reg, src)
        else:
            self._set_literal(reg, src)
        self.gen.emit(f"{opcode} $6, ${reg}")
        self.gen.emit(f"SET ${reg}, $6")
        self._assign(dest, reg)
        self._free_if_dead(src, reg)

    def _getword(self, dest: str, obj, index: int) -> None:
        reg = self._get_reg(obj)
        if self._holding(obj) != reg:
            self._load(reg, obj)
        self.gen.emit(f"GETWORD $6, ${reg}, {index}")
        self.gen.emit(f"SET ${reg}, $6")
        self._assign(dest, reg)
        self._free_if_dead(obj, reg)

    def _setword(self, obj: str, index: int, value) -> None:
        reg = self._ensure(obj)
        self.gen.emit(f"SETWORD ${reg}, {index}, {self._operand(value)}")
        self._free_if_dead(obj, reg)
        self._free_if_dead(value, reg)

    def _read(self, dest: str, opcode: str) -> None:
        reg = self._alloc_reg()
        self.gen.emit(f"{opcode} ${reg}")
        self._assign(dest, reg)

    def _param(self, src, formal_type: str) -> None:
        if formal_type == "string":
            self._save_all()
            self._materialize(0, src)
            self.gen.emit("COPY $1, $0")
            self.gen.emit("SET [$SP], $1")
            self.gen.emit("ADDI $SP, $SP, 1")
            return
        if isinstance(src, tuple) and src[0] == "imm":
            self.gen.emit(f"SET [$SP], {src[1]}")
        elif isinstance(src, tuple):
            self.gen.emit(f"SET $6, {quote_string(src[1])}")
            self.gen.emit("SET [$SP], $6")
        else:
            held = self._holding(src)
            if held is None:
                self.gen.emit(f"SET $6, {indexed_address('FP', self.offset[src])}")
                self.gen.emit("SET [$SP], $6")
            else:
                self.gen.emit(f"SET [$SP], ${held}")
        self.gen.emit("ADDI $SP, $SP, 1")

    def _call(self, dest: str | None, label: str | None, slots: int, method_index: int | None) -> None:
        self._save_all()
        if method_index is None:
            self.gen.emit(f"CALL [$SP], {label}")
        else:
            self.gen.emit(f"SET $1, {indexed_address('SP', -slots)}")
            self.gen.emit("GETWORD $1, $1, 0")
            self.gen.emit(f"GETWORD $1, $1, {method_index}")
            self.gen.emit("CALL [$SP], $1")
        if slots:
            self.gen.emit(f"SUBI $SP, $SP, {slots}")
        if dest is not None:
            self.rat[0] = dest
            self.at[dest] = ("reg", 0)

    def _return(self, src) -> None:
        if src is None:
            self.gen.emit(f"JUMP {self.epilogue}")
            return
        if isinstance(src, tuple):
            self._set_literal(0, src)
        else:
            held = self._holding(src)
            if held is None:
                self.gen.emit(f"SET $0, {indexed_address('FP', self.offset[src])}")
            elif held != 0:
                self.gen.emit(f"SET $0, ${held}")
        self.gen.emit(f"JUMP {self.epilogue}")

    def _copy(self, dest: str, src) -> None:
        self._save_all()
        self._materialize(0, src)
        self.gen.emit("COPY $1, $0")
        self.rat[1] = dest
        self.at[dest] = ("reg", 1)

    def _concat(self, dest: str, left, right) -> None:
        self._save_all()
        self._materialize(1, left)
        self._materialize(0, right)
        self._concat_chunks()
        self.rat[0] = dest
        self.at[dest] = ("reg", 0)

    def _concat_chunks(self) -> None:
        """Append the string in ``$0`` to the string in ``$1``. Result stays in ``$0``."""
        copy_left = self.gen.new_label()
        done_left = self.gen.new_label()
        copy_right = self.gen.new_label()
        done = self.gen.new_label()
        self.gen.emit("SET $2, $0")
        self.gen.emit("GETSIZE $3, $1")
        self.gen.emit("GETSIZE $4, $2")
        self.gen.emit("ADDI $0, $3, $4")
        self.gen.emit("CREATE $0, $0")
        self.gen.emit("SET $5, 0")
        self.gen.emit(f"LABEL {copy_left}")
        self.gen.emit("EQI $6, $5, $3")
        self.gen.emit(f"JUMPNZ {done_left}, $6")
        self.gen.emit("GETWORD $6, $1, $5")
        self.gen.emit("SETWORD $0, $5, $6")
        self.gen.emit("ADDI $5, $5, 1")
        self.gen.emit(f"JUMP {copy_left}")
        self.gen.emit(f"LABEL {done_left}")
        self.gen.emit("SET $5, 0")
        self.gen.emit(f"LABEL {copy_right}")
        self.gen.emit("EQI $6, $5, $4")
        self.gen.emit(f"JUMPNZ {done}, $6")
        self.gen.emit("GETWORD $6, $2, $5")
        self.gen.emit("ADDI $5, $5, $3")
        self.gen.emit("SETWORD $0, $5, $6")
        self.gen.emit("SUBI $5, $5, $3")
        self.gen.emit("ADDI $5, $5, 1")
        self.gen.emit(f"JUMP {copy_right}")
        self.gen.emit(f"LABEL {done}")

    def _substr(self, dest: str, src, start, count) -> None:
        """Implement ``subStr`` with the bounds rules from section 4.8."""
        self._save_all()
        self._materialize(0, src)
        self.gen.emit("SET [$SP], $0")
        self.gen.emit("ADDI $SP, $SP, 1")
        self._materialize(0, start)
        self.gen.emit("SET [$SP], $0")
        self.gen.emit("ADDI $SP, $SP, 1")
        self._materialize(0, count)
        empty = self.gen.new_label()
        keep = self.gen.new_label()
        loop = self.gen.new_label()
        done = self.gen.new_label()
        end = self.gen.new_label()
        self.gen.emit("SET $1, [$SP-1]")
        self.gen.emit("SET $2, [$SP-2]")
        self.gen.emit("GETSIZE $3, $2")
        self.gen.emit("LTI $4, $1, 0")
        self.gen.emit(f"JUMPNZ {empty}, $4")
        self.gen.emit("GTI $4, $1, $3")
        self.gen.emit(f"JUMPNZ {empty}, $4")
        self.gen.emit("LTI $4, $0, 0")
        self.gen.emit(f"JUMPNZ {empty}, $4")
        self.gen.emit("SUBI $4, $3, $1")
        self.gen.emit("GTI $5, $0, $4")
        self.gen.emit(f"JUMPZ {keep}, $5")
        self.gen.emit("SET $0, $4")
        self.gen.emit(f"LABEL {keep}")
        self.gen.emit("CREATE $3, $0")
        self.gen.emit("SET $4, 0")
        self.gen.emit(f"LABEL {loop}")
        self.gen.emit("EQI $5, $4, $0")
        self.gen.emit(f"JUMPNZ {done}, $5")
        self.gen.emit("ADDI $5, $1, $4")
        self.gen.emit("GETWORD $6, $2, $5")
        self.gen.emit("SETWORD $3, $4, $6")
        self.gen.emit("ADDI $4, $4, 1")
        self.gen.emit(f"JUMP {loop}")
        self.gen.emit(f"LABEL {done}")
        self.gen.emit("SET $0, $3")
        self.gen.emit(f"JUMP {end}")
        self.gen.emit(f"LABEL {empty}")
        self.gen.emit('SET $0, ""')
        self.gen.emit(f"LABEL {end}")
        self.gen.emit("SUBI $SP, $SP, 2")
        self.rat[0] = dest
        self.at[dest] = ("reg", 0)

    def _new(self, dest: str, class_name: str) -> None:
        self._save_all()
        layout = self.gen.layouts[class_name]
        self.gen.emit(f"CREATE $0, {layout['object_size']}")
        self.gen.emit("SET [$SP], $0")
        self.gen.emit("ADDI $SP, $SP, 1")
        self.gen.emit(f"SET $1, [{layout['vmt_slot']}]")
        self.gen.emit("SET $2, [$SP-1]")
        self.gen.emit("SETWORD $2, 0, $1")
        self.gen.emit(f"SET $1, [{layout['name_slot']}]")
        self.gen.emit("SET $2, [$SP-1]")
        self.gen.emit("SETWORD $2, 1, $1")
        fields = sorted(layout["fields"].values(), key=lambda item: item["offset"])
        for field in fields:
            offset = field["offset"]
            self.gen.emit("SET $2, [$SP-1]")
            if field["type"] == "string":
                self.gen.emit('SET $1, ""')
                self.gen.emit(f"SETWORD $2, {offset}, $1")
            else:
                self.gen.emit(f"SETWORD $2, {offset}, 0")
        for ancestor in self.gen.class_chain(class_name):
            if not self.gen.defines_constructor(ancestor):
                continue
            self.gen.emit("SET $1, [$SP-1]")
            self.gen.emit("SET [$SP], $1")
            self.gen.emit("ADDI $SP, $SP, 1")
            self.gen.emit(f"CALL [$SP], method:{ancestor}:{ancestor}")
            self.gen.emit("SUBI $SP, $SP, 1")
        self.gen.emit("SET $0, [$SP-1]")
        self.gen.emit("SUBI $SP, $SP, 1")
        self.rat = [None] * REGISTER_COUNT
        self.rat[0] = dest
        self.at[dest] = ("reg", 0)

    def _cast(self, dest: str, target_type: str, src) -> None:
        """Reject an incompatible object with interpreter status 28."""
        self._save_all()
        self._materialize(0, src)
        self.gen.emit("SET [$SP], $0")
        self.gen.emit("ADDI $SP, $SP, 1")
        bad = self.gen.new_label()
        ok = self.gen.new_label()
        self.gen.emit("SET $1, [$SP-1]")
        self.gen.emit("EQI $2, $1, 0")
        self.gen.emit(f"JUMPNZ {bad}, $2")
        self.gen.emit("GETWORD $1, $1, 0")
        for class_name in self.gen.compatible_classes(target_type):
            skip = self.gen.new_label()
            slot = self.gen.layouts[class_name]["vmt_slot"]
            self.gen.emit(f"SET $2, [{slot}]")
            self.gen.emit("EQI $3, $1, $2")
            self.gen.emit(f"JUMPZ {skip}, $3")
            self.gen.emit(f"JUMP {ok}")
            self.gen.emit(f"LABEL {skip}")
        self.gen.emit(f"LABEL {bad}")
        self.gen.emit("GETWORD $0, 0, 0")
        self.gen.emit(f"LABEL {ok}")
        self.gen.emit("SET $0, [$SP-1]")
        self.gen.emit("SUBI $SP, $SP, 1")
        self.rat[0] = dest
        self.at[dest] = ("reg", 0)

    def _get_reg(self, name: str) -> int:
        """Choose a register for the left operand, as in the lecture's GetReg."""
        held = self._holding(name)
        if held is not None and name not in self.view.after_live:
            return held
        free = self._free_reg()
        if free is not None:
            return free
        victim = self._spill_candidate()
        self._spill(victim)
        return victim

    def _alloc_reg(self) -> int:
        free = self._free_reg()
        if free is not None:
            return free
        victim = self._spill_candidate()
        self._spill(victim)
        return victim

    def _free_reg(self) -> int | None:
        for reg in range(REGISTER_COUNT):
            if self.rat[reg] is None:
                return reg
        return None

    def _spill_candidate(self) -> int:
        """Pick the occupied register whose value is used furthest ahead."""
        chosen = 0
        chosen_key = None
        for reg in range(REGISTER_COUNT):
            name = self.rat[reg]
            if name is None:
                continue
            nxt = self.view.before_next.get(name)
            key = (1, 0, reg) if nxt is None else (0, nxt, reg)
            if chosen_key is None or key > chosen_key:
                chosen, chosen_key = reg, key
        return chosen

    def _spill(self, reg: int) -> None:
        name = self.rat[reg]
        self.gen.emit(f"SET {indexed_address('FP', self.offset[name])}, ${reg}")
        self.at[name] = ("mem", self.offset[name])
        self.rat[reg] = None

    def _save_all(self) -> None:
        for reg in range(REGISTER_COUNT):
            if self.rat[reg] is not None:
                self._spill(reg)

    def _assign(self, dest: str, reg: int) -> None:
        previous = self.rat[reg]
        if previous is not None and previous != dest and self.at.get(previous) == ("reg", reg):
            self.at[previous] = ("nowhere",)
        for index in range(REGISTER_COUNT):
            if index != reg and self.rat[index] == dest:
                self.rat[index] = None
        self.rat[reg] = dest
        self.at[dest] = ("reg", reg)

    def _free_if_dead(self, operand, except_reg: int) -> None:
        if not isinstance(operand, str) or operand in self.view.after_live:
            return
        held = self._holding(operand)
        if held is None or held == except_reg:
            return
        self.rat[held] = None
        if self.at.get(operand) == ("reg", held):
            self.at[operand] = ("nowhere",)

    def _ensure(self, name: str) -> int:
        held = self._holding(name)
        if held is not None:
            return held
        reg = self._alloc_reg()
        self._load(reg, name)
        self.rat[reg] = name
        self.at[name] = ("reg", reg)
        return reg

    def _holding(self, name: str) -> int | None:
        for reg, held in enumerate(self.rat):
            if held == name:
                return reg
        return None

    def _load(self, reg: int, name: str) -> None:
        held = self._holding(name)
        if held == reg:
            return
        if held is not None:
            self.gen.emit(f"SET ${reg}, ${held}")
            return
        if self.at.get(name, ("nowhere",))[0] == "nowhere":
            raise TranslationError(f"{name} has no value")
        self.gen.emit(f"SET ${reg}, {indexed_address('FP', self.offset[name])}")

    def _operand(self, operand) -> str:
        if isinstance(operand, tuple):
            if operand[0] == "imm":
                return str(operand[1])
            self.gen.emit(f"SET $6, {quote_string(operand[1])}")
            return "$6"
        held = self._holding(operand)
        if held is not None:
            return f"${held}"
        if self.at.get(operand, ("nowhere",))[0] == "nowhere":
            raise TranslationError(f"{operand} has no value")
        return indexed_address("FP", self.offset[operand])

    def _set_literal(self, reg: int, literal: tuple) -> None:
        if literal[0] == "imm":
            self.gen.emit(f"SET ${reg}, {literal[1]}")
        else:
            self.gen.emit(f"SET ${reg}, {quote_string(literal[1])}")

    def _materialize(self, reg: int, operand) -> None:
        if isinstance(operand, tuple):
            self._set_literal(reg, operand)
            return
        self.gen.emit(f"SET ${reg}, {indexed_address('FP', self.offset[operand])}")


class CodeGenerator:
    """Emit VYPcode for one symbol table produced by semantic analysis."""

    def __init__(self, symbols: dict):
        self.symbols = symbols
        self.layouts, self.global_slots = build_layouts(symbols)
        self.lines: list[str] = []
        self.label_counter = 0

    def generate(self) -> str:
        """Return the complete VYPcode text, including the required header."""
        self.lines = []
        self.label_counter = 0
        self.emit("# VYPcode: 1.0")
        self.emit("# Generated by: MohAdar")
        self.emit("ALIAS FP $7")
        self.emit("JUMP program:start")
        self._functions()
        self._methods()
        self._startup()
        return "\n".join(self.lines) + "\n"

    def emit(self, line: str) -> None:
        self.lines.append(line)

    def new_label(self) -> str:
        label = f"L{self.label_counter}"
        self.label_counter += 1
        return label

    def _functions(self) -> None:
        for name, function in self.symbols["functions"].items():
            self._callable(
                f"fn:{name}",
                function["parameters"],
                function["body"],
                function["return_type"],
                None,
            )

    def _methods(self) -> None:
        for class_name, info in self.symbols["classes"].items():
            for method_name, method in info["methods"].items():
                if class_name == "Object" and method_name == "toString":
                    self._object_to_string()
                elif class_name == "Object" and method_name == "getClass":
                    self._object_get_class()
                else:
                    parameters = [("param", class_name, "this"), *method["parameters"]]
                    self._callable(
                        f"method:{class_name}:{method_name}",
                        parameters,
                        method["body"],
                        method["return_type"],
                        class_name,
                    )

    def _callable(
        self,
        label: str,
        parameters: list,
        body: list,
        return_type: str,
        current_class: str | None,
    ) -> None:
        lowered = Lowerer(self.symbols, self.layouts, current_class, label)
        lowered.lower(parameters, body)
        epilogue = f"{label}:ret"
        self.emit(f"LABEL {label}")
        self.emit("SET [$SP+1], $FP")
        self.emit("SET $FP, $SP")
        self.emit(f"ADDI $SP, $FP, {2 + lowered.local_count}")
        for name in lowered.locals_to_init:
            offset = lowered.offset_of[name]
            if lowered.type_of[name] == "string":
                self.emit('SET $6, ""')
                self.emit(f"SET {indexed_address('FP', offset)}, $6")
            else:
                self.emit(f"SET {indexed_address('FP', offset)}, 0")
        allocator = RegisterAllocator(self, lowered, epilogue)
        names = set(lowered.offset_of)
        for block in split_blocks(lowered.quads):
            facts = next_use_table(block, names, lowered.programmer_names())
            allocator.emit_block(block, facts)
        if return_type == "string":
            self.emit('SET $0, ""')
        elif return_type != "void":
            self.emit("SET $0, 0")
        self.emit(f"LABEL {epilogue}")
        self.emit("SET $SP, $FP")
        self.emit("SET $FP, [$FP+1]")
        self.emit("RETURN [$SP]")

    def _object_to_string(self) -> None:
        """Object.toString returns the chunk id written as a decimal string."""
        self.emit("LABEL method:Object:toString")
        self.emit("SET [$SP+1], $FP")
        self.emit("SET $FP, $SP")
        self.emit("ADDI $SP, $FP, 2")
        self.emit("SET $1, [$FP-1]")
        self.emit("INT2STRING $0, $1")
        self.emit("SET $SP, $FP")
        self.emit("SET $FP, [$FP+1]")
        self.emit("RETURN [$SP]")

    def _object_get_class(self) -> None:
        """Object.getClass returns the runtime class name stored in the object."""
        self.emit("LABEL method:Object:getClass")
        self.emit("SET [$SP+1], $FP")
        self.emit("SET $FP, $SP")
        self.emit("ADDI $SP, $FP, 2")
        self.emit("SET $1, [$FP-1]")
        self.emit("GETWORD $0, $1, 1")
        self.emit("SET $SP, $FP")
        self.emit("SET $FP, [$FP+1]")
        self.emit("RETURN [$SP]")

    def _startup(self) -> None:
        """Build every class table, then call ``main``."""
        self.emit("LABEL program:start")
        self.emit("SET $FP, 0")
        self.emit("SET $SP, 0")
        if self.global_slots:
            self.emit(f"ADDI $SP, $SP, {self.global_slots}")
        for class_name, layout in self.layouts.items():
            self._class_table(class_name, layout)
        self.emit("CALL [$SP], fn:main")
        self.emit("LABEL program:end")

    def _class_table(self, class_name: str, layout: dict) -> None:
        entries = layout["vmt"]
        self.emit(f"CREATE $0, {len(entries)}")
        self.emit(f"SET [{layout['vmt_slot']}], $0")
        for index, (method_name, owner) in enumerate(entries):
            label = f"method:{owner}:{method_name}"
            self.emit(f"SET $1, {quote_string(label)}")
            self.emit(f"SET $0, [{layout['vmt_slot']}]")
            self.emit(f"SETWORD $0, {index}, $1")
        self.emit(f"SET $1, {quote_string(class_name)}")
        self.emit(f"SET [{layout['name_slot']}], $1")

    def class_chain(self, class_name: str) -> list[str]:
        """Return classes from Object down to ``class_name``."""
        chain = []
        seen = set()
        current = class_name
        while current and current not in seen:
            chain.append(current)
            seen.add(current)
            current = self.symbols["classes"][current]["parent"]
        chain.reverse()
        return chain

    def defines_constructor(self, class_name: str) -> bool:
        method = self.symbols["classes"][class_name]["methods"].get(class_name)
        if method is None:
            return False
        return method["return_type"] == "void" and method["parameters"] == []

    def compatible_classes(self, target_type: str) -> list[str]:
        """Return ``target_type`` and every class derived from it."""
        return [
            class_name
            for class_name in self.symbols["classes"]
            if self._is_subclass(class_name, target_type)
        ]

    def _is_subclass(self, class_name: str, expected: str) -> bool:
        seen = set()
        current = class_name
        classes = self.symbols["classes"]
        while current in classes and current not in seen:
            if current == expected:
                return True
            seen.add(current)
            current = classes[current]["parent"]
            if current is None:
                return False
        return False
