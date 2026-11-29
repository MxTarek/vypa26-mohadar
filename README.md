# VYPa26 — MohAdar

Team compiler: **VYPlanguage** → **VYPcode**.

```text
make
./vypcomp input.vyp [out.vc]
```

Deadline: **Sunday 13 December 2026, 23:59**. Submit `vypcomp`, `Makefile`, `documentation.pdf`, and `division`.

## What we build

`vypcomp` reads a `.vyp` file and writes a `.vc` file (default `out.vc`). Success is exit `0`. Errors go to **stderr only**.

| Exit | Meaning |
|------|---------|
| 0 | OK |
| 11 | lexical |
| 12 | syntax |
| 13 | type |
| 14 | other semantic (missing / duplicate name) |
| 15 | code generation |
| 19 | internal (files, memory) |

Language: C/Java-like, `int` + `string` + classes, `void main(void)`, `if`/`else`, `while`, functions, inheritance from `Object`. Target is VYPcode 1.0. Tools allowed: Flex/Bison, ANTLR, or PLY.

## Building blocks

Work happens on a branch per block, then a PR into `main`.

| Branch | What it does |
|--------|----------------|
| `feat/01-skeleton` | `Makefile` + `vypcomp` stub that accepts CLI args |
| `feat/02-lexer` | Split source text into tokens (keywords, numbers, strings, comments) |
| `feat/03-parser` | Check program shape: `main`, functions, statements |
| `feat/04-ast` | Tree of the program + table of names and scopes |
| `feat/05-parser-classes` | Classes, `new`, `this`, `super` |
| `feat/06-semantics` | Types, calls, inheritance — errors 13 and 14 |
| `feat/07-codegen` | Emit VYPcode for `main`, ints, `if`/`while` |
| `feat/08-builtins` | Strings and `print` / `readInt` / `readString` / `length` / `subStr` |
| `feat/09-codegen-oop` | Objects, VMT, constructors |
| `feat/10-tests` | Run examples through `vypint` and compare output |

## Resources

- [Official project page](https://www.fit.vut.cz/study/course/VYPa/public/project/) — spec, `vypint`, language and VYPcode examples
- [Course page](https://www.fit.vut.cz/study/course/VYPa/.en)
- This repo: compiler code in `compiler/`
- Interpreter on Merlin: `java -jar /pub/courses/vyp/vypint/vypint-1.0.jar program.vc`

## Code guides

- [Compiler notes](compiler/docs/README.md)
- [Semantic analyzer guide](compiler/docs/semantic/README.md)
