# Semantic analyzer

This guide explains the ideas behind [`compiler/semantic.py`](../../semantic.py)
in plain language. It is meant to help readers follow the code and understand
its choices.

The language rules come from sections 3 and 4 of the
[VYPa26 project specification](../../../Project%20info/vypa26.pdf).

## The short version

The parser answers: **Does this program have the right shape?**

The semantic analyzer answers: **Do the names and types in this program make
sense?**

For example, the parser can recognize `count = "hello";` as a valid assignment
shape. The semantic analyzer knows that `count` is an `int` and reports that a
string cannot be assigned to it.

## Where the analyzer fits

```text
VYPlanguage source
        |
        v
Lexer: source characters become tokens
        |
        v
Parser: tokens become a tree of tuples
        |
        v
Semantic analyzer: names and types are checked
        |
        +----> symbol table for later compiler steps
        |
        +----> diagnostics for the compiler driver
```

The entry point is `analyze_semantics(program)`. It receives the parser's tree
and returns two things: the symbol table and a list of errors. Returning both is
useful because later steps need the symbols even after semantic checking.

## What happens, in order

```text
Parsed program
      |
      v
1. collect_global_symbols
   Record function and class names. Add built-in Object.
      |
      v
2. collect_class_members
   Put each class's fields and methods in lookup tables.
      |
      +--> check_main_function
      +--> check_parent_classes
      +--> check_inheritance_cycles
      +--> check_inherited_members
      +--> check_local_names
      |
      v
Return symbols and diagnostics
```

Global names are collected before function bodies are checked. This lets the
language support calls to functions and uses of classes that are defined later
in the source file.

`check_local_names` walks each function and method body in source order. When it
reaches a local variable definition, it adds that variable to the current scope.
An inner block gets a new scope, so it can hide an outer variable. Leaving the
block means the inner variable is no longer visible.

## Main functions in the analyzer

| Function | Input | What it does | Why it is separate |
|---|---|---|---|
| `analyze_semantics` | Parser tree | Runs the checks in a fixed order; returns symbols and errors. | Gives the compiler driver one clear entry point. |
| `collect_global_symbols` | Parser tree | Records functions and classes, and adds built-in `Object`. | Names must be known before bodies are checked. |
| `collect_class_members` | Global symbol table | Separates each class's fields and methods. | Makes member lookup direct. |
| `check_main_function` | Symbol table | Requires exactly `void main(void)`. | `main` has a special rule in the specification. |
| `check_parent_classes` | Class table | Finds parent names with no class definition. | A class cannot inherit from an unknown class. |
| `check_inheritance_cycles` | Class table | Follows parent links and reports loops. | A class cannot be its own ancestor. |
| `check_inherited_members` | Class table | Rejects inherited field redefinitions and mismatched overrides. | Inheritance has extra rules beyond name lookup. |
| `find_field_type` / `find_method` | Class name, member name, symbols | Search the class and then its parents. | One lookup rule is reused at each access site. |
| `check_local_names` | Symbol table | Checks every function, method, field type, and body. | Starts body analysis after declarations are collected. |
| `_check_statement_names` | Statements and current scopes | Walks statements, adds variables, and opens a new scope for blocks. | Keeps source-order visibility clear. |
| `check_expression_names` | One expression tree | Checks variable and function names, member access, and nested operators. | Expressions can appear inside assignments, returns, calls, and conditions. |
| `get_expression_type` | Expression, scopes, symbols | Infers the expression's type, or returns `None` if it cannot infer a valid type. | Assignment, call, return, and operator checks need operand types. |
| `_check_call_arguments` / `_check_assignment_type` / `_check_return_type` | Types and expressions | Compare actual types with the type required at that use. | Each rule stays small and has one job. |

The leading underscore marks a helper used inside this module. It is still a
normal Python function; the underscore signals that callers should use the
public checks instead.

## A small symbol-table example

Given:

```text
class Animal : Object { string name; }
class Dog : Animal {}
void take(Animal pet) {}
void main(void) { Dog pup; take(pup); }
```

The class table contains parent links and member types:

```text
Dog ----parent----> Animal ----parent----> Object
                     |
                     +---- field name: string
```

When checking `take(pup)`, the analyzer compares the argument type `Dog` with
the parameter type `Animal`:

