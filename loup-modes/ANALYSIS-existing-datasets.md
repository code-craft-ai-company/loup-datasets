# Analysis of the existing loup-datasets

This repository held two datasets before `loup-modes`: **loup-coder** (instruction/answer rows) and
**rosetta-code** (task solutions). This document describes what they contain, how they were made and verified, and
what they do not cover. The coverage gaps are what `loup-modes` was built to fill. The figures were measured on
2026-12-29 from the files in this repository.

## 1. loup-coder

**What it is.** 12,000 instruction-tuning rows (10,800 in `train.jsonl`, 1,200 in `validation.jsonl`), each a prompt,
one or more Loup source files, an explanation, and a verification record. The rows were produced by translating the
topic structure of an existing Rust instruction set (68 Rust topics, 10 categories) into Loup: every row carries a
`rust_topic` and a Loup `topic` (11,978 distinct Loup topics, so almost no two rows share one).

**Shape of a row.** `instruction` (mean 39 words), `code` (mean 38 lines, median 37, longest 152), `explanation`
(mean 84 words; 7,954 rows cite a spec section `§V-N.M`), `files` (1,007 rows have more than one file), `category`,
`kind` and `metadata.context`.

| `kind` | rows | | `metadata.context` (top) | rows |
|---|---|---|---|---|
| explain_goal | 2,117 | | for a library crate | 1,284 |
| show_example | 2,023 | | with strict memory constraints | 1,266 |
| explain_concept | 1,900 | | for a high-concurrency web server | 1,243 |
| write_snippet | 1,717 | | within an embedded system | 1,221 |
| best_practices | 1,054 | | in an async task | 1,219 |
| how_do_you | 871 | | during a code review | 1,211 |
| relationship | 727 | | in a systems programming context | 1,191 |
| compare | 638 | | for a CLI tool | 1,130 |
| unit_test | 611 | | in a production environment | 1,127 |
| pitfalls | 342 | | across multiple threads | 1,108 |

**Verification.** Every row was run: 11,195 with `loup run`, 741 with `loup test`, 61 with the bootstrap compiler's
`run`, 3 not runnable (with a stated reason). 25 rows end with a non-zero exit on purpose; 3 print nothing. An audit
pass (`AUDIT-BRIEF.md`, `audit/idioms/`) rewrote 5,341 rows to the house idioms (explicit types, `i"{$ $}"`
interpolation, `edits`/`takes` verbs, snake_case `Option`/`Result` methods). The per-category notes in `notes/` hold
the verified syntax cheat sheets and the toolchain bugs the authors met.

**Execution modes.** The set is almost entirely one mode:

| Mode named in the code (`@mode(...)`) | rows | Extension of the files | files |
|---|---|---|---|
| host.scripted | 11,435 | `.lpscr` | 11,655 |
| portable | 1,007 | `.lphc` | 344 |
| host.native | 458 | `.loup` | 1 |
| host.dual | 169 (as an imported module; never the entry) | | |
| freestanding | 115 (run as hosted scripts; none built or booted) | | |
| web.scripted / web.compiled | 0 | | |

