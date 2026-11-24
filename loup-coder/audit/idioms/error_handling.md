# Idiom rulings: error_handling (auditor: lc-control, 2026-11-19)

## Option / Result method spelling -> snake_case (lead ruling R1)
Superseded my earlier camelCase ruling: `_LEAD-RULINGS.md` R1 makes the snake_case forms normative because the
trusted `loup-bootstrap` rejects the camelCase ones. Rows use `is_some()`, `is_none()`, `is_ok()`, `is_err()`,
`unwrap_or(x)`, `unwrap_err()`, and likewise `map_err(f)` and `and_then(f)`: checked 2026-11-19 with
`loupslot.py bootstrap-run`, `r.mapErr(...)` fails with "no method 'mapErr' on a value of type Result" while
`map_err` / `and_then` run on both toolchains. Batches b0001-b0006 were reverted to snake_case.
Not available on the self-hosted run: `unwrapOrElse` / `unwrap_or_else`, `okOr`, `Result.ok()` -> use `match` or `??`.

## test-then-unwrap
§1-5.7 "`!` versus `unwrap()`": write `!` where absence is a bug; `unwrap()`, `?`, `??` or a `match` where absence
is a condition to handle. `if (o.is_some()) { use(o.unwrap()) }` says the same as a `match` with `Some(v)` and is
rewritten to `match` (or `??` when there is a default). `unwrap()` stays where the row is ABOUT unwrap/UnwrapError,
in tests asserting a known `Ok`, and after a validation step the row is explicitly demonstrating.

## Exceptions vs Result (failure policy)
§1-18 (failures are hard by default; exceptions for runtime faults and broken caller contracts) and §1-18.3
("Result-based errors: typed, recoverable errors ... propagated via `?`"). Following the scripting book's table
(ch10 "Choosing the Right Mechanism"): absent value -> `Option`; malformed input the caller decides about ->
`Result` + `?`; environment failure (`IoError`) -> let it propagate, catch where it can be reported; a caller broke
a rule -> `throw ValueError`/own exception class; "cannot happen" -> `RuntimeError`/`unreachable`.
In `@mode(portable)` / freestanding code there are no exceptions (§1-18 preamble, §3-3.6): `Result` + `?` is the
idiom (§1-5.7 last bullet).

## e.message
`message` is a property of `BaseException` (§1-18.1 "three base properties `message: string`, ..."): `e.message`,
never `e.message()`.

## Walking `cause`
`e.cause` is an `Option` (§1-18.1). Read it with `match e.cause { Some(c) => ..., None => ... }` and cast the payload
with `c as Exception` when only `message` is needed (a cast to the concrete class only when its own fields are read).
A chain walk is `while (true) { match link { Some(c) => {...; link = (c as Exception).cause;}, None => { break; } } }`.
`e.cause.unwrap()` and `while (x.cause.is_some()) { x.cause.unwrap() ... }` are rewritten. In tests:
`expectSome(e.cause, "...")` (debug.assert) checks presence and hands back the payload.

## Section references used in explanations
- No "book ch. N" citations (concurrency_parallelism.md "Citations"): cite the spec. Mapping used: Option/Result as
  built-in enums §1-9.3 (enums §1-9.1); `join()` rethrow / thread results §2-1.8.3; `await` rethrows a failed task
  §1-18.7; spawnBlocking §2-1.9.3; WorkerChannel `receive()` §2-1.10.3; `reads`/`edits`/`takes` parameter verbs
  §3-2.4.9; `modifier` / `safe {}` §3-2.4.11; values copied on bind §1-10.3. "Every list index is checked" carries
  no citation.
- Catch clauses tried top to bottom / a clause matches subclasses: §1-18.5 (not §1-6.9, which is the try/catch/finally
  statement itself; `finally` semantics stay on §1-6.9).
- Chaining with `from` and implicit chaining: §1-6.10. The uncaught report: §1-18.4 specifies that the interpreters
  print `Uncaught <Class>: <message>` plus the stack trace and exit with status 1 (rule EXIT-1), and the runtime's
  report prints the full cause chain (§1-9 area, "prints the full cause chain"). A literal `Caused by:` separator is
  NOT specified, so rows don't quote it.
- Interpolating an exception renders it structurally WITHOUT `stackTrace` (§1-16.4, ruling EXCR-1). Rows never print a
  whole exception object (the self-hosted run still includes the frames) and never claim the trace is in it.
- `spawnBlocking` / `E_BLOCKING_CAPTURE`: §2-1.9.3. `join()` rethrowing: §2-1.8.3.

## Threads in "parallel" rows
A row that says work runs in parallel spawns every handle first and joins afterwards; spawn-then-join-immediately in
one loop iteration is rewritten. (`await spawnBlocking(...)` stays inside the per-item `try`: see notes, the
self-hosted interpreter raises a blocking body's exception at the spawn call.)

## Cross-category alignment (read before b0031)
- Byte scans: `for (i in 0..s.byteLength())` with `s.byteAt(i)` (standard_library_collections #12). Swept
  b0001-b0030 (10 rows); later batches fixed as reached.
- No whole float interpolated on its own (control_flow_logic): data changed so amounts carry a fraction.
- `Thread.spawn`/`spawnWith` inside an `async func` is a compile-time error per §2-1.8.3 (types_data_structures):
  swept the whole category, no occurrences.
- `async main` wrappers are removed EXCEPT around a `for await` loop: §2-1.4 requires an async context for
  `for await`, and top level is not one (the checker rejects it). Kept in b0034 4d3d2dc8.
- A function-typed STRUCT field called directly (`s.run()`) fails on the toolchain ("no method 'run' on a value of type
  Step"); the local binding (`let run = s.run; run()`) stays. Logged in notes.
- Test assertions on a `Result` carrying a list compare `repr` text (agrees with ownership_borrowing): on the toolchain
  `Ok([1, 2]) == Ok([1, 2])` and `([1, 2], 3) == ([1, 2], 3)` are false. Results with scalar/string payloads use
  `expectEq(r, Err(...))` directly instead of `expect(r.is_err())` + `unwrap_err()`.
- Lead ruling R5 (no `??`/`?.` on a `Result`): swept 2026-11-19 over error_handling and control_flow_logic, covering
  `??`/`?.` whose left operand roots in a Result-returning call (stdlib `parse*`/`get*` or a row's own
  `Result`/`Task[Result]` function, through `.map` chains and `await`) or in a Result-typed binding or thread handle. No
  violations. The textual hits (`parseInt(q.get("page") ?? "1").unwrap_or(1)`, `parseInt(env.get("PORT") ?? "8443")?`)
  apply `??` to the `Option` argument and handle the `Result` with `unwrap_or`/`?`, so they comply.
