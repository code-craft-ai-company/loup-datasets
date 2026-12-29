# hs-a notes (host.scripted HS-SYN-*, HS-TYP-*)

Rows: rows/host.scripted/syn.txt, typ.txt. Scratch: /tmp/claude-0/s/641715959579/scratchpad/agents/hs-a/

## Verified syntax (loup-bootstrap run, 2026-12-29)
- shebang `#!/usr/bin/env loup run` then `@mode(host.scripted)` OK.
- Block loops work in .lpscr: `for (b in bytes by 4) {..} tail (rest) {..}`, `for ((at, b) in list by 3)`, `tail (_) {}`.
  Diags: E_FOR_BLOCK_TAIL_REQUIRED, E_FOR_BLOCK_SIZE_NOT_CONST, E_BORROW_WRITE all as specified.
- `by`, `tail`, `weak`, `modifier`, `operator`, `local`, `group` usable as names.
- macros need `quote { }` body: `macro sq(x) { quote { ${x} * ${x} } }`; statement-list body ok. E_MACRO_ARITY.
- Slices: `xs[::2]`, `xs[1:5:2]`; set/dict comprehensions; nested `for a in .. for b in ..`.
- `if const (build.lane_compiled)` → interpreted under run; `if const (target.os == "linux")` OK.
- with over class implementing `Scoped[T]` (scope_enter/scope_exit(error: Option[Any]): bool); multi-binding LIFO.
- `float32` needs `1.5 as float32`; `char` `as` is E_CHAR_CAST: use `c.toInt()`, `char.of(n)`.
- `T.checkedMul` → Option (None prints empty line); `uint8.wrappingAdd`.
- bytes.decode() is lossy (U+FFFD) by spec §1-3 table; readText of invalid UTF-8 → IoError code 0.
- `arr.fromList(items, shape)` returns Any; `as array[float, 2]`; `m[1, 2]`, `m[1:3, :]`, `m[:, 1]`, `.shape()`, `.size()`, `.rank()`, for-in; `arr.sum/sumAxis/transpose/toList` take the Any.
- complex: `1.5 + 2.0i`, re/im/conj/norm(=|z|^2)/abs/arg, `r as complex64`; float+complex mix is E_NUMERIC_TYPE_MISMATCH.

## Status findings
- HS-SYN-09: rest params `*rest: T` and keyword-only `*` do NOT parse (`expected identifier` at `*`). Rows skip them.
  Repro: `func total(first: int, *rest: int): int { return first; }` → error[E0001]: expected identifier.
- HS-SYN-15 (◐): macro used BEFORE its declaration works (macros are hoisted) — not an error; wrong arity gives E_MACRO_ARITY.
- HS-TYP-14 (◐): `array[float, 2]` type, indexing, sections, shape() work through `core.array.fromList`; spec forms
  `arr.zeros[float, 2]([3, 4])` (explicit type args) do not parse; `fromList(data:, shape:)` named form unknown param;
  `.dot/.transpose/.reshape` methods absent on the array type (module functions work on the Any); println(array) refused
  (`expected 'Any', found 'array[...]'`); arr.zeros gives int 0 elements even when cast to array[float, 2].
- HS-TYP-15 (◐): complex64 works well in scripts (marked ◐).
- HS-TYP-03: "decoding invalid UTF-8" is not an error for `.decode()` (lossy by spec); the error path is readText → IoError.

## Done
## Toolchain problems (repros)
1. Module-level `let M: bytes = b"ab";` (annotated) cannot be indexed: `println(M[0]);` → `error[E0001]: type 'bytes' does not support indexing`
   (unannotated `let q = b"ab"; q[0]` works; a `bytes` parameter indexes fine). Also seen once with an unannotated global
   used inside a function together with `.len()` (sniff row) — worked around by passing the bytes as a parameter.
2. Rest parameters / keyword-only `*` (§1-7.4, ruling 2026-12-24) do not parse. `func f(a: int, *rest: int): int {...}` → expected identifier.
3. `arr.zeros[float, 2]([3, 4])` (spec §1-4.10 explicit type args) does not parse; `arr.fromList(data: ..., shape: ...)` → unknown parameter 'data'.
4. Tuple patterns accept only literals, bindings, `_` and nested tuples: `match (a, opt) { ("red", Some(n)) => ... }` →
   `unsupported pattern inside a tuple pattern`. (§1-6 lists tuple patterns of any pattern.) Worked around in hs-syn-08-v3.
5. A union-typed value cannot be interpolated/printed: `let e: int | string = 3; println(i"{$ e $}");` →
   `argument 1 of '__render': expected 'Any', found 'int | string'`.
6. A `noreturn` function ending in `exit(2);` is `E_NORETURN_FALLTHROUGH` (exit is not treated as a diverging call); `throw`/`panic` work.
7. Struct positional construction (§1-8 rule "a positional argument fills the lowest field not yet filled, as a struct
   constructor's are") is refused: `struct P { x: int; y: int; } let p = P(1, 2);` →
   `struct 'P' constructor requires named arguments`. Rows use named construction only.
- Reserved words that bit me: `attempt`, `box` (E_BOX_RESERVED_NAME), `shared`, `unique`.
- `char.of(n)` and `char.fromString(s)` return Option[char].
- `?.` keeps the wrapper (Option[Option[T]] on an optional field, per §1-5 "?. chains preserve"); use and_then to flatten.
- toBytes lives in system.text (`from system.text import (toBytes);`), not a string method.

## Done
- syn.txt: HS-SYN-01..16, 84 rows (59 run, 25 reject), checker: 0 problems.
- typ.txt: HS-TYP-01,02,03,05..15, 70 rows (62 run, 8 reject), checker: 0 problems.
- HS-TYP-04 (S): no rows; confirmed `19.99d` / `1n` literals fail to parse/compile here, matching §1-4.1 implementation status.
- No LOUP_SH was set, so no self-hosted comparison (no WARN lines).

## Corrections after the issues were filed (2026-12-29)
- Problem 6 is by the reference: `exit()` raises a catchable `SystemExit`; `exitNow` is the `noreturn` form.
- Problems 1 and 5 are Stage0 only (loup#4889, #4895). Rest parameters are a known gap (§1-7.4 status).
- Filed: loup#4885, #4889, #4891, #4893, #4895, #4897.