```text
Actual argument: Dog
       |
       | follow parent links
       v
Expected type: Animal       => compatible
```

This is the language's subsumption rule: a child object can be used where its
parent type is expected. Primitive types still have to match exactly.

## Why the AST uses tuples

A parsed node has a fixed shape. For example:

```python
("assign", "count", ("int_lit", "3"))
```

The first item says what kind of node it is. The remaining items hold its
parts: the variable name and the value expression.

The parser uses **tuples for nodes** because their shape is fixed and the
semantic analyzer only reads them. Tuples also make it easy to build this small
tree without defining a class for every node.

It uses **lists for collections** such as statements, parameters, and call
arguments because those can contain any number of items. A list can grow while
the parser reads the source.

An alternative is a set of data classes, such as `Assignment(name, value)`.
Named fields are easier to read and harder to mix up than positions like
`node[1]` and `node[2]`. They also require more definitions and more code. For
this small compiler, tuples keep the parser tree compact; the tradeoff is that
readers must know each node's shape. The parser and semantic tests show examples
of those shapes.

## Why the symbol table uses dictionaries

The analyzer stores functions by name and classes by name. A dictionary answers
questions such as “what is the type of `pup`?” or “does `Animal` have a method
named `move`?” without scanning every definition.

An alternative is a list of symbol records. It is simple to print in order, but
finding one name requires a search each time. Another alternative is a class
hierarchy of symbol objects. That can help in a larger compiler, but it adds
more structure than this project needs. Dictionaries make lookups direct and
keep the analyzer procedural.

The tradeoff is that dictionary keys such as `"return_type"` are strings. A
misspelled key can fail at runtime, so tests exercise the symbol records and
helper functions.

## Why the code is function-based

Each helper receives the information it needs and returns its result. For
example, `find_field_type` receives a class name and a symbol table, then returns
the field type or `None`. It does not require a compiler object to be created.

An object-oriented design could keep symbols and checks inside classes. That is
useful when many components share state or when there are many node types. Here,
plain functions make the order of the checks visible, and the inputs and outputs
are easier to follow while learning the compiler.

Keeping each rule in a small helper also makes errors easier to trace. A single
large function would have fewer function calls, but it would mix declaration
collection, scope handling, type inference, and diagnostics in one long block.

The analyzer is not purely functional: local scopes are updated as statements
are visited. That update is needed because a variable becomes visible only after
its declaration. The important choice is that the current scope is passed into
the checker, rather than being hidden in global state.

## How type checks work

For an assignment, the analyzer gets the target type, infers the value type, and
compares them:

```text
count = "hello"
  |        |
  |        +--> expression type is string
  +-----------> variable type is int
                  |
                  v
             mismatch: error 13
```

For a call, it compares the number of arguments and each argument's type with
the function or method signature. For operators, it checks the operand types
allowed by the specification. For example, `+` accepts two integers or two
strings; `<` accepts matching integer or string operands; `&&` accepts integer
or object operands.

Class compatibility uses parent links. `this` means the current class, while
`super` means its parent. The analyzer follows these links when it looks up
inherited fields and methods or checks whether a child value fits a parent type.

## How errors are represented

A diagnostic is a pair:

```python
(13, "cannot assign value of type 'string' to variable 'count' of type 'int'")
```

Code `13` means a type mismatch. Code `14` means another semantic problem, such
as a name that was not declared or a duplicate definition. The analyzer returns
diagnostics instead of printing them so the compiler driver can decide how to
display them and what exit code to use.

The diagnostic pair is a tuple because it always has two fixed parts: code and
message. A list holds zero or more diagnostic pairs because a program can have
several errors. A data class with named fields would also work and would make
`diagnostic.code` more descriptive; the pair keeps this representation small.

## A useful route through the code

When reading the analyzer, follow this path:

1. `analyze_semantics` shows the order of the whole analysis.
2. `collect_global_symbols` and `collect_class_members` build lookup tables.
3. `check_local_names` starts checking function and method bodies.
4. `_check_statement_names` follows statements and scope changes.
5. `check_expression_names` follows expression trees.
6. `get_expression_type` and the small compatibility helpers answer type
   questions used by assignments, calls, returns, operators, and conditions.

The tests in `compiler/tests/test_semantic.py` show short programs for both
accepted and rejected cases. They are practical examples of how the analyzer
handles the language rules.
