# macros_metaprogramming audit summary

Auditor: lc-tooling, 2026-11-19. All 30 batches read row by row (b0030 holds 2 rows), each next to its source
row and recorded output; every batch re-checked with `tools/check_batch.py` after its fixes (30 of 30 ok,
nothing stale).

## Totals

| | rows | ok | fixed | flag |
|---|---|---|---|---|
| all batches | 872 | 574 | 298 | 0 |

Per check (a fixed row counts once for each part it changed):

| check | rows changed |
|---|---|
| instruction | 122 (+1 topic-only fix) |
| explanation | 193 |
| code | 240 |

No row was flagged: every Rust topic (attribute, declarative, derive, function-like, procedural macros) had an
honest Loup counterpart: `macro`/`quote` (§1-17), user decorators (§1-7.6), struct built-ins and interface
default methods for derive, `const func`/`if const` (§1-7.1, §1-6.2), template fences (§1-16) for code
generation, and generic functions and types (§1-12, §1-8.10).

## Recurring problems, most frequent first

Counts are approximate (one fix can fall under two headings).

1. **A macro where a function would do (~110 rows).** Many `foo!` macros were an immediately called function
   inside a `quote`, a one-line wrapper around a function call, a push into a registry list, or a type-taking
   macro (`par_map!(T, ...)`, `both!(A, B, ...)`, `dbg!(T, ...)`). Those became plain functions, generic
   functions or types (`parMap[T, R]`, `both[A, B]`, `struct Envelope[T]`), list literals for registries,
   and decorator-style higher-order functions for wrappers. Where the source topic was "a macro for X", the
   instruction now asks whether a macro is the right tool, and the explanation says what a macro would have to
   do to earn its place (bind a caller-named variable, return or `continue` in the caller, keep an argument
   unevaluated, declare names, splice a type into a signature, initialise a `const`). Macros that do one of
   those were kept.
2. **3+ part `+` concatenations (~60 rows)** rewritten as i-strings. Plain strings stay where the text needs
   `\"` or `\n`, and `+` inside a `quote` was left alone.
3. **Wrong or missing § citations (~35 rows).** The most common were §1-8.10 (Generic Classes) cited for
   generic functions (§1-12), §2-1.9 (async executor) cited for `Thread.spawnWith` (§2-1.8), §2-1 for
   `atomic {}` (§2-1.7), §1-8 for the safe-context rule (§3-2.4.11–12), §1-9 for generics, and §1-18.1 for
   user exception classes (§1-18.2).
4. **Toolchain-state wording and bug-shaped code (~30 rows).** Examples: "today", "the current evaluator",
   "an earlier version was rejected", "the const evaluator cannot run `push`", and remarks about joining
   quote characters with `+`. On the code side, CSV, JSON and Prometheus output used single quotes to dodge
   the i-string escape bug, and a template built `"` through a `{$ q $}` variable. Each was rewritten to the
   spec form, and real gaps went into notes.
5. **contains-then-index and test-then-`unwrap()` (~25 rows)** -> `d.get(k) ?? default` (lazy right side,
   §1-5.6) or `match d.get(k)`.
6. **Push loops and literal tables (~25 rows)** -> comprehensions (`[0 for _ in 0..N]`), annotated where a
   later binding would otherwise lose the element type.
7. **Text disagreeing with the code or output (~20 rows).** Examples: an explanation promising a `match`
   where the code used `== None` + `unwrap`; a "decode confirms the round trip" over output that printed
   `false` (list `==`); a claimed `cause` that was never set; "generated accessor validates the length" with
   no check in the code; a JSON key that did not match the instruction; and hard-coded conclusions printed as
   literals ("0 new lists", "buffers ever created: 2").
8. **Unsupported cost claims (~20 rows).** Explanations called a macro "zero-cost" or "no call" while its
   body was an immediately called function. Others claimed SIMD mapping, "direct jump" lowering, "fastest",
   "no hidden allocation" or GC behaviour, none of which the spec states.
