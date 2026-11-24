# error_handling notes (loup-coder)

Binaries: `target/loup-units/loup run x.lpscr` (self-hosted, check `run`);
`PATH=target/loup-units:$PATH loup test --strict dir` (check `test`); `target/release/loup-bootstrap run` (bootstrap-run).
Checker: `python3 -I tools/check_batch.py error_handling bNNNN` from datasets/loup-coder.
Test check: output is `test: 1 passed, 0 failed ...` per FILE, so several `test_*` functions in one file are fine.

## Verified syntax (self-hosted `loup run`)
- `Option[T]`/`T?`, `Some/None`, `Result[T,E]`, `Ok/Err` built in. Methods (snake_case): `is_some is_none is_ok is_err
  unwrap expect unwrap_or unwrap_err map map_err and_then filter flat_map`. (camelCase also accepted by interp but avoid.)
- `x ?? default` works. `x!` works (force unwrap; None -> unreachable panic).
- **`?.` (optional chaining) FAILS to parse in self-hosted loup run** (works in loup-bootstrap). Avoid it; use `.map(...)` or match.
- unwrap on None: UnwrapError "called `unwrap()` on a None value"; on Err: "called `unwrap()` on an Err value: <e>";
  expect(msg): message is exactly msg.
- `expr?` in Result-returning func; From[E] conversion via `class AppError implements From[ParseError] { pub static func from(err: ParseError): AppError }`.
- `attempt expr` inside `try { } catch Err(e) { }` (+ finally).
- Exceptions: `class X : Exception {}` (built-in ctor X("msg")); custom ctor `new(a: string, msg: string) { super(msg); this.a = a; }`.
  `catch (A as e)`, `catch (A | B as e)`, bare `catch { }`, `finally`, `throw X("m") from e;`, `e.cause` is Option[Any]
  -> `match e.cause { Some(c) => (c as Exception).message ... }`. `e.stackTrace` list (StackFrame file/line/column/function).
- `is` and `as?` work: `ex is DbError`, `ex as? DbError` -> Option.
- Interfaces: `interface Describable { func describe(): string; }`, `class X : Exception implements Describable`.
- Interpolating an object prints its fields (`E2(message: "hi", ...)`) - NOT toString(). Call `.toString()`/`.message` explicitly.
- Built-in exceptions: ValueError, TypeError, IndexError, KeyError, IntegerDivisionError("integer division or modulo by zero"),
  UnwrapError, RuntimeError, TimeoutError, IoError(code; runtime-only). `readText(path)` throws IoError code 2.
- Uncaught: prints `Uncaught Cls: msg` + trace (+ `Caused by:`), exit 1 -> use `@@@EXPECT_EXIT 1`.
- `exit(n)` works. `unreachable;` -> "loup: panic: reached an `unreachable` expression", exit 1, uncatchable.
- host.native (.lphc): top-level statements not allowed; write `func main(): void`. `panic("m")` exists there but
  loup run prints the unreachable message instead of m (bug) and it is uncatchable, exit 1.
- `panic` undefined in host.scripted. Use throw RuntimeError / unreachable.
- Threads: `Thread.spawnWith(func() => f(x))` -> ThreadHandle[T], `.join()` rethrows the thread's exception.
  `await spawnBlocking(func() => f(x))` rethrows too. Captures must be Sendable (no class instances).
- async: `async func f(): Task[T]`, `await`, `await group { a = spawn f(); }` (targets declared `var`), exception exits group.
- `with (c = Conn("db")) { }` calls close() of `implements Closeable` even on throw.
- Class `var` fields written in a method need `modifier` method + call inside `safe { }` or `safe func`.
- Structs: `struct R { a: int; func m(): bool { return this.a > 0; } }`, ctor `R(a = 1)`.
- Enums: payload `enum E { A(x: int), B, }` ctor `E.A(x = 1)`; unit-only `enum L { Low; High; }`. Match arms bare names.
- Generics `func f[T](xs: list[Result[T, string]]): Option[T]`.
- list: push, map, filter, length(), contains; NO sorted(), NO len(). dict: get(k)->Option, keys(), entries() -> tuples,
  `d[k]` KeyError. `for ((k, v) in d)` BREAKS at runtime - use entries() + `let (k, v) = e;`.
