# hs-b notes (host.scripted: ERR, OOP, CON, IO, MOD, TPL, OPT)

Checker runs `loup-bootstrap run --allow-all` in a fresh temp dir (stdout recorded).

## Verified syntax (loup-bootstrap 1.36.2)
- `catch (A | B as e)`, bare `catch {}`, `catch Err(m)` after `attempt`; `throw X("..") from e`; `e.cause` is `Option[Any]` -> `c as Exception`.
- Exception subclass with fields: `new(message: string, line: int) { super(message); this.line = line; }`; `println(e)` -> `ParseError(message: "...", cause: none, line: 3)`.
- `IoError.code`, `CapabilityError.capability`.
- `io.proc.narrow(AuthoritySet().allow("proc"), None)` gives up the rest; later `writeText` -> CapabilityError (fs). `runtime.has("fs")`.
- `await group { let a = spawn f(1); total = (await a) + ...; }` -- spawn binds a Task (D22); `x = spawn f()` to an int var is an error now ("cannot assign 'Task[int]' to 'int'").
- `TaskGroup.collect(items, async fn)` exists (prelude).
- `synchronized class`: a method READING a var field must be `modifier` (E_MODIFIER_REQUIRED) -> calls in `safe {}`.
- `spawnWorker(path)` -> worker `receive()` is `Option[Any]`; match Some/None.
- `spawnBlocking(f)`: exception thrown inside surfaces at the call (eager); keep call+await inside one `try`.
- sync.channel: `send` after close -> ClosedChannelError "send on a closed channel"; `trySend` -> bool; `tryRecv` Option.
- `Hashable` needs `hashCode(): int`.
- `dynamic class`: `obj!{name}`, `obj!{"a-b"}`, `hasField`, `fieldNames()`; missing -> KeyError.
- weak: parent created in a function and released at return -> `leaf.parent?.name ?? ".."` gives fallback. (`del p` on a `var` did NOT release the weak target.)
- portable modules reject float (E_PORTABLE_FEATURE).
- `from x import (f) prefer compiled;` accepted.
- html fence escapes values (attribute quotes too); `| raw` inserts as-is; `| escape` in an html fence is E_HTML_ESCAPE_FILTER.
- template names resolve lexically; `render({"k": v})` does not supply names.
- block loop: `for (block in data by 4) {..} tail (rest) {..}`; block is `buffer[T, N]` (no `.len()`).
- io.path.splitExt -> list ["a/b.tar", ".gz"]; walk -> relative paths.
- Uuid.parse bad -> UuidError; Date.fromIsoformat bad month -> ValueError "Invalid month: 13. Must be 1-12".
- net.http parseRequest is lenient (garbage -> GET /).

## Status / findings

## Toolchain problems

## Done items
- ERR (HS-ERR-01..10): 50 rows written, check clean (2026-12-29).
- Finding: `c?.email` where email is `string?` gives `Option[Option[string]]` (spec-conformant, M-1a-2); flatten with `?? None`.
- Finding: `E_THROW_NON_ERROR` message says "must extend Error" (class is `Exception`).
- Finding: numeric mismatch prints bracket `error[E_OPERATOR_MISSING]` with message `E_NUMERIC_TYPE_MISMATCH: ...`.
- Finding: core.random intRange(lo, hi) is hi-EXCLUSIVE; the skill's stdlib.md die example intRange(1, 6) never yields 6.
- OOP (HS-OOP-01..10): 51 rows, check clean.
- Finding: `obj!{name}` takes the literal identifier; computed names need `getField(name)` / `setField(name, v)` (spec §1-8.7 Dynamic interface). `obj!{kv[0]}` is a parse error.
- Finding: E_MOVE_OUT_OF_BORROW cannot be shown in a pure host.scripted file (no move-only types: `unique class` is E_UNIQUE_CLASS_ARC_BINDING there; a `unique let` of an ordinary class passed to a reads param is not a move). It DOES fire when a script imports a `@mode(portable)` module declaring `pub unique class` (repro: u/lic.loup + u/main.lpscr in scratch) -- unclear whether a portable `unique class` should be allowed under a scripted importer; no row written for it.
- Finding: a `takes` move inside a loop reports E_USE_AFTER_TAKE "...in a previous iteration of the loop".
- Finding: synchronized class: also a READ of a var field needs `modifier`.
- Toolchain problem: `var total = 0; total = total + five();` (five(): Task[int]) is ACCEPTED by loup-bootstrap and runs (eager), both at top level and inside an async func, while `let y = five() - 1;` and `1 + five()` are rejected (loup#1254). Repro: scratch k7.lpscr. Row hs-con-01-v5 uses `let kg: int = read_scale(bay);` instead.
- CON (HS-CON-01..05): 25 rows, check clean. ◐ items: rows use only the working parts (eager async is fine since outputs never depend on interleaving).
- IO rows HS-IO-01..08 done (40 rows, check clean).
- Toolchain problem: a module imported by a script does not run its top-level statements under loup-bootstrap run (spec §1 "Import statement" (b) says it executes them). Repro: side.lpscr `pub var n = 1; println("side top-level ran"); n = 5;` + main.lpscr `from side import (n); println(n);` -> prints only `1`. Rows avoid module top-level side effects.
- Finding: `unique` is a reserved word; `let unique = ...` is rejected ("cannot name a binding").
- Finding: enum patterns inside tuple patterns are refused ("unsupported pattern inside a tuple pattern"); `match (a, b) { (Ok(x), Ok(y)) => ... }` does not compile; rows use `?` in a helper.
- Minor stdlib: Uuid.parse("6f1c2a9e-8b4d-4f3a-9c1e") says "expected 32 hex digits, got 23" -- 23 is the character count incl. dashes, not the hex-digit count (20).
- `core.time` is the module name of system_time.loup (manifest line 41); `Instant.fromIso` returns Result.
- Strict HTTP head parsing: net.http H1Request(H1Limits.defaults()).parse(BufferView) -> H1_HEAD/H1_NEED_MORE/H1_REJECT with status()/reason(); parseRequest is lenient.
- MOD/TPL/OPT done: HS-MOD-01..03 (15 rows), HS-TPL-01 (6), HS-OPT-01 (6). io.txt total 67 rows, check clean.
- FINAL: err 50, oop 51, con 25, io 67 = 193 rows; all four files `0 problem(s)` on the last full run.
- Finding (TPL): html fence escaping is context-aware (attribute vs text, `'` only in attributes), URL attributes refuse `javascript:` at render time with a catchable RenderError, `onclick` value is E_HTML_CONTEXT, `| escape` is E_HTML_ESCAPE_FILTER. Fence content and closing ``` must be indented to the `let` line's indentation (else E0004 unterminated fence).
- Finding (TPL): `| truncate(16)` yields 16 chars + "…" (17); spec table says "at most n characters, appending …" -- ambiguous/minor.
- Finding (portable): string slicing/building is E_PORTABLE_FEATURE ("`string` operations that allocate"); `println` in a portable module is accepted; E_PORTABLE_IMPORT names io.fs as a `host.scripted` module.
- Finding: `prefer compiled` under loup-bootstrap run interprets (spec §1 says the bootstrap's run does not compile); `__execmode__` of such a module reads `host.dual` (spec line ~608 says it should report the path taken). Rows don't print it for prefer-compiled modules.
- Finding: core.math abs/min/max are float-only; `sum` is in system.collections (not prelude).
- Closure writing a script var needs `global x;` (E_GLOBAL_MISSING).
- The self-hosted `loup` binary is not installed in this environment; every row was checked on loup-bootstrap only.
