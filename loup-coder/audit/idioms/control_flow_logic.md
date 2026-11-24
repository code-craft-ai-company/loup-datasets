# Idiom rulings: control_flow_logic (auditor lc-errors)

- **Index loops vs `enumerate()`**: the spec's form is `for ((i, x) in xs.enumerate())` (§1-6.8 "In loops",
  §1-5.2 comprehension example). It does NOT run on the self-hosted toolchain (`type 'list[string]' has no method
  'enumerate'`), so per the audit brief index loops `for (i in 0..xs.length())` stay; logged as a toolchain gap
  in notes/control_flow_logic.md. Rows must not claim Loup lacks enumerate.
- **`global x;`**: required only inside a CLOSURE (lambda or nested function) that assigns a module-level `var`
  (§1-7.3 "global and nonlocal declarations", compiler's rule loup#773). A module-level function or method
  assigning a module `var` needs no `global`: drop it there. Prefer passing state as a parameter / returning it
  where the row is about logic rather than about module state.
- **`//`**: floor division (toward -inf); `/` on ints truncates toward zero (§1-5.1 arithmetic, §1-4.1.1 Division).
  For non-negative operands they agree; either is correct. Explanations must not call `//` a comment or claim
  `/` floors. Prefer `//` only where negative operands matter or floor semantics is the point.
- **`while (true)`**: Loup has no `loop` keyword (§1-3.4 keyword list, §1-6.4 Loops); `while (true) { ... break; }`
  is the form. Text must not mention a `loop` keyword.
- **int overflow**: `int` arithmetic is CHECKED (NumericOverflowError), never wrapping (§1-4.1.1 Checked
  arithmetic). Rows must not teach that `int` wraps.
- **`e.message`**: property, not method (§1-18.1).
- **Option/Result methods**: rows use the snake_case methods the toolchain runs (`is_some`, `unwrap_or`);
  prefer `match` / `??` / `?` over test-then-`unwrap()` unless the row is about unwrap.

## Cross-category alignment (read 2026-11-19, before b0009)
- Lead rulings R1 (snake_case Option/Result methods) and R2 (collection `==` is identity by design, §1-5.1) apply;
  this file's snake_case ruling already agrees.
- Threads in scripted rows: explanations never claim a speed-up or an interleaving, and never mention "the
  interpreter"; they state that the result is independent of scheduling (agrees with concurrency_parallelism).
- External text to int: `.toInt()` is fine after the row validates the characters; otherwise prefer a
  `Result`-returning parse (agrees with standard_library_collections #10).
- Capture-collision workaround (agrees with types_data_structures): never rename a parameter (`xArg`) to dodge
  the closure/top-level name collision; rename the top-level binding instead. Swept b0001-b0040 for `[a-z]Arg\b`.
- `safe {}` around calls on a `unique class` receiver is removed: "`modifier` on `unique` receivers. No safe
  context required" (§3-2.4.11). Explanations must not claim those calls need `safe`. (Agrees with
  functions_methods, ownership_borrowing, concurrency_parallelism.) Applied category-wide (58 rows) in one pass;
  each batch log records its rows.
- `await` inside a comprehension is allowed in an async context (async comprehensions, §1-5.2); rows must not
  claim otherwise. Sequential awaits in a loop are sequential; do not describe them as overlapping.
- Whole floats at top-level interpolation print without `.0` on the toolchain (spec keeps `.0`, core §1-16 / repr
  table). Rows change data so no whole float is interpolated on its own, and never describe the gap.
- Scripted mode's single-threaded thread backend is SPEC (§2-1.8 preamble: bodies run at their spawn site, no
  overlap). A row may state that with the citation ("scripted mode runs thread bodies at their spawn site, §2-1.8");
  it must not say "the interpreter" or "today". Rows already reworded to "independent of scheduling" stay as they are.
- `match` exhaustiveness: E_MATCH_NONEXHAUSTIVE is compile-time for enums/unions (§1-9.4); a literal match
  (strings, ints) without `_` compiles and throws `MatchError` at run time (verified). Rows may state either fact.
