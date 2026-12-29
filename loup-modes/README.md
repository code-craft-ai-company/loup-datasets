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
| `MODE-FEATURES.md` | The per-mode analysis and the item catalogue: 169 items with ids (`HS-ERR-03`), what to demonstrate, error variations, and the implementation state measured on Loup 1.36.2 |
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
| host.scripted | 347 | 68 | 276 run, 71 reject |
| host.dual | 85 | 17 | 66 run, 19 reject |
| host.native | 111 | 22 | 69 run, 36 reject, 6 none (built and run natively) |
| web.scripted | 61 | 12 | 29 run, 9 reject, 23 none (run as a page in Chrome) |
| web.compiled | 51 | 10 | 33 run, 13 reject, 5 wasm |
| freestanding | 130 | 26 | 88 fs-boot, 39 fs-reject, 3 fs-check |
| portable | 64 | 12 | 37 run, 17 reject, 10 fs-boot |
| optimization | 100 | 31 | 65 run, 29 reject, 6 fs-boot |
| **all** | **949** | **198** | |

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

Writing the rows tested every item against the spec. Where the toolchain disagreed with the spec, the rows teach only
what works and do not describe the gap. The gaps are recorded in `notes/<agent>.md`, each with a minimal repro. The
most significant are listed here.

**Wrong results or unsafe behaviour**
- Native builds do not clear a `weak` reference when its target is released (the interpreter does), and do not
  bounds-check a run-time `buffer` index (`notes/hn.md`).
- Freestanding (`notes/fs.md`):
  - `var q = p` on a `buffer` shares storage with `p`.
  - A buffer of `@repr(C)` structs reads garbage from index 1.
  - A `volatile borrow` of a `@repr(packed)` struct reads the wrong bytes.
  - String `+` builds and yields an empty string.
  - `dict`, `bigint`, `Any` and `async` are accepted in a kernel.
- The freestanding stack report ignores callees in the app module (an 8 KiB `onstack` buffer under a 4 KiB stack
  reports 0% used).
- A block loop under `bounds = "trap"` fails with an internal compiler error (`E_BOUNDS_VERDICT_MISSING`).

**Rules the spec states that are not enforced**
- Using a binding after `consume` is accepted, and so is using a `unique let` binding after pushing it into a list (`notes/hd.md`).
- `E_CAPABILITY_NOT_WEB`: `readText`, `exec` and `io.fs` compile and run in `.lpweb` files on the host (`notes/web.md`).
- A `web.scripted` file may import `host.*` modules.
- A second `@entry` builds without `E_ENTRY_DUPLICATE`.
- `for concurrent` with `@strategy(simd|threadPool)` is not refused in scripts and fails at run time.
- `c[i % m]` in `for concurrent` is not reported as non-disjoint.
- A module-level non-constant `let` is accepted in `host.dual`.

**Specified but not available**
- `decimal`/`bigint` literals; rest and keyword-only parameters.
- `MaybeUninit[T]`, `SharedBuffer`, `ThreadLocal[T]`, `borrow let`, a call-site `excl borrow`.
- The async iterator combinators.
- `__module__`; `with` over `Scoped[T]` in portable code.
- In `const func`: `for` over a range, `match`, and collections.
- Positional struct construction.
- `await group { x = spawn f(); }` with assignments.
- Patterns such as `Some(n)` inside a tuple pattern.
- Printing a union-typed value.

**Not lowered by native builds:** `for concurrent`, `map`/`filter`/`reduce`, `system.text.padStart` and `toBytes`,
`Atomic`/`Mutex` methods on class fields.

**Documentation that disagrees with the toolchain:**
- The web book says `@mode(scripted)` silently runs; it gives `E_MODE_UNKNOWN`.
- The skill says template output is raw; on the host it is escaped.
- The book's worker example treats `receive()` as a value, but it returns an `Option`.
- §1-6.4's block-loop status lags `tasks.md`.

**Performance measurements** (`OPTIMIZATION.md`, "Measurements") were taken on the Stage0 native lane only. Several
contradict the usual expectation and are reported as measured:
- Block loops were slower than plain loops there, because the blk.7/blk.8 optimisations exist only on the
  self-hosted lane.
- `Result` was slower than exceptions on a failure-heavy parse.
- `wrapping` was slower than masking.
