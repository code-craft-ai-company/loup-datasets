# loup-modes

A training dataset that teaches Loup **mode by mode**. Each of the seven execution modes (`host.scripted`,
`host.dual`, `host.native`, `web.scripted`, `web.compiled`, `freestanding`, `portable`) gets a catalogue of the
constructs a programmer in that mode must know: syntax variations, data types and error handling. Each item then
gets about five prompt/answer rows, and every row's program was run, built or booted on the toolchain. A separate
section covers the language constructs that make code faster.

It was built to fill the gaps of the two existing sets in this repository (see `ANALYSIS-existing-datasets.md`):
those are 95% `host.scripted`, have no `host.dual` programs or web rows, and never built or booted a freestanding
program.

## Files

| Path | What it is |
|---|---|
| `MODE-FEATURES.md` | The per-mode analysis and the item catalogue: 184 items (13 of them cross-platform seam items, §8) with ids (`HS-ERR-03`), what to demonstrate, error variations, and the implementation state measured on Loup 1.36.2 |
| `OPTIMIZATION.md` | 32 performance constructs (`OP-*`): seams, block loops and SIMD, `for concurrent`, `@vectorize`, compile-time evaluation, ownership, memory layout, concurrency, pipelines, build options. For each: why it is faster, real-world uses in different program types, and measurements |
| `ANALYSIS-existing-datasets.md` | Analysis of `loup-coder` and `rosetta-code`: contents, verification, mode and feature coverage, gaps |
| `data/<section>.jsonl` | The assembled rows, one file per mode plus `optimization`; `data/all.jsonl` has every row |
| `data/stats.json` | Rows, items and check kinds per section |
| `rows/<section>/*.txt` | The row sources (the editable form); `*.jsonl` beside each is the checker's verified output |
| `tools/check_rows.py` | Parses, verifies and assembles rows |
| `tools/fskit_x86_64/` | The freestanding test kit: boot code, serial console, panic handler, linker script, manifest |
| `notes/<agent>.md` | Working notes from writing the rows: verified syntax, item-state findings, toolchain problems with repros |
| `AGENT-BRIEF.md` | The instructions the rows were written under (format, variation rules, checks) |

## Contents

| Section | Rows | Items | Checks |
|---|---|---|---|
| host.scripted | 364 | 71 | 287 run, 77 reject |
| host.dual | 95 | 19 | 74 run, 21 reject |
| host.native | 126 | 25 | 81 run, 39 reject, 6 none (built and run natively) |
| web.scripted | 71 | 14 | 37 run, 11 reject, 23 none (run as a page in Chrome) |
| web.compiled | 61 | 12 | 35 run, 15 reject, 11 wasm |
| freestanding | 140 | 28 | 94 fs-boot, 41 fs-reject, 5 fs-check |
| portable | 69 | 13 | 39 run, 18 reject, 12 fs-boot |
| optimization | 100 | 31 | 65 run, 29 reject, 6 fs-boot |
| **all** | **1,026** | **213** | |

**Cross-platform code with seams.** `MODE-FEATURES.md` §8 gives every mode a seam item (`*-XPL-*`, 13 items, 67
rows, in `rows/<mode>/xpl.txt`). Each teaches the `seam` construct as the way to write code that differs by target:
- a contract stated once, a `default`, and arms on `target.os`, `target.arch`, `target.pointer_width`,
  `build.lane_compiled`, `build.delivery` or `options.*`;
- inline and import arms (a module per operating system or board);
- `seam.member()` fallback, and all the seam diagnostics.

They range from a script's path conventions to a kernel's console and timer per architecture, and a portable library
used from both a script and a kernel. Beyond the checker, the native and cross-OS builds of these rows were run, two
AArch64 kernels were built and disassembled, and the browser rows ran in Chrome. Seams as a performance tool are in
`OPTIMIZATION.md` (`OP-SEAM-*`).

There are no duplicate programs or prompts. Prompts average 33 words, explanations 87 words and programs 31 lines.
Three catalogue items have no rows, because their feature does not run on the toolchain: `HS-TYP-04` (`decimal` and
`bigint` literals), `FS-DBG-01` (debug portals need a debug build the checker does not make) and `OP-CONC-05`
(`SharedBuffer`).

### How the five variations differ

The rows of one item vary along five axes (`MODE-FEATURES.md`, "How to read the item tables"):
- **Prompt form:** a task, a how-to question, a bug report pasting failing code and its real diagnostic, a review or
  refactor request, or a concept question.
