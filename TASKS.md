# Tasks

One repo. One **branch** per task (not a new repo).  
Click a task → GitHub opens an issue → press **Submit** → **your name** is on it. That means you took it.

If the issue already exists, the task is taken. Look at the author name.

[Open all task issues](https://github.com/MxTarek/vypa26-mohadar/issues?q=is%3Aissue+label%3Atask)

---

## How to take a task

1. Click the task below.
2. Press **Create** / **Submit new issue** (do not change the title).
3. Your GitHub name is now the owner.
4. On your PC:

```bat
git checkout main
git pull
git checkout -b feat/XX-name
```

5. Work + tests on that branch. Open a pull request to `main`.
6. When the PR is merged, close the issue.

The other person reviews. Do not start a task that already has an open issue.

---

## Suggested split (equal)

You can still click any free task. This is only the default so the load stays even.

| Moh | Adar |
|---|---|
| 02 Lexer | 01 Skeleton |
| 03 Parser (core) | 04 AST + symbols |
| 06 Semantics | 05 Parser (classes) |
| 08 String built-ins | 07 Codegen functions |
| Docs: front end | 09 Codegen objects |
| | Docs: back end |

Both: 00 setup, 10 tests, 12 submit, 13 defence.

---

## Setup

- [00 Merlin + vypint](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=00%20Merlin%20%2B%20vypint&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20none%20%28both%20do%20this%29%0AWhen%3A%2028%20Sep%20%E2%80%93%202%20Oct%0A%0A-%20%5B%20%5D%20Merlin%20login%20works%0A-%20%5B%20%5D%20vypint%20runs%20an%20example%20.vc%20file%0A-%20%5B%20%5D%20I%20can%20clone%20and%20push%20this%20repo) — both — 28 Sep – 2 Oct
- [01 Skeleton](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=01%20Skeleton&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F01-skeleton%60%0AWhen%3A%2028%20Sep%20%E2%80%93%205%20Oct%0A%0A-%20%5B%20%5D%20Makefile%0A-%20%5B%20%5D%20vypcomp%20stub%0A-%20%5B%20%5D%20compiler%2Ftests%20folder%0A-%20%5B%20%5D%20PR%20into%20main) — Adar — `feat/01-skeleton` — 28 Sep – 5 Oct

## Front end

- [02 Lexer](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=02%20Lexer&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F02-lexer%60%0AWhen%3A%205%20%E2%80%93%2019%20Oct%0ASpec%3A%20%C2%A73%0A%0A-%20%5B%20%5D%20tokens%2C%20comments%2C%20ints%2C%20strings%2C%20keywords%0A-%20%5B%20%5D%20error%2011%0A-%20%5B%20%5D%20tests%0A-%20%5B%20%5D%20PR%20into%20main) — Moh — `feat/02-lexer` — 5–19 Oct — [spec §3](Project%20Specification/vypa26_project_specification.pdf)
- [03 Parser core](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=03%20Parser%20core&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F03-parser%60%0AWhen%3A%2012%20Oct%20%E2%80%93%202%20Nov%0ASpec%3A%20%C2%A74.1%E2%80%934.3%2C%20%C2%A74.6%0A%0A-%20%5B%20%5D%20grammar%20written%20down%0A-%20%5B%20%5D%20functions%2C%20main%2C%20statements%0A-%20%5B%20%5D%20error%2012%0A-%20%5B%20%5D%20tests%0A-%20%5B%20%5D%20PR%20into%20main) — Moh — `feat/03-parser` — 12 Oct – 2 Nov — [spec §4](Project%20Specification/vypa26_project_specification.pdf)
- [04 AST + symbols](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=04%20AST%20%2B%20symbols&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F04-ast%60%0AWhen%3A%2026%20Oct%20%E2%80%93%209%20Nov%0A%0A-%20%5B%20%5D%20AST%0A-%20%5B%20%5D%20symbol%20table%20%28scopes%2C%20functions%29%0A-%20%5B%20%5D%20tests%0A-%20%5B%20%5D%20PR%20into%20main) — Adar — `feat/04-ast` — 26 Oct – 9 Nov
- [05 Parser classes](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=05%20Parser%20classes&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F05-parser-classes%60%0AWhen%3A%202%20%E2%80%93%2016%20Nov%0ASpec%3A%20%C2%A74.4%E2%80%934.5%0A%0A-%20%5B%20%5D%20classes%2C%20methods%2C%20new%2C%20this%2C%20super%0A-%20%5B%20%5D%20tests%0A-%20%5B%20%5D%20PR%20into%20main) — Adar — `feat/05-parser-classes` — 2–16 Nov — [spec §4.4](Project%20Specification/vypa26_project_specification.pdf)
- [06 Semantics](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=06%20Semantics&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F06-semantics%60%0AWhen%3A%209%20%E2%80%93%2023%20Nov%0A%0A-%20%5B%20%5D%20types%2C%20return%2C%20calls%0A-%20%5B%20%5D%20inheritance%20/%20subsumption%0A-%20%5B%20%5D%20errors%2013%20and%2014%0A-%20%5B%20%5D%20tests%0A-%20%5B%20%5D%20PR%20into%20main) — Moh — `feat/06-semantics` — 9–23 Nov

## Back end

- [07 Codegen functions](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=07%20Codegen%20functions&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F07-codegen%60%0AWhen%3A%2016%20%E2%80%93%2030%20Nov%0ALook%20at%3A%20Language%20Code%20Examples%2Fexample_jump_and_call.vc%0A%0A-%20%5B%20%5D%20stack%20frames%2C%20main%2C%20int%20ops%2C%20if%2Fwhile%0A-%20%5B%20%5D%20error%2015%0A-%20%5B%20%5D%20tests%20%2B%20vypint%0A-%20%5B%20%5D%20PR%20into%20main) — Adar — `feat/07-codegen` — 16–30 Nov — [jump/call example](Language%20Code%20Examples/example_jump_and_call.vc)
- [08 String built-ins](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=08%20String%20built-ins&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F08-builtins%60%0AWhen%3A%2023%20Nov%20%E2%80%93%204%20Dec%0ASpec%3A%20%C2%A74.8%0A%0A-%20%5B%20%5D%20print%2C%20readInt%2C%20readString%2C%20length%2C%20subStr%0A-%20%5B%20%5D%20tests%0A-%20%5B%20%5D%20PR%20into%20main) — Moh — `feat/08-builtins` — 23 Nov – 4 Dec
- [09 Codegen objects](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=09%20Codegen%20objects&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F09-codegen-oop%60%0AWhen%3A%2023%20Nov%20%E2%80%93%207%20Dec%0ACopy%20the%20VMT%20idea%20from%20Language%20Code%20Examples%2Fexample_vm.vc%0A%0A-%20%5B%20%5D%20objects%2C%20VMT%2C%20constructors%2C%20this%2Fsuper%0A-%20%5B%20%5D%20tests%20%2B%20vypint%0A-%20%5B%20%5D%20PR%20into%20main) — Adar — `feat/09-codegen-oop` — 23 Nov – 7 Dec — [VMT example](Language%20Code%20Examples/example_vm.vc)
- [10 Tests](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=10%20Tests&body=%23%20I%20take%20this%20task%0A%0ABranch%3A%20%60feat%2F10-tests%60%0AWhen%3A%2030%20Nov%20%E2%80%93%2010%20Dec%0ASpec%20programs%3A%20%C2%A75.1%E2%80%935.4%0A%0A-%20%5B%20%5D%20spec%20examples%20pass%20vypint%20%2B%20diff%0A-%20%5B%20%5D%20extra%20cases%0A-%20%5B%20%5D%20PR%20into%20main) — both — `feat/10-tests` — 30 Nov – 10 Dec — [spec §5](Project%20Specification/vypa26_project_specification.pdf)

## Submit

- [11 Documentation](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=11%20Documentation&body=%23%20I%20take%20this%20task%0A%0AWhen%3A%201%20%E2%80%93%2011%20Dec%0A%0A-%20%5B%20%5D%20documentation.pdf%204%E2%80%937%20pages%2C%20English%0A-%20%5B%20%5D%20Moh%20wrote%20front%20end%0A-%20%5B%20%5D%20Adar%20wrote%20back%20end) — both — 1–11 Dec
- [12 Archive + Merlin dry-run](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=12%20Archive%20%2B%20Merlin%20dry-run&body=%23%20I%20take%20this%20task%0A%0AWhen%3A%2011%20%E2%80%93%2013%20Dec%0ADeadline%3A%2013%20Dec%2023%3A59%0A%0A-%20%5B%20%5D%20division%20file%0A-%20%5B%20%5D%20login.tgz%20or%20login.zip%0A-%20%5B%20%5D%20make%20%2B%20vypcomp%20on%20Merlin) — both — 11–13 Dec
- [13 Defence prep](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=13%20Defence%20prep&body=%23%20I%20take%20this%20task%0A%0A-%20%5B%20%5D%20each%20person%20can%20explain%20their%20code%20without%20AI) — both — after submit

---

## Later extras (only after 02–10 are done)

Click the same way. Extra points, max 25 total. Need an `extensions` file.

- [F1 FLOAT +1.0](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F1%20FLOAT&body=%23%20I%20take%20this%20extra%0A%0A%2B1.0%20point.%20See%20example_add.vc) — [example_add.vc](Language%20Code%20Examples/example_add.vc)
- [F2 FOR +1.0](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F2%20FOR)
- [F3 IFONLY +0.5](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F3%20IFONLY)
- [F4 INITVAR +0.5](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F4%20INITVAR)
- [F5 MINUS +0.5](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F5%20MINUS)
- [F6 OVERLOAD +2.0](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F6%20OVERLOAD)
- [F7 SHORTEVAL +1.5](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F7%20SHORTEVAL)
- [F8 VISIBILITY +1.0](https://github.com/MxTarek/vypa26-mohadar/issues/new?title=F8%20VISIBILITY)
