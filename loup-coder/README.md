# loup-coder

12,000 instruction / code / explanation rows for the Loup language, built row for row from the
[Convence/Rust-Coder](https://huggingface.co/datasets/Convence/Rust-Coder) dataset. Each source row's
instruction was used as a template: its topic, kind, adjective and context were mapped to a question a Loup
programmer would ask, and the answer was written against the v1.20 language and stdlib specifications in
`specs/`. Every program was run (or tested) on the Loup toolchain and its output recorded.

| Split | Rows |
|---|---|
| `train.jsonl` | 10,800 |
| `validation.jsonl` | 1,200 |

The splits are the source dataset's. All 12,000 instructions are distinct.

## Row format

| Field | Meaning |
|---|---|
| `id` | UUIDv5 of the source row id |
| `instruction` | The question or task, about Loup |
| `code` | The answer's code. When a row has a library, both files under `# file:` headers |
| `files` | The same code as a list of `{path, content}` |
| `explanation` | Why the code is the answer, with `§V-N.M` spec references |
| `category` | One of the source's 10 categories |
| `topic` | The Loup topic of this row |
| `rust_topic` | The source row's topic (68 distinct) |
| `kind` | The instruction kind (10 kinds, e.g. `explain_goal`, `write_snippet`, `unit_test`) |
| `metadata` | The source row's `adjective`, `context`, `verb`, `source_id` and `source_instruction` |
| `verification` | `check` (`run`, `test`, `bootstrap-run`, `none`), `file_ext`, `exit`, `stdout`, and `no_check_reason` / `host_side` where they apply |

Rows per category: Ownership & Borrowing 1,733; Types & Data Structures 1,601; Error Handling 1,227; Standard
Library & Collections 1,226; Control Flow & Logic 1,195; Functions & Methods 1,110; Cargo & Tooling 1,081;
Concurrency & Parallelism 1,051; Unsafe & FFI 904; Macros & Metaprogramming 872.

Execution modes: `host.scripted` 11,435 rows, `host.native` 457, `freestanding` 108. 1,007 rows are a
`@mode(portable)` library plus a host harness: the form used for embedded and firmware questions, where the
library is what the device would compile and the harness stands in for the hardware.

## How rows were verified

- `run` (11,195 rows): the program ran under `loup run`; `stdout` is what it printed.
- `test` (741): the file ran under `loup test --strict`.
- `bootstrap-run` (61): the program ran under the Rust bootstrap compiler.
- `none` (3): not runnable under the checker; `no_check_reason` says why.

25 rows exit non-zero on purpose (the row is about an exit status or an uncaught failure).

## What to know before relying on `verification.stdout`

- **Timing rows.** About 350 rows measure time. Their recorded numbers are one sample and differ on every
  run; a re-run can change which variant came out faster. Their explanations don't claim a specific outcome.
- **Calls into C.** An `extern native` call cannot execute under `loup run`. Rows about calling C carry the
  real declaration and real binding code, which is type-checked, and run a pure-Loup stand-in behind an
  interface; the explanation says so.
- **Freestanding rows** are run on the host as a compile check; the device is not simulated.
- Paths of the machine that recorded the output are removed, so a test row shows `PASS  name_test.lpscr …`.

## The audit

After the first pass, every row was audited by an agent that had not written it, against three checks: the
instruction is a question about Loup, the explanation is true of Loup and of the recorded output, and the
code is the pattern the specification's own examples use. 5,341 rows were changed and 6,659 were left as they
were. The per-batch logs are in `audit/<category>/`, the idiom rulings in `audit/idioms/`, and the toolchain
and specification gaps found along the way in `notes/`.

| Category | Rows | Changed |
|---|---|---|
| cargo_tooling | 1,081 | 472 |
| concurrency_parallelism | 1,051 | 637 |
| control_flow_logic | 1,195 | 331 |
| error_handling | 1,227 | 582 |
| functions_methods | 1,110 | 515 |
| macros_metaprogramming | 872 | 298 |
| ownership_borrowing | 1,733 | 781 |
| standard_library_collections | 1,226 | 414 |
| types_data_structures | 1,601 | 590 |
| unsafe_ffi | 904 | 721 |

Rows teach the language as specified. Where the toolchain differs from the specification, the row avoids the
difference and does not mention it.

## Rebuilding

```bash
python3 -I tools/make_batches.py                       # raw/*.json -> batches/
python3 -I tools/check_batch.py <category> bNNNN       # out/<category>/bNNNN.txt -> .json, .verify.json
python3 -I tools/assemble.py progress
python3 -I tools/assemble.py build                     # train.jsonl, validation.jsonl, stats.json
```

`tools/loupslot.py` limits concurrent `loup` processes; `tools/reformat_rows.py` lays out crammed code;
`tools/sweep_toolchain_talk.py` and `tools/sweep_embedded.py` re-run two of the checker's rules over a
category.
