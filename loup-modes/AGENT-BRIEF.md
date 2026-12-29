# loup-modes: brief for the agents that write the rows

You write the training rows for a set of items in `MODE-FEATURES.md`: about **five prompt/answer variations per
item**, each a Loup program that really runs (or builds and boots) on the toolchain. A model trained on these rows
learns what Loup programmers ask in each execution mode and how Loup answers, so the prompts must be realistic and
varied, the answers true of Loup, and the code the idiomatic Loup pattern.

Paths: the dataset is `/home/user/loup-datasets/loup-modes/` (called `LM` below); the Loup repository is
`/home/user/loup` (read-only for you).

## Learn Loup first; never guess syntax

Loup is not Rust, Python, TypeScript or Go, and you do not know it from training. Before writing a row read:

1. `/home/user/loup/skills/loup-programmer/SKILL.md` and its `references/` (syntax, types-and-ownership,
   errors-and-diagnostics, stdlib, modes-and-projects, freestanding, common-mistakes). These describe the toolchain as
   it behaves.
2. Your mode's section of `LM/MODE-FEATURES.md`, and the mode's book under `/home/user/loup/loup-books/`
   (`loup-scripting` for host.scripted/host.dual, `loup-native`, `loup-web`, `loup-freestanding`).
3. The normative text when a row is about a rule: `/home/user/loup/specs/loup-language-*-v1_20.md` (grep, don't read
   whole). Cite sections as `§V-N.M` (e.g. `§1-2.4.7`, `§3-3.13`) only after opening them.
4. Working programs with golden output: `/home/user/loup/tests/programs/` (`lang/`, `seams/`, `mode_portable/`, ...),
   `/home/user/loup/tests/freestanding_qemu/`, `/home/user/loup/samples/`.

Experiment in your scratch directory (given in your prompt) before writing rows: `LOUP=/home/user/loup/target/release/loup-bootstrap; $LOUP run x.lpscr`.
Prefer one scratch file that tries several constructs over many tiny runs.

## What a row is

Rows go in `LM/rows/<mode-dir>/<area>.txt` (e.g. `rows/host.scripted/err.txt`), in this format:

```
@@@ROW hs-err-03-v2
@@@ITEM HS-ERR-03
@@@CHECK run
@@@INSTRUCTION
<the prompt, as a user would write it>
@@@EXPLANATION
<the answer prose: 3-8 sentences; what the code does and why this is the Loup way; cite §V-N.M where it helps>
@@@FILE main.lpscr
<the program>
@@@END
```

- Row ids: the item id lower-cased plus `-v1` … `-v5` (more if useful, e.g. `-v6`).
- Optional header lines (before `@@@INSTRUCTION`): `@@@EXPECT_EXIT <n>`, `@@@EXPECT_CODE <code or message fragment>`,
  `@@@ARGS a b`, `@@@NO_CHECK_REASON <why>`.
- `@@@FILE` may repeat: the first file is the entry; further files are modules it imports (a library next to a
  harness, a `.lppkg` manifest, `src/` modules). Put every file the program needs in the row.
- Extensions: `.lpscr` host.scripted, `.loup` host.dual or portable, `.lphc` host.native, `.lpweb` web modes,
  `.lpfree` freestanding. The first line of every file is its `@mode(...)` (comments only before it).

### Checks (`@@@CHECK`)

| Check | Use for | What happens |
|---|---|---|
| `run` | almost every hosted row (host.*, web.* run on the host, portable through a harness) | `loup run --allow-all <entry> [ARGS]`; the exit must equal `EXPECT_EXIT` (default 0); stdout is recorded as the row's result |
| `reject` | an error-handling variation that teaches a compile-time diagnostic | the run must fail and print `EXPECT_CODE`; the diagnostic is recorded |
| `fs-boot` | freestanding rows | built with `loup build --backend llvm` and booted on QEMU x86_64. Give `src/app.lpfree` with `pub func appMain(): void`; import `from io import (putc, putStr, putLine, putInt);` for output (`putStr` takes a string literal or parameter; no concatenation). The kit (`LM/tools/fskit_x86_64/`) provides boot code, `@entry`, a panic handler that prints `PANIC`, and a manifest with `bounds = "trap"`, `panic = "custom"`, `no_float = true`. A row whose program is meant to panic sets `@@@EXPECT_EXIT 3`. A row may instead give its own whole package (an `.lppkg`, `kernel.ld`, `src/main.lpfree` with its own `@entry`); copy the kit's files as the starting point, since the boot code must be correct for QEMU |
| `fs-check` | freestanding rows whose subject cannot run under the kit (interrupt handlers, a second `@entry`, sections, panic policy variants) | the package must build |
| `fs-reject` | a freestanding compile-time diagnostic | the build must fail and print `EXPECT_CODE` |
| `wasm` | web.compiled rows that should also be shown running as Wasm | built with `--target cli` and run with `loup-launcher --run-bare` (only if `LOUP_LAUNCHER` exists) |
| `none` | only where nothing can run here (DOM code that needs a browser page). Give `@@@NO_CHECK_REASON`. Keep these few |

