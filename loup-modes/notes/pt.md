# Agent pt — portable (PT-*) notes

## Verified syntax (loup-bootstrap run + fs kit boot)
- Library `@mode(portable)` in `name.loup`; harness `main.lpscr` `from name import (...)`. Subdir module: `from units.conv import (...)`, `import geo.units as u;`, re-export `pub from geo.units import (metres);` all OK.
- Script harness: top-level `unique let` is a global -> `takes` from it is E_MOVE_OUT_OF_BORROW; put unique objects in a func.
- Plain `class` in portable = local class -> E_PORTABLE_FEATURE. `pub unique class` OK (host and fs).
- Operator methods need `implements Add[T, T]` (E_OPERATOR_NO_INTERFACE otherwise). Sub/Mul likewise.
- Generic bound `where T: Comparable[T]` OK on uint16/int8/struct implementing Comparable; `Numeric` bound = E_GENERIC_BOUND_NOT_SUPERTYPE (no such interface); `Add[T,T]` bound on ints = E_OPERATOR_MISSING. Unsatisfied: E_GENERIC_BOUND_UNSATISFIED.
- `uint8.wrappingAdd`, `uint8.saturatingAdd`, `int32.checkedMul` (Option), `x as wrapping int32` OK. `let w: wrapping int32 = a` (a: int32) is an error (cannot assign).
- `//` floors, `/` truncates, `%` has the dividend's sign (-7 % 2 == -1, -7 // 2 == -4).
- `attempt` inside `try { } catch Err(e) { }` works in portable, on host and freestanding.
- Closures, function values in struct fields, generics, tuples all boot in the fs kit.
- `if const (options.x == "...")` needs an .lppkg with `[options]` next to the harness (E_OPTION_UNKNOWN otherwise). `freestanding.no_float` reads false in a script, true under the kit.
- `__execmode__` in the lib = "portable" everywhere; harness reads its own mode.
- Module named `gen` breaks import parsing (reserved word) — rename.
- Buffer index out of range under host: `IndexError: list index 5 out of range (len 3)`; under kit: PANIC (exit 3).
- `with` over `Scoped[T]` in portable: scope_exit(error: Option[Any]) needs `Any` -> E_PORTABLE_FEATURE (Dynamic typing), so a portable `Scoped` implementation cannot be written (spec table says `with` over Scoped[T] is ✓). Repro below.

## Toolchain findings
1. Portable `with`/Scoped impossible: `pub struct G implements Scoped[int] { ... pub func scope_exit(error: Option[Any]): bool ...}` -> E_PORTABLE_FEATURE Dynamic typing (`Any`), then E_WITH_NOT_SCOPED.
2. `"abc".startsWith("a")` in portable is refused with message "`string` operations that allocate" although startsWith does not allocate (spec puts it outside the subset anyway — message wording only).
4. `match` inside a `const func` is not evaluated: `pub const func d(m: int): int { match m { 2 => { return 28; } _ => { return 31; } } }` + `pub const A: int = d(2);` -> E_CONST_NOT_EVALUABLE ("reached this expression, which the const evaluator does not support"); §1-7.1 says branches are unrestricted. If-chains work.
5. `nonlocal a, b;` is a parse error (E0003 expected `;`); one `nonlocal` per name works.
3. E_PORTABLE_IMPORT message for `from core.math import (...)` says core.math is `@mode(host.scripted)` (spec text says host.dual).

## Status
- ALL DONE, every file checks clean (no LOUP_SH here, so no self-hosted comparison):
  - mod.txt: MOD-01 5, MOD-02 5, MOD-03 6, MOD-04 5
  - typ.txt: TYP-01 6, TYP-02..05 5 each
  - err.txt: ERR-01 5; syn.txt: SYN-01 6; opt.txt: OPT-01 6
  - checks: run 37, reject 17, fs-boot 10
- Spec-conformant limits used in rows (not bugs): struct field read of a const and struct construction inside a const func are E_CONST_NOT_EVALUABLE / E_CONST_CALLS_NON_CONST (§1-6.2 says so).
- A struct with a buffer field and no default: `Ring()` is "missing required field"; declare `var r: Ring;` instead.
