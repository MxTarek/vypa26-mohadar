"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Documentation generator

Generate documentation.pdf for the VYPa26 submission."""

from pathlib import Path

from fpdf import FPDF

LOGO = Path(__file__).resolve().parent / "docs" / "fit_logo.png"


class Doc(FPDF):
    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 9)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def h1(pdf, text):
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 8, text)
    pdf.ln(2)


def h2(pdf, text):
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 13)
    pdf.multi_cell(0, 7, text)
    pdf.ln(1)


def body(pdf, text):
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(0, 6, text)
    pdf.ln(1)


def bullet(pdf, text):
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(0, 6, f"- {text}")


def flow(pdf, rows, caption):
    """Draw an original left-to-right flowchart. Each row is a list of labels."""
    box_h = 14
    gap = 4
    row_gap = 7
    height = len(rows) * box_h + (len(rows) - 1) * row_gap + 8
    if pdf.get_y() + height > pdf.h - 20:
        pdf.add_page()

    left = pdf.l_margin
    usable = pdf.w - pdf.l_margin - pdf.r_margin
    y = pdf.get_y()
    pdf.set_line_width(0.3)
    pdf.set_draw_color(20, 40, 80)
    pdf.set_fill_color(226, 238, 246)
    pdf.set_text_color(0, 0, 0)

    for row in rows:
        box_w = (usable - gap * (len(row) - 1)) / len(row)
        mid_y = y + box_h / 2
        for index, label in enumerate(row):
            x = left + index * (box_w + gap)
            pdf.rect(x, y, box_w, box_h, style="DF")
            pdf.set_font("Helvetica", "B", 8)
            pdf.set_xy(x + 0.5, y + 3)
            pdf.multi_cell(box_w - 1, 4, label, align="C")
            if index < len(row) - 1:
                start = x + box_w
                end = start + gap - 0.4
                pdf.line(start, mid_y, end, mid_y)
                pdf.line(end, mid_y, end - 1.6, mid_y - 1.1)
                pdf.line(end, mid_y, end - 1.6, mid_y + 1.1)
        y += box_h + row_gap

    pdf.set_y(y - row_gap + 1)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(0, 5, caption, align="C")
    pdf.ln(2)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_text_color(0, 0, 0)


def main():
    pdf = Doc()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_left_margin(18)
    pdf.set_right_margin(18)
    pdf.add_page()
    logo_width = 62
    pdf.image(str(LOGO), x=(pdf.w - logo_width) / 2, w=logo_width)
    pdf.ln(4)

    h1(pdf, "VYPa26 Compiler Documentation")
    body(
        pdf,
        "This compiler translates VYPlanguage into VYPcode 1.0. The program "
        "is named vypcomp. It is written in Python 3. Lexical analysis, "
        "parsing, semantic checks, and code generation are handwritten. "
        "No parser generator is used.",
    )
    h2(pdf, "Authors and points division")
    body(
        pdf,
        "Adar Otieno (xotiena00) - 50%\n"
        "Mohammed Tarek (x246661) - 50%\n\n"
        "The shares are equal. Each author implemented two of the four "
        "compiler phases. The same split is recorded in the division file.",
    )
    h2(pdf, "Work division")
    bullet(
        pdf,
        "Adar Otieno (xotiena00): parser (compiler/parser.py) and code "
        "generator (compiler/codegen.py), with their tests.",
    )
    bullet(
        pdf,
        "Mohammed Tarek (x246661): lexer (compiler/lexer.py) and semantic analyzer "
        "(compiler/semantic.py), with their tests.",
    )
    pdf.ln(1)
    h2(pdf, "Implemented extensions")
    body(
        pdf,
        "No registered bonus extensions are claimed. There is no extensions "
        "file. The target is the base language in the VYPa26 specification: "
        "integers, strings, functions, classes, inheritance, and the built-in "
        "operations used by the official examples.",
    )

    pdf.add_page()
    h1(pdf, "1. Compiler front-end")
    h2(pdf, "1.1 Pipeline and exit codes")
    body(
        pdf,
        "vypcomp reads the source file given as its first argument and writes "
        "VYPcode. The second argument is the output path. When it is omitted, "
        "the output file is out.vc. An existing output file is overwritten "
        "only after translation succeeds.",
    )
    body(
        pdf,
        "Success returns 0. A bad lexeme returns 11. A syntax error returns "
        "12. A type error returns 13. Another semantic error, such as a "
        "missing name or a wrong main, returns 14. A failure while emitting "
        "code returns 15. A problem with the arguments or with opening a "
        "file returns 19. Diagnostics are written only to standard error. "
        "Standard output stays empty so that a later diff of the interpreted "
        "program is not disturbed.",
    )
    body(
        pdf,
        "compiler/codegen.py provides compile_source. It runs the parser, "
        "then semantic analysis, then code generation, and stops at the first "
        "error. The parser calls the lexer. The four phases live in "
        "compiler/lexer.py, compiler/parser.py, compiler/semantic.py, and "
        "compiler/codegen.py.",
    )
    flow(
        pdf,
        [[".vyp source", "lexer\nexit 11", "parser\nexit 12", "semantics\n13 or 14", "generator\nexit 15", "out.vc"]],
        "Figure 1. Path through vypcomp. A failing phase returns its exit code and stops the later phases.",
    )

    h2(pdf, "1.2 Lexical analysis")
    body(
        pdf,
        "The scanner walks the source one character at a time. An identifier "
        "is letters, digits, and underscores, and it cannot start with a "
        "digit. The eleven keywords are recognized only in that exact "
        "spelling, so the language stays case-sensitive. An integer literal "
        "is decimal. A longer number cannot start with 0, and the value must "
        "fit in a signed 64-bit integer. A string sits in double quotes. The "
        "accepted escapes are newline, tab, backslash, quote, and \\x "
        "followed by exactly six hexadecimal digits. A raw character whose "
        "code is 31 or less inside a string is rejected. A // comment runs "
        "to the end of the line. A /* comment runs until the next */ and is "
        "not nested. Spaces, tabs, and line breaks between tokens are skipped.",
    )

    h2(pdf, "1.3 Grammar and syntactic analysis")
    body(
        pdf,
        "The parser is recursive descent. Before it parses a program it "
        "records every class name, including the built-in name Object, so "
        "that a cast can be told apart from grouping parentheses. A program "
        "is a sequence of function and class definitions. A function has a "
        "result type, a name, a parameter list, and a body. An empty "
        "parameter list is written as void. A class has the form "
        "class Name : Parent { members }. A member is a field declaration "
        "or a method.",
    )
    body(
        pdf,
        "Statements are local declarations, assignment, if/else, while, "
        "return, a nested block, and a call used as a statement. The base "
        "language requires else, so if without else is a syntax error. The "
        "left side of an assignment is a variable or one field access. "
        "Expressions are parsed from the lowest precedence to the highest: "
        "or, and, equality, relations, addition and subtraction, "
        "multiplication and division, then unary not and new, then calls, "
        "field access, and casts. A syntax error becomes exit code 12.",
    )

    h2(pdf, "1.4 Semantic analysis and the symbol table")
    body(
        pdf,
        "analyze_semantics builds one symbol table and returns every "
        "diagnostic. Global functions and classes are collected first, so a "
        "name may be used before its definition. Object is inserted with "
        "toString and getClass. print, readInt, readString, length, and "
        "subStr are built in, and a user function may not reuse those names. "
        "print accepts one or more int or string arguments.",
    )
    body(
        pdf,
        "The later checks require exactly one void main(void). They reject "
        "an unknown parent, an inheritance cycle, a repeated field, a field "
        "that reuses a method name, and a method override whose signature "
        "differs. Local names use block scope. An inner block may hide an "
        "outer name. A local may not repeat a parameter, a class, or a "
        "built-in function. Type checks cover assignment, return, call "
        "arguments, operators, and conditions. A condition must be an int "
        "or an object. A subclass value may be used where the parent type "
        "is expected. int may be cast to string. An object cast is accepted "
        "here and checked again when the program runs. The driver reports "
        "the first diagnostic. Code 13 is a type mismatch. Code 14 is a "
        "missing name, a duplicate name, or a bad main.",
    )

    h1(pdf, "2. Compiler back-end")
    h2(pdf, "2.1 Three-address form")
    body(
        pdf,
        "Each function or method body is lowered to three-address "
        "instructions: moves, binary and unary operations, jumps, calls, "
        "returns, field reads and writes, and object creation. A string "
        "literal is given its own temporary before the next instruction, so "
        "it is not left sitting in the scratch register. An integer "
        "operation whose operands are both constants is folded. Division by "
        "zero is not folded. The interpreter is left to handle that case.",
    )

    h2(pdf, "2.2 Basic blocks and registers")
    body(
        pdf,
        "The three-address list is split into basic blocks. A leader is the "
        "first instruction, the target of a jump, or the instruction that "
        "follows a jump. Each block is scanned backward. That scan records "
        "the next use of every name. Programmer variables start live. "
        "Temporaries start dead. GetReg then chooses a register. A value "
        "that is already in a register and is not used again stays in that "
        "register. At the end of a block every live programmer variable is "
        "stored back to its frame slot.",
    )
    body(
        pdf,
        "Registers $0 through $5 are the ones GetReg may assign. $6 is "
        "scratch. $7 is the frame pointer and is aliased as FP. The emitted "
        "file starts with the header lines for VYPcode 1.0 and the generator "
        "name MohAdar.",
    )
    flow(
        pdf,
        [[
            "function body",
            "three-address\ninstructions",
            "basic blocks",
            "next-use scan",
            "GetReg",
            "VYPcode",
        ]],
        "Figure 2. Code generation for one function or method.",
    )

    h2(pdf, "2.3 Calling convention, strings, and built-ins")
    body(
        pdf,
        "Arguments are stored at [$FP-n] through [$FP-1], from left to "
        "right. In a method, this is the first argument. [$FP] is the return "
        "address written by CALL. [$FP+1] holds the saved frame pointer. "
        "Locals and temporaries begin at [$FP+2]. On entry the callee saves "
        "FP, sets FP from the stack pointer, and reserves the frame. A "
        "function that reaches its end without return yields 0 for an int "
        "or an object, and an empty string for a string. RETURN then "
        "restores the stack pointer and the frame pointer.",
    )
    body(
        pdf,
        "A string is a chunk of character codes. Assignment of a string, and "
        "passing a string argument, copies that chunk. print selects WRITEI "
        "or WRITES from the value's type. readInt and readString use READI "
        "and READS. length uses GETSIZE. subStr copies the requested slice, "
        "or an empty string when the requested range is outside the source. "
        "The operators && and || evaluate both sides. Leaving the right "
        "side unevaluated is not implemented.",
    )

    h2(pdf, "2.4 Objects")
    body(
        pdf,
        "Startup clears FP and the stack pointer, builds a method table for "
        "every class, and calls fn:main. An object chunk stores the method "
        "table at word 0, the runtime class name at word 1, and then the "
        "instance fields, with inherited fields first. Each table entry is a "
        "string chunk that holds the label CALL jumps to. An ordinary method "
        "call loads that label from the table. super calls the parent label "
        "directly and does not look in the table.",
    )
    body(
        pdf,
        "new allocates the chunk, writes the table and the class name, "
        "clears the fields, and runs the constructor chain from the oldest "
        "ancestor down to the created class. A constructor is the void "
        "method whose name is the class name and whose parameter list is "
        "empty. A missing constructor in the chain is skipped. A dynamic "
        "cast compares the object's method table with the tables of the "
        "target class and of its subclasses. A failed cast reads a word from "
        "chunk 0. The interpreter reports that as status 28. Object.toString "
        "turns the chunk id into a decimal string. Object.getClass returns "
        "the class-name string stored in the object.",
    )

    h1(pdf, "3. How the compiler is organized")
    body(
        pdf,
        "Each source file names the project, both authors, and the person "
        "responsible for that file. The tests follow the same split. "
        "compiler/tests/test_lexer.py, test_parser.py, and test_semantic.py "
        "check the front end. compiler/tests/test_codegen.py checks the "
        "generated VYPcode, including the official examples, by calling the "
        "Python entry point directly. tests/run_examples.py repeats the "
        "official examples through the vypcomp program and the interpreter, "
        "which is the path used by automatic evaluation.",
    )

    h1(pdf, "4. Building and running on Merlin")
    body(
        pdf,
        "Python 3 is enough to run the compiler. No third-party package is "
        "required. Java is required only to execute VYPcode. The interpreter "
        "shipped with this repository is vypint-1.0.jar. On Merlin the same "
        "program is also available as "
        "/pub/courses/vyp/vypint/vypint-1.0.jar.",
    )
    body(pdf, "Setup and one compilation:")
    body(
        pdf,
        "  make\n"
        "  ./vypcomp input.vyp output.vc\n"
        "  java -jar vypint-1.0.jar output.vc",
    )
    body(
        pdf,
        "If the second argument is omitted, vypcomp writes out.vc. "
        "make test runs the unit tests and then every official example. "
        "make test-example1 runs the example of that name. make clean "
        "removes out.vc and cached bytecode.",
    )

    h1(pdf, "5. Testing notes")
    body(
        pdf,
        "The official programs are stored in "
        "Project info/VYPlanguage Examples-20261115.zip. For each "
        ".vyplang file the runner expects exit code 0, unless a matching "
        ".ret file names another code. lexical_error expects 11, "
        "syntax_error expects 12, and semantic_error expects 14. After a "
        "successful compile, vypint runs the generated out.vc. Standard "
        "input is the matching .in file when that file exists, and standard "
        "output is compared with the matching .out file. The runner also "
        "rejects any text that vypcomp writes to standard output.",
    )

    h1(pdf, "6. Literature")
    bullet(
        pdf,
        "Krivka, Kocman, and Regeciova. VYPA: The Compiler Project "
        "Specification. FIT VUT, 11 September 2026.",
    )
    bullet(
        pdf,
        "VYPa lecture on optimization and code generation: basic blocks, "
        "next use, and GetReg.",
    )
    bullet(pdf, "Course page and project page of VYPa, FIT VUT Brno.")
    bullet(
        pdf,
        "Aho, Lam, Sethi, and Ullman. Compilers: Principles, Techniques, "
        "and Tools. Background for basic blocks and register allocation.",
    )

    pdf.output("documentation.pdf")
    print(f"Wrote documentation.pdf ({pdf.pages_count} pages)")


if __name__ == "__main__":
    main()
