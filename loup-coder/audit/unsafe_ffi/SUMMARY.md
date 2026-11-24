# unsafe_ffi audit summary

Auditor: second agent (category taken over from lc-unsafe). Every row of b0001–b0031 was read; every batch
re-checked with `tools/check_batch.py` (all ok, 0 problems) and logged in `audit/unsafe_ffi/bNNNN.md`.

## Totals

| | rows |
|---|---|
| rows audited | 904 |
| ok (no change) | 183 |
| fixed | 721 |
| flagged | 0 |

Fixed rows by check (a row can count under more than one):

| check | rows fixed |
|---|---|
| 1. instruction | 1 |
| 2. explanation | 166 |
| 3. code | 629 |

The instructions held up: the Rust topics (static mut, unions, unsafe functions/blocks, FFI) were already mapped to
real Loup counterparts (module state and `Atomic`/`synchronized`, union types and payload enums, `@unsafe` claims
and `unsafe("…")` regions, `extern native`, overlays, `Volatile`). Almost all the work was in the code and in
explanations that described code or output that wasn't there.

## Recurring problems, by frequency (keyword counts over the logs; approximate)

1. **`func main()` + `main();` wrapping a `host.scripted` file** (518 rows): unwrapped mechanically. Nine
   rows keep a named function, because a function reading a module-level buffer fails on the interpreter;
   the function has a descriptive name, not `run`.
2. **`e.message()` called as a method** (135 rows): changed to `e.message` (core §1-18.1).
3. **Freestanding explanations saying "the program/device prints"** (89 rows): changed to "the program's
   `main`, run on the host as the compile check, …" (core §1-2.6 has no `main` in freestanding;
   compilation §3-3.17b, hosted lanes).
4. **Statements crammed onto one line** (≈75+ rows: multi-statement bodies, one-line try/catch and match
   statements, whole functions on one line): split. A category-wide sweep removed the last one-line try/catch.
5. **Test-then-`unwrap()`** (≈60 rows): changed to `match`, `??` (Option) or `.unwrap_or()` (Result).
6. **`toInt()` on external text with failure guessed from `n == 0`** (≈30 rows): changed to
   `system.text.parseInt` (a `Result`). In several rows this fixed an explanation that claimed rejection the code
   did not do.
7. **One-shot `async func run()` wrappers** left by the main() unwrap (11 rows): unwrapped to top-level `await`.
8. **`if (CONST)` described as zero cost / "compiled out"** (9 rows): changed to `if const` (core §1-6.3).
9. **`extern native` declarations held only in comments in a scripted file** (8 rows): changed to
   `host.native`, with the real declaration (it type-checks) and a labelled stand-in for the call.
10. **Explanation disagreeing with the code or the output** (≈10 rows): for example a "rejected"
    descriptor that wasn't, an explanation naming functions that don't exist, a 3-4-5 triangle's bounding box
    reported as 4, or an asm block with no operands that always returned 0.
11. **`@repr` in `host.scripted`** (7 rows): §3-3.10 makes this `E_REPR_NOT_NATIVE`; changed to `host.native`
    with `main()`.
12. Smaller items: `global` in module-level functions (4 rows); wrong section citations (§1-4.7 for `as?`,
    §3-2.6 for C layout, §1-6.10 for `with`, and others); dead code and unused parameters or fields; `@field(length:)`
    changed to the spec's `len:`; asm jumps without operand bindings; a lock guarding a dummy int while the real
    data sat in a global (rewritten as a bitmask held in the lock); and lock limitations presented as design
    ("lock cells hold integers").

## Idiom rulings (`audit/idioms/unsafe_ffi.md`)

1. `e.message` is a property (core §1-18.1).
2. No `main()` wrapper in `host.scripted` (core §1-2.6).
3. Freestanding keeps `main()` only as the interpreter compile check, and its wording never says the device
   prints. Layout and FFI rows without a board are `host.native`. `@repr` in scripted/dual is
   `E_REPR_NOT_NATIVE` (§3-3.10).
4. Option/Result methods are snake_case, per lead ruling R1. I had first ruled camelCase; the few rows converted
   to camelCase were converted back. Prefer `match` / `??` over test-then-unwrap.
5. Use `if const` for `const` feature switches (§1-6.3).
6. No one-shot async wrapper; top-level `await`. Agrees with standard_library_collections #11.
7. `global` only inside closures (§1-7.3). Agrees with functions_methods, control_flow_logic and cargo_tooling.
8. Parse external text with `parseInt`. Agrees with standard_library_collections #10.
9. Lock cells hold `int` (§2-1.8.2 implemented surface). Rows pick integer-shaped guarded state and never explain
   the limitation as design.
10. `??` is for `Option` only; a default for a `Result` uses `.unwrap_or(d)`.
11. An `extern native` declaration is written as code (`host.native`) with a labelled stand-in, never as a comment.

No ruling conflicts with another category's file.

## Toolchain gaps and bugs found (details and repros in `notes/unsafe_ffi.md`)

- `xs.enumerate()` unsupported, so index loops stay.
- `__execmode__` is undefined.
- A function-local hosted `buffer` is not re-zeroed per call (§3-3.17c).
- A function reading a module-level `buffer` fails with "unsupported instruction".
- A top-level var named like a captured loop variable breaks the closure.
- `for await` is rejected at the top level of a script, though a plain top-level `await` works.
- Hex integer literals used as `match` patterns never match.
- `RwLock` / `Mutex` accept only `int` cells (as documented).
- The checker accepts things the spec forbids: `@repr` in `host.scripted`, `??` on a `Result`, and an element
  write to a `let` list.
