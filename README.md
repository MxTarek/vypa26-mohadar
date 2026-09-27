# VYPa26-MohAdar

Team compiler for **VYPa 2026/27**: VYPlanguage → VYPcode.

| | |
|---|---|
| Team | MohAdar |
| Deadline | **Sunday 13 December 2026, 23:59**|
| Output | `vypcomp` + `Makefile` + `documentation.pdf` + `division` |
| Points | 20 each (17 function + 3 docs). Extensions 25 |

I would like to Have a repo for each task with each testing for ex branch from `main` , it is easier for me to track the progress otherwise if there is better approach i am okay with it. 

---

## 1. What we have to do

Build **`vypcomp`** so it can be run after `make` on Merlin:

```text
./vypcomp input.vyp [out.vc]
```

- First argument: VYPlanguage source (required)
- Second argument: VYPcode file (optional, default `out.vc`)
- Success → exit `0`, overwrite output if it exists
- Errors → **stderr only**, never stdout
- Official evaluation: compile with our compiler, run `vypint`, `diff` against expected output

Exit codes:

| Code | Meaning |
|---|---|
| 0 | OK |
| 11 | lexical error |
| 12 | syntax error |
| 13 | type error |
| 14 | other semantic error (missing / duplicate definition) |
| 15 | code-generation error |
| 19 | internal (files, memory) |

Language in short: C/Java-like, `int` + `string` + classes, `void main(void)`, `if/else`, `while`, functions, inheritance from `Object`, `new`, `this`/`super`, polymorphic methods, built-ins `print`, `readInt`, `readString`, `length`, `subStr`.

Target: VYPcode 1.0 — registers `$0`–`$7`, stack `$SP`, heap chunks, labels, `CALL`/`RETURN`, VMT for objects.

No LLVM/GCC backends. Use Flex/Bison, ANTLR, or PLY (ask the teacher before any other tool).

---

## 2. Where to go (jump list)

Open these when you start a task. Paths are in this repo.

### Spec and examples