- string: split, trim, substring(a,b), startsWith, contains, toUpperCase, length(); `str(42)`; no toFixed.
- `from system.text import (parseInt, parseFloat);` -> Result[int|float, string], err "invalid integer: X".
- No getEnv. args() exists.

- **Match arm whose body is an assignment (`Ok(n) => total = total + n,`) does NOT parse in self-hosted**; use
  `Ok(n) => { total = total + n; },`.
- **`attempt` is a keyword** - never use it as a variable name.
- Overriding a parent method needs `pub override func`.
- **A subclass without its own `new` does NOT inherit the parent's custom ctor** (gets the built-in one: first arg
  becomes message, fields None). Always write `new(...) { super(...); }` in subclasses of classes with custom ctors.
- **Escapes (`\"`, `\t`) inside i"..." strings are NOT processed by self-hosted run** (printed literally). Plain "..." ok.
  Use single quotes inside interpolated strings.
- `await group { a = spawn f(); }` fails in self-hosted (`cannot assign 'Task[int]' to 'int'`); works in bootstrap ->
  use `@@@CHECK bootstrap-run` or avoid groups (sequential awaits work).
- Checker flake: `IoError ... .loup-pkg-scan...txt No such file` under parallel load -> just rerun
  (scratchpad bin/chk.sh retries automatically).
- Each row needs `@@@LOUP_TOPIC <noun phrase>` right after `@@@ROW` (checker requires it).

- Reserved words (cannot name things): attempt, from, reads, shared, shares, consume, template, unique, where, final,
  spawn, new, local.
- Closure assigning an outer var needs `nonlocal x;` / module var `global x;`. Block-bodied `func() => { }` fails; use
  `func(): T { ... }`. `if` as expression needs braces. No padEnd; strings no join -> `list.join(sep)`.
- List equality broken in self-hosted (`[1,2] == [1,2]` false; expectEq on lists fails) -> compare repr(...).
- Interpolating Option: Some(v) prints v, None prints ""; interpolating an Err THROWS (RenderError) -> use repr().
- Struct fields assignable only if declared `var`; struct field cannot be a class type (E_STRUCT_CLASS_FIELD).
- Class may implement only ONE From[E] (second `from` rejected) -> use map_err for others.
- A tuple as Result error type breaks `?`; use a struct.
- `unreachable`/`o!` inside try/finally HANGS in self-hosted -> avoid.
- Calling a fn-typed struct field `s.run()` fails; `let f = s.run; f();`.
- Machine load can push programs past the checker's 30s timeout; forks used pre-run scripts
  (scratchpad/error_handling/fork-b/pre.py, fork-c/prerun.py) then reran the checker when load eased.
- Freestanding panic policy: manifest `[build] panic = "halt"|"abort"|"custom"` + `@panic_handler`; no `--panic=` CLI
  flag in 1.25 per the freestanding book.

## Rust topic -> Loup mapping
| Rust topic | Loup counterpart |
|---|---|
| Custom error types | exception classes extending `Exception` (fields + super(msg)); payload enums / structs as `E` in `Result[T,E]`; `From[E]` |
| Error trait implementation | `Exception` base (message/cause/stackTrace) as the "error contract"; subclassing; `implements From[E]`; interfaces (e.g. Describable) for display; `throw ... from` for source() |
| Panic! macro | uncaught exception (exit 1 + trace), `throw RuntimeError`, `unreachable`, `x!`, `exit(n)`; `panic()` only in native/freestanding, `@panic_handler` + `--panic=halt/abort/custom` in freestanding (§3-3.6) |
| ? operator | `expr?` in Result-returning functions, From[E] conversion, `attempt`/`catch Err` (§1-5.7, §1-5.10) |
| Option enum | `Option[T]`/`T?`, `??`, `x!`, methods; `?.` exists in spec (§1-5.6) but not in self-hosted run |
| Result enum | `Result[T,E]`, methods, match |
| unwrap/expect | `.unwrap()`/`.expect(msg)` -> UnwrapError (catchable in scripts); in freestanding a panic (UnwrapNone) |
| memory safety (relationship) | ARC, no null (Option), checked index/keys, ownership verbs, exceptions unwinding with finally/with cleanup |

