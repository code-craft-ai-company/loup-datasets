# Agent hd — host.dual (HD-*) rows

Scratch: /tmp/claude-0/s/641715959579/scratchpad/agents/hd/  (e1/ experiments, p1/ project, m1/ modules)
Toolchain checked with: /home/user/loup/target/release/loup-bootstrap (1.36.2). No self-hosted `loup` on PATH here.

## Verified syntax cheat sheet (host.dual)
- Entry `func main(): void|int`, no params. `runtime.args()` -> list[string]. `exit(n)` works. return 300 -> low byte.
- Uncaught exception -> exit 1, `Uncaught ValueError: ...` + frames on stderr. `int.parse("x")` throws ValueError "invalid integer: x".
- Diagnostics (exact):
  - `@mode(compiled)` -> E_MODE_UNKNOWN, note says retired name, write `@mode(web.compiled)`.
  - `func main(args: list[string])` -> E_MAIN_SIGNATURE.
  - top-level `println(xs);` -> E_TOPLEVEL_CONTROL_AOT. `if (__name__ == "__main__")` in dual -> also E_TOPLEVEL_CONTROL_AOT (NOT E_MAIN_GUARD_NOT_APPLICABLE).
  - `asm { "pause" }` in dual -> E_ASM_NOT_COMPILED (not E_NATIVE_ONLY_IN_DUAL).
  - `@vectorize` before a for loop -> E_NATIVE_ONLY_IN_DUAL (code printed E0001).
  - `from native.atomic import (...)` -> E_NATIVE_ONLY_IN_DUAL. `import native.mem` -> E_IMPORT_UNKNOWN_STDLIB (module absent).
  - private import -> "cannot import private symbol `secret` from module".
  - `?` on non-Result -> E_PROPAGATE_NOT_RESULT. int*float -> E_NUMERIC_TYPE_MISMATCH. modifier call outside safe -> E_SAFE_CONTEXT_REQUIRED.
  - takes then use -> E_USE_AFTER_TAKE; `unique let b`; `let t = b;` then use b -> E_USE_AFTER_MOVE.
- `[weak self]` capture list goes AFTER params: `func() [weak self]: string { match self { Some(b) => ..., None => ... } }`. Works in dual.
- `weak var parent: Node?` field + `Some(root)` works.
- `unique let b = Builder(); let s = consume b;` works.
- Re-export `pub from .shapes import (Rect, area);` works. Script imports `.loup` module fine.
- `prefer compiled`: `import geo.shapes as g prefer compiled;` and `from geo.shapes import (a, B) prefer compiled;` both parse and run.
- Project: `demo.lppkg` + `src/main.loup`; `[options] tier = { values = [...], default = "basic" }`, `if const (options.tier == "pro")` works under run; `--option tier=pro` changes it. `loup-bootstrap build --target native` builds and runs (50 KB binary).
- async main `async func main(): Task[int]` with await runs (eagerly).
- Threads in dual: `Thread.spawnWith(func(): int {...}).join()`, `ThreadPool.new(2)`, `pool.run(...)`, `pool.shutdown()` run. `@lockOrder(1) synchronized class` accepted; in a synchronized class even a READ of a var field needs `modifier` (E_MODIFIER_REQUIRED).

## Item status findings
- HD-CON-01 (S in MODE-FEATURES): Thread/ThreadPool/synchronized/@lockOrder run in host.dual; ThreadLocal is `undefined identifier`. Writing rows for the working part.
- HD-MOD-03: `__name__` guard gives E_TOPLEVEL_CONTROL_AOT, not E_MAIN_GUARD_NOT_APPLICABLE.
- HD-ERR-03: asm in dual is E_ASM_NOT_COMPILED, not E_NATIVE_ONLY_IN_DUAL.
- HD-MOD-04: path dependency does NOT resolve under `run` with src/ layout (needs LOUPPATH); rows avoid path deps.

## Toolchain problems (repros)
1. Use after `consume` not rejected (spec §1-3.4 says E_USE_AFTER_MOVE):
   ```
   @mode(host.dual)
   class Builder { pub var parts: list[string] = []; }
   func main(): void { unique let b = Builder(); let s = consume b; println(b.parts); }
   ```
   prints `[]`, exit 0.
2. `Rect.__module__.__execmode__` (spec §1-2.2) -> "struct 'Rect' has no member '__module__'"; on a function "does not support member access".
3. Path dependency `[dependencies] units = { path = "libs/units" }` + `from units.conv import (...)` in src/main.loup: unresolved package import under run (works with LOUPPATH=libs).
4. ThreadLocal[T] undefined identifier in host.dual (spec §1-2.4.4 lists it).

## More findings while writing rows
- Non-constant module initialiser `let TABLE = build();` is ACCEPTED in host.dual by run and by native build (spec §1-2.4.4 says only constant initialisers). Rows teach the init-function pattern without claiming a rejection.
- `options.x` cannot initialise a `const` (E_CONST_NOT_EVALUABLE); only `if const (options.x == ...)` works.
- Reserved words hit: `shares`, `attempt`, `shared` cannot name bindings.
- `Option` has no `ok_or`; `Result.and_then` exists. `xs.first()` on list[int] types as int (not Option).
- string has no `toBytes()` method; use `system.text.toBytes(s)`. No `isAlphanumeric` on 1-char strings.
- Struct fields read from another module need `pub` (E_FIELD_PRIVATE).
- `edits` list parameter cannot be reassigned (`cannot assign to immutable binding`); use clear()+push.
- `await group { a = spawn f(); }` assignment form fails (`cannot assign 'Task[int]' to 'int'`); `await group { spawn f(); spawn g(); }` works and propagates a child's exception.
- Weak field target released -> reads None (verified, hd-own-02-v5).
- Thread exception re-raised at join() (verified in dual). `synchronized class implements Sendable` + Thread.spawn works.

## More toolchain problems (repros)
5. `push` of a `unique let` binding is not treated as a move (spec §1-3.x Collections rule 1: insertion consumes):
   ```
   @mode(host.dual)
   class Conn { pub let id: int; new(id: int) { this.id = id; } }
   func main(): void { unique let p = Conn(2); var pool: list[Conn] = []; pool.push(p); println(p.id); }
   ```
   prints 2, exit 0 (expected E_USE_AFTER_TAKE). Same inside a loop: no "previous iteration" error for push.
6. Native build (`loup-bootstrap build --target native`) of a dual program using `system.text.padStart` fails: E-BUILD-NATIVE "call to `padStart` ... not lowered on Stage0 native (loup#1119)". Repro: hd-mod-02-v2's program as src/main.loup. `loup run` is fine.
7. `__name__` guard in host.dual reports E_TOPLEVEL_CONTROL_AOT, spec table lists E_MAIN_GUARD_NOT_APPLICABLE for it (core §1-2.2 / mode error table).

## Native-build spot checks (loup-bootstrap build --target native)
- hd-con-01-v1 (threads): builds, same output. hd-err-01-v1: builds, exits 4, same stdout. hd-mod-02-v5: exits 1, prints `ValueError: invalid integer: n/a`.

## Done items
All 17 HD items have 5 rows each (85 rows; 66 run, 19 reject), every file checks clean (0 problems, 0 warnings):
mod.txt (MOD-01..06, 30), syn.txt (SYN-01), typ.txt (TYP-01), err.txt (ERR-01..03), own.txt (OWN-01..03), con.txt (CON-01, CON-02), io.txt (IO-01).
HD-CON-01 (S in MODE-FEATURES) got rows: Thread/ThreadPool/Atomic/Mutex/synchronized work; ThreadLocal and @lockOrder enforcement not demonstrated.