The 115 freestanding rows were run with `loup run` (the interpreter executes a freestanding file's `main()`), so none
shows a real `@entry`, a manifest, a linker script, an interrupt handler or a panic handler, and none ran on a target.
The 458 host.native rows were interpreted too; none was built to a binary.

**Feature coverage.** Counts of rows using a construct (host.scripted / host.native / freestanding / portable where
split):

| Construct | Rows | Construct | Rows |
|---|---|---|---|
| `match` | 3,163 / 57 / 15 / 244 | `seam` | 0 |
| `try`/`catch` | 1,830 / 59 / 0 / 2 | block loops `for (b in x by N) … tail` | 0 |
| `Result[...]` | 1,295 / 4 / 6 / 186 | `for concurrent` | 1 |
| `Thread` | 2,604 / 187 | `@vectorize` | 0 |
| macros | 432 | `SharedBuffer` / `core.atomic` | 0 / 0 |
| `synchronized` | 347 / 58 | overflow methods (`checkedAdd`, ...) | 0 |
| `borrow` | 271 / 42 / 0 / 49 | `MaybeUninit` / `reinterpret` | 0 / 0 |
| `unique class` | 1 / 39 / 0 / 230 | `InterruptGuard` / `@interrupt` / `@entry` | 0 / 0 / 0 |
| `with` | 153 / 13 | `Volatile[T]` | 0 / 1 / 12 / 0 |
| `gen func` | 102 | `asm` | 3 / 0 / 4 / 0 |
| `if const` | 81 / 11 / 0 / 6 | `@repr` | 0 / 28 / 13 / 0 |
| `const func` | 28 / 0 / 0 / 6 | `extern native` | 8 / 172 / 12 |
| `await group` | 50 | `TaskGroup` | 0 |
| `buffer[...]` | 37 / 17 / 57 / 296 | `defer` | 3 |
| `decimal` / `bigint` / `complex` | 9 / 1 / 0 | `dynamic class` | 0 |

**Strengths.** Large and fully executed; broad coverage of the core language, classes, ownership verbs, exceptions,
`Result`, threads and macros in scripts; varied prompt kinds and contexts; spec-cited explanations; an audit pass for
idiom consistency.

**Weaknesses.**
- **Mode skew.** 95% host.scripted. host.dual appears only as imported modules, never as a program with `main()`;
  the web modes are absent; freestanding and host.native are interpreted, never built.
- **Inherited framing.** The prompts follow a Rust curriculum (`rust_topic`, contexts like "for a library crate"), so
  Rust concepts drive the questions (crates, `unsafe`, `static mut`, unions) and Loup-only constructs are missing.
- **Missing optimisation constructs.** No seams, block loops, `for concurrent`, `@vectorize`, `SharedBuffer`,
  overflow methods or compile-time configuration beyond a few `if const` uses.
- **Missing bare-metal reality.** No `@entry`, interrupts, panic handlers, linker scripts or boot; `Volatile`, `asm`,
  overlays and `MaybeUninit` barely appear.
- **Few compile-time-error rows.** The rows that fail end with a runtime exit status; rejections with the compiler's
  diagnostic code are rare, so a model learns little about the diagnostics.

## 2. rosetta-code

**What it is.** 1,281 Loup solutions to Rosetta Code tasks (`<slug>.loup`), with `tasks-catalog.json` (1,363 tasks
attempted), `skipped.json` / `skipped.md` (82 tasks skipped, each with a reason such as "requires an LDAP client") and
`published-to-rosseta-code.md` (the solutions submitted to rosettacode.org).

**Shape.** Mean 101 lines per solution (median 85, longest 559). Every file is `@mode(host.scripted)` despite the
`.loup` extension (by this repository's convention, `.loup` is for `host.dual` or `portable` files; a script is
`.lpscr`). Each was verified with the bootstrap compiler's `run`.

**Feature use** (files using the construct, of 1,281): interpolation 1,217; `while` 972; `for` 776; imports 498;
`float` 269; classes 214; `edits` 143; structs 111; `match` 108; `modifier` 78; dicts 75; closures 64; `Option` 30;
enums 21; `try` 15; `Result` 6; `async` 6.

**Strengths.** Real algorithmic programs of realistic length (sorting, number theory, string processing, simulations,
puzzles), good for whole-program fluency.

**Weaknesses.** No prompt or explanation text (code only); one mode; imperative style dominates (`while` loops, few
`match`/enum/`Result` uses); little error handling; wrong extension for script files.

## 3. What the two sets leave out, and what loup-modes adds

| Gap | loup-modes response |
|---|---|
| host.dual programs with `main()`, its restrictions (`E_TOPLEVEL_CONTROL_AOT`, `E_NATIVE_ONLY_IN_DUAL`) | section 2 of `MODE-FEATURES.md`, about 85 rows |
| web.scripted and web.compiled | sections 4 and 5, about 110 rows |
| freestanding built and booted on a target | section 6: every `fs-boot` row is built with LLVM and booted on QEMU x86_64; entry, interrupt, panic-handler and manifest rows |
| portable libraries used from more than one mode | section 7: the same library imported by a script and by a kernel |
| compile-time diagnostics | `reject` / `fs-reject` rows that record the real diagnostic |
| optimisation constructs | `OPTIMIZATION.md` and `rows/optimization/` |
| cross-platform code (seams: 0 rows in loup-coder) | `MODE-FEATURES.md` §8, a seam item in every mode |
| mode choice ("host.compiled") | rows mapping the request onto host.native / host.dual |

Both existing sets remain useful as the bulk of host.scripted training data. `loup-modes` is meant to be mixed with
them, not to replace them.