| What | Open |
|---|---|
| Full assignment (20 pages) | [Project Specification/vypa26_project_specification.pdf](Project%20Specification/vypa26_project_specification.pdf) |
| Official project page | [fit.vut.cz … /VYPa/public/project](https://www.fit.vut.cz/study/course/VYPa/public/project/) |
| Course page | [VYPa 2026/27](https://www.fit.vut.cz/study/course/VYPa/.en) |
| Example index | [Language Code Examples/](Language%20Code%20Examples/) |
| Add / floats → `WRITEF` | [example_add.vc](Language%20Code%20Examples/example_add.vc) · [expected](Language%20Code%20Examples/example_add.out) |
| `JUMP` + `CALL` | [example_jump_and_call.vc](Language%20Code%20Examples/example_jump_and_call.vc) · [expected](Language%20Code%20Examples/example_jump_and_call.out) |
| Objects + VMT | [example_vm.vc](Language%20Code%20Examples/example_vm.vc) · [expected](Language%20Code%20Examples/example_vm.out) |

### Spec chapters (use while coding)

| You are working on | Spec section |
|---|---|
| Tokens, comments, literals | §3 |
| Program / `main` / functions | §4.1–4.3 |
| Classes, `new`, `this`, `super` | §4.4–4.5 |
| Statements | §4.6 |
| Operators | §4.7 + Table 1 |
| Built-ins | §4.8–4.9 |
| Sample VYPlanguage programs | §5.1–5.4 |
| VYPcode machine + instructions | §6 |
| Archive, `division`, docs | §7–8 |

### Folders in this repo

```text
VYPa26-MohAdar/
  compiler/                 ← all compiler code lives here
  Language Code Examples/   ← VYPcode samples + .out
  Project Specification/    ← official PDF
```

Interpreter on Merlin:

```text
java -jar /pub/courses/vyp/vypint/vypint-1.0.jar program.vc
```

---

## 3. How we work (rules)

### Taking a task

1. Pick a **free** row in [§4 Task board](#4-task-board--whole-semester).
2. Put your name in **Owner** and set status to `taken`.
3. Commit that README change on `main` *or* mention the claim in the PR description — do not start work that is already taken.


### Starting work (mandatory)

we should not code on `main`. For example if you take **lexer**:

```bat
git checkout main
git pull origin main
git checkout -b feat/02-lexer
```

Branch names: `feat/<id>-<short-name>`  
Examples: `feat/02-lexer`, `feat/03-parser`, `feat/08-codegen-oop`

On that branch you:

- implement only that task
- add tests for it (good and bad inputs, check exit codes)
- keep `main` mergeable — do not break `make` / `vypcomp` if those already exist
- open a **pull request into `main`**
- wait for the other person to review
- merge only when tests pass

After merge, delete the feature branch.

```bat
git checkout main
git pull origin main
git branch -d feat/02-lexer
```

### What “done” means for a task

- Code is in `compiler/`
- Tests described in the PR (files under `compiler/tests/…` once that folder exists)
- Exit codes match the table above
- README task row → status `done`

---

## 4. Task board — whole semester

Fill **Owner** with `Moh` or `Adar`. Status: `free` → `taken` → `review` → `done`.


### Shared setup (both)

| ID | Task | When | Owner | Status |
|---|---|---|---|---|
| 00 | Merlin login, `vypint` runs, both can clone/push | 28 Sep – 2 Oct | both | free |
| 01 | `compiler/` skeleton: `Makefile`, `vypcomp` stub, test folder | 28 Sep – 5 Oct | *claim* | free |

### Front end

| ID | Task | When | Owner | Status |
|---|---|---|---|---|
| 02 | Lexer: tokens, comments, ints, strings, keywords, error 11 | 5 – 19 Oct | *claim* | free |
| 03 | Grammar written down + parser (functions, `main`, stmts), error 12 | 12 – 2 Nov | *claim* | free |
| 04 | AST + symbol table (scopes, functions) | 26 Oct – 9 Nov | *claim* | free |
| 05 | Parser: classes, methods, `new`, `this`, `super` | 2 – 16 Nov | *claim* | free |
| 06 | Semantics: types, `return`, calls, inheritance / subsumption, errors 13–14 | 9 – 23 Nov | *claim* | free |

### Back end

| ID | Task | When | Owner | Status |
|---|---|---|---|---|
| 07 | Codegen: stack frames, `main`, `int` ops, `if` / `while`, error 15 | 16 – 30 Nov | *claim* | free |
| 08 | Codegen: strings, `print` / `readInt` / `readString` / `length` / `subStr` | 23 Nov – 4 Dec | *claim* | free |
| 09 | Codegen: objects, VMT, constructors, `this` / `super` (see [example_vm.vc](Language%20Code%20Examples/example_vm.vc)) | 23 Nov – 7 Dec | *claim* | free |
| 10 | End-to-end tests: spec §5.1–5.4 + extra cases, `vypint` + `diff` | 30 Nov – 10 Dec | *claim* | free |

### Submit

| ID | Task | When | Owner | Status |
|---|---|---|---|---|
| 11 | `documentation.pdf` (4–7 pages, English) | 1 – 11 Dec | both | free |
| 12 | `division` file + archive `login.tgz` / `login.zip`, dry-run on Merlin | 11 – 13 Dec | both | free |
| 13 | Oral defence prep (implementation questions, no AI-only answers) | after submit | both | free |

---

## 5. Equal split (default plan)

Claim the IDs below unless you swap in the table. Hours should stay close; 07+08 vs 05+06 is the usual balance.

**Moh — front end + strings**

| IDs | Why |
|---|---|
| 02 lexer | First concrete compiler piece |
| 03 parser (core language) | Grammar + statements |
| 06 semantics | Types and scopes |
| 08 string built-ins | Uses lexer/string knowledge |
| 11 docs: front-end chapter + grammar | |

**Adar — AST + back end**

| IDs | Why |
|---|---|
| 01 skeleton | Repo / Merlin / `vypcomp` |
| 04 AST + symbol table | Shared structure Moh’s parser fills |
| 05 parser (classes) | After core parser exists |
| 07 + 09 codegen | Functions then objects (hardest part) |
| 11 docs: back-end chapter | |

**Both:** 00, 10 (split test files), 12, 13. Each reviews the other’s PRs.


---

## 6. Future improvements (after the required compiler works)

Do **not** start these before IDs 02–10 are `done`. Extra points need an `extensions` file (spec §8.4). Cap is 25 points per person.

| ID | Spec name | Extra pts | Idea |
|---|---|---|---|
| F1 | `FLOAT` | +1.0 | `float` type, hex `%a` in VYPcode ([example_add.vc](Language%20Code%20Examples/example_add.vc) already uses floats) |
| F2 | `FOR` | +1.0 | `for`, `break`, `continue` |
| F3 | `IFONLY` | +0.5 | `if` without `else`; single-statement body |
| F4 | `INITVAR` | +0.5 | `int x = expr;` including fields |
| F5 | `MINUS` | +0.5 | unary `+` / `-` |
| F6 | `OVERLOAD` | +2.0 | function/method/constructor overload |
| F7 | `SHORTEVAL` | +1.5 | `&&` / `\|\|` short-circuit |
| F8 | `VISIBILITY` | +1.0 | `public` / `protected` / `private` |
| F9 | — | — | Better errors (line/column on stderr) |
| F10 | — | — | VS Code / test runner script wrapping `vypint` |

Propose other extensions on the VYPa Moodle forum before implementing.

---

## 7. Suggested week plan

| Week | Dates | Focus |
|---|---|---|
| 1 | 28 Sep – 5 Oct | 00–01 setup |
| 2–3 | 5 – 19 Oct | 02 lexer (VYPa midterm window — keep this small) |
| 4–5 | 19 Oct – 2 Nov | 03 parser core |
| 6 | 2 – 9 Nov | 04 AST / symbols |
| 7–8 | 9 – 23 Nov | 05–06 classes + semantics |
| 9–10 | 16 Nov – 4 Dec | 07–08 codegen + built-ins |
| 11 | 23 Nov – 7 Dec | 09 objects / VMT |
| 12 | 30 Nov – 11 Dec | 10 tests + 11 docs |
| 13 | 11 – 13 Dec | 12 submit. No new features after 11 Dec |

---

## 8. Submission checklist

From spec §7–8. Team leader uploads one archive.

- [ ] `make` on Merlin produces `vypcomp`
- [ ] `./vypcomp file.vyp out.vc` then `vypint` matches expected output
- [ ] File names only `[A-Za-z_.0-9]+`
- [ ] `documentation.pdf`
- [ ] `division` (`login:60` style, Unix `LF`, sums to 100)
- [ ] `extensions` file if we did F1–F8
- [ ] Headers in every source file: project name, both names and logins
- [ ] Archive `login.tgz` or `login.zip`
- [ ] Registered the team / variant in StudIS

---