## Status (2026-11-18)
All 41 batches verified (ok: true), 1227 rows: run 1155, test 69, bootstrap-run 2, none 1. Whole-category diversity
re-check clean. b0002-b0041 written by forks; their notes: scratchpad/error_handling/fork-{a..f}/notes.md.

Post-brief audit (2026-11-18): closure-captures-parameter bug (brief "Known toolchain bugs" #1) - scanned all rows
for a function parameter captured by a closure that shares a name with a top-level let/var/const (top-level `for`
loop variables were tested and do NOT trigger it). 4 rows fixed by renaming the top-level binding: b0022 6e289d8b,
b0025 19e49aa5, b0031 902ecfb2, b0037 4dba2ce5. List `==`: no row compares lists with ==. `chars()`+`toInt()`:
4 rows fixed to use `byteAt(i)` or a digit guard: b0009 a5f2f0b7, b0029 73a86439, b0008 e05220a9, b0030 ed1e8d5d.
All 8 affected batches rechecked ok. Run Loup only via `python3 -I tools/loupslot.py run|bootstrap-run|test`.

## Domains / frames used (keep varying)
b0001: firmware ADC, ISO-8601 duration pkg, backup CLI, log-grep CLI, HTTP handlers, thermostat, code review payroll,
image shards threads, signup API refactor, CSV 50k validate, smart meter, ...

## Toolchain bugs hit
1. `?.` optional chaining does not parse in self-hosted `loup run` (E1001 expected ','); loup-bootstrap accepts it.
2. host.native `panic("msg")` under `loup run` reports "reached an `unreachable` expression" and drops msg.
3. `for ((k, v) in dict)` compiles but throws IndexError "string index 1 out of range" at runtime.
4. Match arm with assignment body does not parse in self-hosted (E1011 expected pattern in match arm).
5. Escape sequences inside i-strings are emitted literally by self-hosted run.
6. Subclass without ctor ignores parent's custom ctor in self-hosted (fields None); bootstrap crashes on it.
7. `await group` spawn-assignment rejected by self-hosted typechecker (Task[int] to int); bootstrap OK.
8. Flaky `.loup-pkg-scan` temp file IoError when several `loup run` run concurrently.
9. Closure capturing a variable named `at` sees the string "at" (fork-a).
10. `as? Exception` on a built-in KeyError cause returns None though `is Exception` is true (fork-a).
11. `unreachable` / `o!` inside try/finally hangs (fork-a).
12. Interpolating an Err value throws RenderError (fork-a/c).
13. List equality false for equal lists; expectEq on lists fails (fork-b/c).
14. Tuple patterns over Options pick the wrong arm: `match (Some(1), None) { (None, None) => ...}` (fork-b).
15. Loop variable captured by a closure breaks when a later module-level var reuses the name (fork-b).
16. Only one From[E] per class (fork-a/b/c).
17. `repr(Ok(()))` prints `Ok(0)` (fork-b).
18. Tuple error type breaks `?` (E_PROPAGATE_WRONG_RETURN) (fork-a).
19. async gen that throws hides earlier yielded values from for-await consumer (fork-a).
20. Match arm block ending in an if-expression yields empty value (both toolchains) (fork-c).
21. Nested i"..." inside an interpolation does not parse (fork-c).
22. Calling a function-typed struct field fails at runtime (fork-c).
24. Async exceptions surface at the call that creates the task, not at `await` (eager bodies); a try around a later
    `await t` misses it (fork-d). Repro: `async func f(): Task[int] { throw ValueError("x"); } let t = f(); try { await t; } catch (ValueError as e) {}`.
25. Match arm whose value is a dict literal parses as a block (E1002 unexpected ':') (fork-d).
26. Enums cannot declare methods or `implements` (fork-f); catch clause cannot name an interface (fork-f).
27. `ExceptionGroup` undefined in 1.25 despite §1-18.1 (fork-f). `throw ... from` only valid as a throw statement.
28. More reserved words: abstract, borrow (fork-e/f).
23. Negative literal patterns (`-1 =>`) do not parse (fork-b); field named `shares` breaks named ctor args (fork-b).

## Embedded rework (portable lib + harness), started 2026-11-18
Rows listed by `python3 -I tools/sweep_embedded.py error_handling` (135 at start). Helpers in scratchpad bin/:
showrows.py bNNNN (print flagged rows), replrows.py <patch> (replace whole row blocks by id prefix),
hostside.py <id8> "<reason>" (insert @@@HOST_SIDE), out.py bNNNN ids... (print verify stdout).
DONE: all 135 flagged rows reworked (2026-11-18): 118 rows now ship a @mode(portable) @@@LIB + host.scripted harness
(or *_test file), 17 rows marked @@@HOST_SIDE (release/flash tools, gateways, simulators, backend services).
sweep_embedded and sweep_toolchain_talk both report 0 rows. Portable-subset facts verified:
- portable allows: enums/structs/Result/Option/match, `?`, `attempt`+`catch Err`, struct `implements From[E]`,
  closures/fn values, `edits` params, `unreachable`, `x!`, `expect("literal")`, string `length()`/`byteAt`/`==`,
  `buffer[int, N]` struct fields (construct: `var b: buffer[int, 5]; return S(field = b);`).
- portable rejects: classes (E_PORTABLE_FEATURE), throw/try/catch exceptions, lists/dicts, list literals,
  interpolation/concat, module var. `attempt` is a keyword (don't name vars that).
- An imported `pub const` from the lib is typed Any in the harness: copy it to a typed local first
  (`let speedId: int = SPEED_ID;`) before using it in list/tuple literals.
- Host buffer index out of range -> IndexError "list index 8 out of range (len 8)".
- Returning string literals from a portable function (match arms => "X") is E_PORTABLE_FEATURE (allocating); use enums. Field name 'safe' is reserved.
- Toolchain: in portable, `a == b` on two string PARAMETERS is rejected as allocating (E_PORTABLE_FEATURE) though the spec allows ==; param vs literal is accepted. Workaround: compare with length()/byteAt. Also a portable function returning a string literal is rejected.

## Audit (lc-control, 2026-11-19)
- Toolchain gap: `xs.enumerate()` (core spec §1-6.8 example `for ((index, item) in items.enumerate())`) -> self-hosted
  `loup run`: "type 'list[string]' has no method 'enumerate'". Index loops kept.
- Accessor spelling: snake_case per lead ruling R1 (`is_some`, `unwrap_or`, `unwrap_err`, `map_err`, `and_then`);
  `loup-bootstrap` rejects `mapErr` ("no method 'mapErr' on a value of type Result"). b0001-b0006 reverted.
- Missing at run time: `unwrapOrElse`/`unwrap_or_else`, `okOr`, `Result.ok()`.
- Toolchain gap: interpolating an exception on the self-hosted `loup run` includes its stack frames (474 chars for a
  one-field class); §1-16.4 ruling EXCR-1 renders an exception structurally WITHOUT `stackTrace`. Rows must not print
  a whole exception object; print `e.message` / fields.
- A `catch` filter naming an interface is rejected ("catch type filter 'Severe' is not a subtype of 'Any'"); catch the
  base class and call the interface method.
- Toolchain gap: the self-hosted interpreter runs a `spawnBlocking` body at the spawn call, so its exception is raised
  there rather than at the `await` (§2-1.9.3). Rows that start several blocking tasks before awaiting them break;
  keep `await spawnBlocking(...)` inside the `try`.
- Toolchain gap: calling a function-typed struct field directly (`s.run()`, `done[i].undo()`) fails on the self-hosted
  `loup run` ("no method 'run' on a value of type Step"); bind the field to a local first.