- **Domain:** each row of an item uses a different one (payments, firmware, logistics, games, compilers, ...).
- **Data types:** each item rotates through at least three.
- **Outcome:** every item has a success row and at least one error-handling row. That can be a handled failure, an
  uncaught one with its exit status, a panic, or a compile-time rejection showing the real diagnostic.
- **Syntax variant:** each row uses one of the item's alternative spellings.

## Row format

Each line of a `data/*.jsonl` file is one row:

```jsonc
{
  "id": "fs-hw-05-v1",
  "item_id": "FS-HW-05",
  "mode": "freestanding",          // the item's mode
  "entry_mode": "freestanding",    // the @mode of the entry file (a portable row's harness is host.scripted)
  "section": "freestanding",       // data/ file it belongs to
  "instruction": "How do I place a hot function ... ?",
  "files": [{"path": "src/app.lpfree", "content": "@mode(freestanding)\n..."}],
  "explanation": "`@section(\".name\")` on a module-level function ... (§3-3.12) ...",
  "verification": {"check": "fs-boot", "ok": true, "exit": 0, "stdout": "crc32(123456789) = 3421780262\n..."}
}
```

`files[0]` is the entry. Rows with more than one file include every module the program imports (a portable library
beside its harness, a `.lppkg` manifest, `src/` modules). `verification.stdout` is the program's real output.
`reject` rows carry the compiler's diagnostic in `verification.diagnostic`, and `none` rows carry their
`no_check_reason`.

File extensions follow the modes: `.lpscr` host.scripted, `.loup` host.dual and portable, `.lphc` host.native,
`.lpweb` web, `.lpfree` freestanding.

## Verification

Every row was checked by `tools/check_rows.py` on Loup 1.36.2 (`loup-bootstrap`, built from
`code-craft-ai-company/loup` at `2b55bf2c`):

| Check | What ran |
|---|---|
| `run` | `loup-bootstrap run --allow-all <entry>`; the exit status must match, and stdout is recorded |
| `reject` | the same; it must fail and print the expected diagnostic code |
| `fs-boot` | the kernel is built with `--backend llvm` (the kit supplies boot code, console and panic handler) and booted on QEMU x86_64; QEMU's exit device gives the status, the serial console the output |
| `fs-check` / `fs-reject` | the freestanding package must build / must fail with the expected code |
| `wasm` | built with `--target cli` and run under `loup-launcher --run-bare` |
| `none` | not runnable by the checker. Each such row was verified by hand: 6 host.native rows (inline asm, MMIO, C FFI) were built natively and run, and 23 web.scripted rows (DOM, storage, signals, JavaScript interop) ran as real pages in headless Chrome on the browser runtime `loup-rt.wasm` |

The checker also rejects rows whose prose mentions the toolchain's internals. The rows teach the language, not its
implementation.

To re-check a file and reassemble:

```bash
python3 -I tools/check_rows.py rows/freestanding/hw.txt
```

```bash
python3 -I tools/check_rows.py --assemble
```

It finds `loup-bootstrap` and `loup-launcher` under `../../loup/target/release/` (override with `LOUP_BOOTSTRAP` /
`LOUP_LAUNCHER`). `fs-*` rows need `qemu-system-x86_64`. Set `LOUP_SH` to a self-hosted `loup` to compare each `run`
row against it; this was not available when the rows were written, so no row has been compared.

## Findings

Writing the rows tested every item against the reference. Where the toolchain disagreed with it, the rows teach only
what works and say nothing about the gap. Each gap was then reproduced on 1.36.2 (main at `2b55bf2c`) on every lane
that applies: both interpreters, both native compilers, and the QEMU kit for freestanding. Each was checked against
the reference and against the existing issues. The new ones were filed in `code-craft-ai-company/loup` on
2026-12-29. The working notes, with every repro, are in `notes/<agent>.md`.

**Filed (42)**

| Area | Issues |
|---|---|
| Wrong values or unsafe behaviour | loup#4872 (native: `match` expression over a `weak` field keeps the object alive), loup#4874 (native: run-time `buffer` index out of range not caught), loup#4878 (freestanding: string `+` and `dict` build with wrong values), loup#4884 (freestanding: unstored elements of a `buffer` of `@repr(C)` structs not zero), loup#4888 (freestanding: packed `volatile borrow` reads 0, stores lost), loup#4887 (`map`/`map_err` results untyped: wrong assignments compile), loup#4903 (interpreters: `weak` reads a finalized object after `del`) |
| Rules not enforced | loup#4876 (`push` of a `unique let` without `consume`), loup#4880 (freestanding: interpolation, `println`, `bigint`, `async`, `Any` not refused), loup#4892 (second `@entry` in another module), loup#4866 (`E_CAPABILITY_NOT_WEB` never raised), loup#4867 (web modules may import `host.*` modules), loup#4863 (`@strategy(simd\|threadPool)` not refused in scripted modes), loup#4879 (`__main__` guard in web.scripted silently dead), loup#4883 (`noescape` escapes reported as a type mismatch), loup#4899 (`int_var + task` without `await` accepted), loup#4881 (module-level non-constant `let` in host.dual/native: rule or toolchain) |
| Specified but refused or missing | loup#4885 (const evaluator: `for`, `match`, `if` expressions, collections), loup#4893 (variant patterns inside a tuple pattern), loup#4897 (positional struct construction), loup#4901 (portable `Scoped[T]`), loup#4864 (`@strategy(threadPool(threads: N))`), loup#4865 (async iterator combinators), loup#4886 (`Volatile.modify` / `.addr`), loup#4890 (`Volatile.view` bound to a `let` is `Any`), loup#4894 (`MaybeUninit[T]`), loup#4896 (freestanding `del` of a `unique class` does not finalize), loup#4898 (`table[i].f` refused for `@repr(C)` element types), loup#4900 (imported module's top-level statements skipped), loup#4902 (`bool` result of a `borrow` call keeps the borrow) |
| One toolchain only | loup#4889 (Stage0: annotated `let x: bytes` not indexable), loup#4891 (Stage0: `array` methods), loup#4895 (Stage0: union values not printable), loup#4868 (Stage0 Wasm: bit ops on `wrapping uint32` trap), loup#4875 (native: `is_empty()` on `list`/`dict`) |
| Internal error | loup#4882 (freestanding: every block loop under `bounds = "trap"`) |
| Browser runtime and Wasm | loup#4869 (`callJs`: unknown name returns `""`, JS exceptions not catchable), loup#4915 (Wasm: a thread body's exception escapes at the spawn, not at `join()`) |
| Messages and docs | loup#4916 (threads in the web modes and host.scripted: the mode matrix, §2-1.8.5 and the threaded Wasm runtime disagree), loup#4870 (`Uuid.parse` message), loup#4904 (five diagnostic texts and codes), loup#4871 (books, skill and core volume disagree with the toolchain) |

**Already filed:** loup#4856 (`Atomic`/`Mutex` fields natively), loup#4857 (`Volatile` handle in a `let` is a copy),
loup#4845 (web.compiled cannot import the stdlib), loup#4841 (use after `consume`), loup#4840 (non-disjoint index in
`for concurrent`), loup#4838 (path dependencies), loup#3525 (`map`/`filter`/`reduce` natively), loup#3379
(interpolation in Wasm), loup#3103 (web book `await group` listings).

**Not filed:**
- **Known gaps:** the reference's own status notes already list `decimal`/`bigint` literals, rest and keyword-only
  parameters, `__module__`, `ThreadLocal[T]` (deferred), `borrow let`, `SharedBuffer[T]`, `ExceptionGroup` in a
  `catch`, `PanicSource`, and `del` of an ARC binding with other references.
- **By the reference:**
  - a freestanding `var q = p` of a buffer is a view (§3-3.17b);
  - `exit()` raises `SystemExit`, so it does not diverge;
  - `nonlocal` takes one name;
  - a `let`-bound list may be mutated;
  - `x = spawn f()` in `await group` needs `x: Task[T]`;
  - Stage0's native lane does not compile builtin bodies such as `padStart`;
  - `__name__` guards in host.dual are `E_TOPLEVEL_CONTROL_AOT`.
- **Did not reproduce:** the freestanding stack report (the buffer in the original repro was optimised away).

**Performance measurements** (`OPTIMIZATION.md`, "Measurements") were taken on the Stage0 native lane only. Several
contradict the usual expectation and are reported as measured:
- Block loops were slower than plain loops there, because the blk.7/blk.8 optimisations exist only on the
  self-hosted lane.
- `Result` was slower than exceptions on a failure-heavy parse.
- `wrapping` was slower than masking.
