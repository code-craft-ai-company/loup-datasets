# Idiom rulings: concurrency_parallelism (auditor: lc-unsafe, 2026-11-19)

Each ruling cites the normative section. "Runs" = checked with `tools/loupslot.py run` on the self-hosted toolchain.

## safe { } and modifier calls
- `modifier` calls on a **synchronized** receiver need NO safe context: §3-2.4.11 "`modifier` on `synchronized`
  receivers. No safe context required — the runtime lock provides exclusivity dynamically (§3-2.4.13)". Same for
  `unique` receivers. Runs: calling a synchronized `modifier` at top level and inside a thread closure with no `safe {}`.
- `safe { }` (or a `safe func`) IS required for a `modifier` call, or a direct external write to a `pub var`
  field, on a plain ARC class instance (§3-2.4.11 call-site invariant, §3-2.4.12).
- Ruling: remove `safe { }` wrappers whose only modifier calls are on synchronized/unique receivers; correct
  explanations that say synchronized-class callers "must wrap calls in safe {}".

## Index loops vs enumerate
- Spec form: `for ((i, x) in xs.enumerate())` (§1-6.8 Destructuring; §1-5.2 Comprehensions example).
- TOOLCHAIN GAP: `list.enumerate()` is "no method" on the self-hosted toolchain. Keep `for (i in 0..xs.length())`
  loops; do not mention the gap in rows.

## Exception message
- `message` is a field: `pub let message: string` (§1-18.1). Write `e.message`, not `e.message()`.

## Option / Result predicates
- SUPERSEDED by lead ruling R1 (_LEAD-RULINGS.md): built-in Option/Result methods are snake_case
  (`is_some()`, `is_none()`, `is_ok()`, `unwrap_or()`). All camelCase uses in this category were converted
  (2026-11-19) and logged in the batch files.
- Prefer `match`, `??` or `?` over test-then-`unwrap()` where they say the same thing (§1-3.7 Operators:
  "Open the option first — `o.unwrap()`, `o ?? default`, `match`").

## Async / threads (Volume 2)
- Calling an `async func` starts the task immediately (§2-1.1); start several, then `await` each, to overlap waits.
- An async task may not call `Thread.spawn` directly (§2-1.8.3 "Interaction with async/await"); from async code
  use `spawnBlocking` (§2-1.9.3) or `ThreadPool.run` (§2-1.8.4).
- In `host.scripted` (and the self-hosted interpreter) thread bodies run at the spawn site; fan-out-then-join is
  correct, overlap is absent (§2-1.8 preamble, §2-1.8.3 implemented surface). Explanations must not claim a
  scripted program's output shows parallel speed-up or a particular interleaving; output that would depend on
  thread timing on a real multi-threaded target must not be described as fixed.
- `Mutex`/`RwLock`/`Atomic` values are `int` in the implemented surface (§2-1.8.2); use a `synchronized class`
  for other shared state.

## Script structure
- `host.scripted` files may run top-level statements (§1-2.1). A `func main()` + `main();` wrapper is
  acceptable when it keeps the program's working bindings local (avoids module-level names that closures or
  helpers could capture by accident); it is not required.

## Logical operators
- `and` / `or` / `not` are canonical; `&&` / `||` / `!` are legal but non-canonical (lint `symbol-logical-ops`)
  (§1-3.7 Operators, "Canonical style"). Rewrite symbol forms in code and in quoted code in instructions.

## ThreadPool.run
- `run` returns `Task[T]` (§2-1.8.4); await it from async code. Using its result as a plain `T` in synchronous
  code relies on the interpreter's resolved-task passthrough and is not the specified API.

## synchronized classes: reads
- §3-2.4.13: "Non-modifier methods. Do not acquire the lock. Verified read-only by the compiler. Callable from any
  context." TOOLCHAIN GAP: the self-hosted checker rejects a non-modifier read of a `var` field in a synchronized
  class (`E_MODIFIER_REQUIRED`). Keep reads as `modifier` methods (they then read under the lock, a consistent
  snapshot) and never explain it as a language rule ("reads must be modifier").

## Sentinels
- Absence is `Option[T]`, failure is `Result[T, E]` or an exception; replace "" / -1 sentinels for "no value" /
  "no error" when the row's code is otherwise idiomatic (§1-3.7 Option operators).

## Constructors
- `new(...) { ... }` is the constructor form; §1-18.2 calls `func constructor(...)` "the legacy" spelling.
  Rewrite `func constructor(` to `new(` (a mechanical pass did this for the whole category on 2026-11-19).

## Script workers
- Spec API: `ScriptWorker[M].spawn(path)`, `WorkerChannel[M]` (§2-1.10.2, §2-1.10.3). TOOLCHAIN GAP: not bound;
  the toolchain's `spawnWorker(path)` works. Keep `spawnWorker` (the form that runs) but describe it as following
  the §2-1.10.2 worker model, never as the name §2-1.10.2 defines.

## Citations for locks
- Per-instance locking of `synchronized` classes is §3-2.4.13; `implements Sendable` / capture rules are §2-1.8.1.
  Many rows cited §2-1.8.1 for the lock itself: fix to §3-2.4.13.

## Records and pairs
- Fixed-shape pairs/records are tuples (destructured: `for ((a, b) in xs)`, `let (a, b) = f()`) or structs, never
  `list[...]` indexed by position (`p[0]`, `p[1]`). Success-or-failure outcomes are `Result[T, string]`, not
  `ok: bool` + `detail: string`.
- `drain()`-named methods must clear what they return (several returned the list without clearing).

## Actors
- Spec `Actor[M]` (§2-1.6) is not bound on the toolchain (logged in notes). Actor-style rows keep a synchronized
  inbox; topics/rows must not say "planned".

## Timing
- Printing shared state right after `Thread.spawn` (before join), arrival order of group children, or which thread
  wins a race is scheduling-dependent: remove such prints or state that the outcome varies on a parallel build.

## Citations
- Never cite "native book chNN", "Volume 1 enums", "(§1 interfaces)" or "Testing reference" bare: cite the spec
  section (§3-2.4 ARC, §1-10.3 struct/collection values, §1-11.1 interfaces, §1-9.4 exhaustive match, testing
  reference §23.1).
- Never quote diagnostic message text in code comments; name the code (`# Rejected with E_...:`).