9. **Character codes via `chars()` + `char.fromString(...).toInt()` (~11 rows)** -> `s.byteAt(i)` over
   `0..s.byteLength()`. One "hash" added `ch.length() * 31`, so it only hashed the length, and another put
   every user in bucket 33.
10. **Decorator and annotation claims (b0001–b0004).** Text said `@name` is "ignored" or that "decorators can't
    be used". Every `@name` outside the §1-8.8 table is a user decorator (§1-7.6), so the text now says so.
11. **Splices inside struct/class bodies (3 rows).** §1-17: "the body of a class, struct, enum or interface
    holds no splice position". `span_type!`, `sensor_kind!` and `envelope!` spliced field types; they were fixed
    (fixed fields or a generic struct).

Also fixed:
- Captured-name collisions that silently disabled a test path (f933a05c).
- Functions named `quote` (a macro keyword).
- Snake_case function names.
- Dead code (`+ 0`, unused accumulators).

## Idiom rulings (audit/idioms/macros_metaprogramming.md)

- A macro is used only where a function will not do (§1-17, §1-12); instructions that ask for such a macro
  are rewritten to ask whether a macro is the right tool.
- Type and declaration bodies hold no splice positions (§1-17 name-splice rule); varying field types use a
  generic type.
- Async failures surface at the `await`; rows do not wrap the task-creating call or claim it "can fail eagerly".
- Collection `==` is identity (§1-5.1, lead ruling R2); rows compare element-wise.
- Option/Result accessors are snake_case (lead ruling R1); this category only uses `unwrap_or`.
- Struct locals are declared as `var q: S;` (§1-6.2, §1-10.1.1, §3-3.17b).
- Decorators are applied explicitly; field annotations are not a Loup feature.
- Per-build selection: `const` + `if const`, or `[options]` + `--option`.
- Index loops stay because `enumerate` is a toolchain gap.
- Defaults use `get(k) ?? d`.
- Byte scans use `byteAt` over `byteLength()`.
- Fixed-length lists are built with comprehensions.

## Toolchain gaps found (logged in notes/macros_metaprogramming.md)

1. `list.enumerate()` is missing (spec §1-6.8): "type 'list[string]' has no method 'enumerate'".
2. A `const func` that builds a list (spec §1-6.2 allows collections) gives `E_CONST_NOT_EVALUABLE`, and so
   does a `const` list literal of const-func calls.
3. A `const func` body with nested parenthesised operator expressions (`((n << 1) & 15) ^ 3`) gives
   `E_CONST_NOT_EVALUABLE`; the same steps bound with `let` evaluate.
4. An unannotated binding of a comprehension, re-bound (`let ys = xs`) or bound inside a macro expansion,
   loses its element type ("type 'Any' cannot be sliced").
5. A block-bodied `match` arm whose tail is an `if` expression yields an empty value; a direct
   `Pat => if (...) {...} else {...}` arm works.
6. Splices inside a struct body are accepted although §1-17 forbids them.

Known bugs avoided as before: i-string escapes, tuple-of-enum `match`, closure capture of a parameter that
shares a top-level name, and async lambdas.

## Count sweep (2026-11-19)
Every instruction and explanation sentence with a stated count (number words and digits before a noun) was checked against the code and the recorded stdout. 8 mismatches found, in 8 rows over 8 batches (b0003, b0007, b0014, b0019, b0023, b0024, b0026, b0028): 5 fixed in the text, 2 fixed by adding the missing code (b0019 aaab510f `bswap32Hand`, b0026 61395501 the 64-slot buffer) and 1 explanation claim ("all three give the same results") narrowed to what the output shows. Each batch log has a "count sweep" section. Counts that describe the asker's existing codebase (for example "40 internal endpoints") were left as scenario scale. All touched batches re-checked: 30/30 ok.

## R5 check (2026-11-19)
No `??` or `?.` on a `Result`: 0 violations. All 49 `??` sites take an `Option` (see audit/idioms/macros_metaprogramming.md).