Then run `python3 -I LM/tools/check_rows.py LM/rows/<mode-dir>/<area>.txt` (add `--only <row id>` while iterating).
It parses the file, checks the schema, runs every program and writes `<area>.jsonl` with the recorded output. Fix
every problem it reports until it says `0 problem(s)`. A `WARN` line (the self-hosted toolchain disagrees) is not a
failure, but note it for your report. The checker limits concurrent toolchain runs across all agents by itself; do
not write your own parallel runner and do not run more than one checker at a time.

## Five variations per item: make them really different

For each item, write about five rows that differ along these axes (MODE-FEATURES.md, "How to read the item tables"):

1. **Prompt form.** Rotate: an imperative task; a "how do I" question; a bug report pasting a failing snippet and the
   real diagnostic or wrong output ("this prints X, I expected Y"); a code review or refactoring request that pastes
   Loup code; an explain-the-concept request. Vary the length (one sentence to a short paragraph) and the persona.
2. **Domain.** Inventory, payments, game loop, sensor firmware, log parsing, compilers, logistics, healthcare
   records, science, web back end, CLI tooling... Do not reuse a domain within an item.
3. **Data types.** Rotate the types the item's "Demonstrate" column lists; at least three different types across
   the five rows of an item.
4. **Outcome.** At least one success path and at least one error-handling variation per item: a handled failure
   (exception caught, `Err` matched, `None` defaulted), an uncaught failure with its exit status (`EXPECT_EXIT 1`), a
   panic, or a `reject` / `fs-reject` row with the real diagnostic, whichever fits the item's "Error variations"
   column. Error rows show the fix in the explanation (and usually in the code, commented or as the working version).
5. **Syntax variant.** Use the alternative forms the item lists, one per row where there are several.

The code: 10-70 lines, idiomatic, one statement per line, block bodies on their own lines, `;` after statements,
real computed output (never a hard-coded conclusion), no dead code or unused imports. Show the program's real output
in the explanation only as recorded (the checker records it; don't predict it).

## Rules

- Only true statements about Loup. Teach the language as specified and as it runs. If a construct the item names does
  not work on the toolchain, don't use it, don't present a workaround as the language's design, and don't mention
  the toolchain, versions, bugs or "limitations" in a row (the checker rejects `loup-bootstrap`, `self-hosted`,
  `known bug`, `not yet implemented`, ...). Record what failed, with a minimal repro, in your notes file instead.
- Items marked **S** in MODE-FEATURES.md get no runnable rows. If you find an S item runs after all, write its rows
  and say so in your report. If a ✓ or ◐ item cannot be demonstrated at all, write no rows for it and report why.
- Never say "Rust" in a row. Never invent APIs; check the stdlib reference (`specs/loup-stdlib-reference-v1_20.md`) and
  the skill's `stdlib.md` before using a module.
- Write only inside `LM/rows/<your mode-dir>/` and your notes file `LM/notes/<your agent name>.md`. Don't edit
  `MODE-FEATURES.md`, `tools/`, other agents' files, or anything in `/home/user/loup`. No git commands. Don't spawn
  subagents.
- Use your scratch directory for experiments; never `/tmp` directly. Run `ulimit -c 0` in shells that run programs.
- Keep `LM/notes/<your agent name>.md` current: your verified-syntax cheat sheet, item status findings (an item
  that runs better or worse than its St. column says), toolchain problems found (each with a minimal repro), and
  which items are done. It survives a context compaction: re-read it when you resume.

## Report

When every item of yours has its rows and every row file checks clean, end with a short report: the rows per item
(and any item without rows, with the reason), the check-mode counts, the items whose state differs from
MODE-FEATURES.md (with evidence), and the toolchain problems found (with repros).
