# control_flow_logic notes

Scratch: /private/tmp/claude-501/-Users-myron-ccai-repos-components-loup/fe58d1a5-4279-4bce-b125-5924ca351eb7/scratchpad/control_flow_logic/
Check: `python3 -I tools/check_batch.py control_flow_logic bNNNN` (from datasets/loup-coder)
Quick run: `target/loup-units/loup run f.lpscr`; tests need PATH to include target/loup-units (loup-test).

## Verified syntax (self-hosted `loup run`)
- `@mode(host.scripted)` first line. Comments `#`. Semicolons used.
- Conditions need parens: `if (c) {}`, `while (c) {}`, `for (x in xs) {}`. No ternary: `if (c) { a } else { b }` expression.
- Logic: `and`, `or`, `not` (bool only, no truthiness). Bitwise `& | ^ bnot << >>`. `in`, `not in`.
- Arithmetic: `/` on ints is int division (7/2=3), `//` floor div, `%`, `**`. `x += 1` works.
- `int` overflow WRAPS silently in the interpreter (max+1 = min); `int8`..`int32` throw NumericOverflowError.
- Ranges: `a..b` exclusive, only in `for` header / comprehension. No inclusive, no step. `[x for x in 0..n if c]`.
- Labeled loops: `outer: for (...) { break outer; continue outer; }`. `do { } while (c);`. C-for needs `var i`.
- `for (var x in xs)` mutable copy. `for ((k, v) in d.entries())`. `for (ch in s.chars())` / `for (c in s)`.
- match: `match v { 1 => .., (0, _) => .., s if (s > 3) => .., Some(x) if (x>2) => .., None => .., _ => .. }`.
  arms separated by commas; block arms `X => { ... },`. No or-patterns. Literal match needs `_`.
  Tuple patterns OK. Binding pattern + guard OK. Union type patterns `string(s) =>`, `int(n) =>`.
- No `if let` / `while let` in Loup. Use match on Option, `opt ?? d`, `opt?.field`, `is_some()`, `unwrap_or`,
  `o.map(f)`, `o.and_then(f)`, `unwrap()`. `opt is Some` does NOT parse. `while (true) { match it.next() { Some(v)=>{..}, None=>{ break; } } }`.
- Iterators: `xs.iter()` then `.next()` -> Option. Classes `implements Iterator[int], Iterable[int]` with
  `pub modifier func next(): Option[int]` (modifier needed, var fields) and `pub func iter(): Iterator[int] { return this; }`.
  `gen func f(): Iterable[int] { yield x; }` works.
- List: map/filter/reduce(init,f)/fold/any/all/contains/indexOf/sort(cmp)/reverse/clone/join/slice/xs[a:b]/push/pop/first/last.
  No sum/zip/enumerate/take/forEach builtins; write loops / gen funcs.
- Lambdas: `func(x: int) => x * 2`, `func(a: int, b: int): int { return a+b; }`. Param types REQUIRED.
  Fn types: `fn(int): bool`. Closure assigning outer var: `nonlocal x;` (in func) or `global x;` (top-level).
- No builtin `max/min/abs/len`; `from core.math import (maxInt, minInt, absInt, sqrt, ...)` or write own.
- Classes: `modifier` methods to write var fields, call in `safe { }`. Structs: `struct P { x: int; var y: int; }`, `P(x = 1, y = 2)`.
- Enums: payload `enum E { A(v: int), B, }` construct `E.A(v = 1)`; unit-only `enum D { N; S; }`.
- Result: `Ok/Err`, `?` propagation. DON'T println a Result directly (Err -> RenderError). match it.
- try/catch: `catch (IndexError as e)`, `e.message`. `throw ValueError("..")`, RuntimeError.
- async: `async func f(): Task[int]`, `await f()` at top level ok. Self-hosted: `x = spawn f()` inside `await group` FAILS typecheck (Task[int] vs int) -> avoid.
- `Thread.spawnWith(func() => expr)` + `.join()` works.
- `edits xs: list[int]` param, call `f(edits: ys)`.
- Floats: 99.0 prints `99`, 2.5 prints `2.5`. `x as float`, `3.7 as int` = 3. `str(x)`, `int("42")`, `"42".toInt()`.
- Strings: toUpperCase, startsWith, contains, split, trim, repeat, length(), substring(a,b).
- Test files: `from debug.assert import (expect, expectEq, expectThrows);` arg-less `func test_x(): void`.
  expectEq(actual, expected, context), expect(cond, msg), expectThrows(func(): void {...}, ctx) returns Exception.

## Rust topic -> Loup mapping
| Rust topic | Loup counterpart |
|---|---|
| Boolean logic and operators | `and`/`or`/`not` (short-circuit, bool-only, E_LOGICAL_NOT_BOOL), bitwise `& | ^ bnot << >>`, comparisons, `in` |
| Loops (loop, while, for) | `while (true)` (no `loop` keyword), `while`, `do/while`, `for-in`, C-style `for`, labels |
| Match expressions | `match` expr/stmt, guards `if (...)`, tuple/enum/union/literal patterns, exhaustiveness |
| Iterators and closures | `Iterable[T]`/`Iterator[T]` protocol, `.iter()/.next()`, `gen func`/`yield`, lambdas, `nonlocal` |
| If let and while let | (no `if let`) `match` with `Some/None`, `??`, `?.`, `unwrap_or`, `is_some`; while-let -> `while(true){match it.next(){..None=>break}}` |
| Range expressions | `a..b` loop/comprehension form only (no inclusive/step, not a value), slices `xs[a:b:s]` |
| Functional combinators | list `map/filter/reduce/fold/any/all`, comprehensions, Option `map/and_then` |
| "thread"/"async" contexts | Thread.spawnWith/join, async/await (eager in interpreter) |
| "library crate" | Loup module / package |

## Domains / frames used
(append per batch)

## Toolchain bugs
- self-hosted `loup run`: `a = spawn f()` inside `await group` rejected "cannot assign 'Task[int]' to 'int'" (book says it works).
- self-hosted `loup run` (1.30.0): the `in` / `not in` membership OPERATOR does not parse at all ("unexpected token in
  expression: 'in'"); loup-bootstrap accepts it. Use `.contains()` in `run` rows.
- `true & false` typechecks but the interpreter fails at run time ("bitwise '&' on non-int value"); spec says ints only.
- `bnot u` with `u: uint8 = 5` prints -6 (should be 250); `255 - u` works.
- Precedence: `not` binds tighter than `==` (`not a == 4` is `(not a) == 4`, compile error for int a);
  `&` binds tighter than `==` (`5 & 4 != 0` is `(5 & 4) != 0`), unlike C.
- `&&`, `||`, `!` are accepted aliases (non-canonical; formatter rewrites to and/or/not).

## Process
- Each row needs `@@@LOUP_TOPIC <short noun phrase>` right after `@@@ROW` (checker requires `loup_topic`).
- Helper scripts in scratch: show.py (list batch rows), addtopic.py (insert LOUP_TOPIC lines from a file).
- b0001 done (30/30 run). Work split (parallel forks, 2026-11-18): main b0002-b0008; fork1 b0009-b0016;
  fork2 b0017-b0024; fork3 b0025-b0032; fork4 b0033-b0040. Append to this file only with `cat >>` (shared).

## Frames used in b0001 (avoid reusing)
"Our HTTP gateway decides...", "I'm splitting a batch...", "Design a compact permission model...",
"A reviewer flagged this...", "Feature flags for our web backend...", "On a data logger with very little RAM...",
"My CLI tool writes its settings...", "We validate I/O scheduler configs...", "Build an imperative middleware chain...",
"A cache-eviction condition...", "Each session record on our chat server...", "Refactor request: ...",
"For an irrigation controller... compare three Loup styles", "In firmware for a battery monitor...",
"I'm writing a reusable Loup module...", "A motor controller in our robot arm...", "During code review I found three ways...",
"A UART driver needs...", "Explain short-circuit evaluation in Loup to someone...", "Inside an async task that serves...",
"Teach me Loup's bitwise operators...", "Explain how membership tests combine...", "I maintain a geometry module...",
"I'm new to Loup and wrote...", "Explain why handing a bool...", "How does operator precedence work...",
"Walk me through implementing...", "Can you explain De Morgan's laws...", "I'd like a declarative compliance checker...",
"My backup CLI accepts..."
- (fork2) self-hosted `loup run`: the safe-navigation operator `opt?.field` does not parse ("expected ',', found token");
  use `opt.map(func(c: Cfg) => c.port) ?? 0` or a match.
- (fork1) self-hosted `loup run`: `gen func` generators are EAGER (body runs to completion before the loop
  body sees the first value; an infinite generator hits "execution step limit exceeded"). loup-bootstrap is lazy.
  Use finite generators under `run`, or bootstrap-run when laziness is the point.
- (fork1) verified: reduce with tuple acc `(0, 0)`, reduce with dict acc returning `{**acc, k: v}`, Result.map,
  Option.map, lambdas created in a loop capture each iteration's value, exceptions in map lambdas propagate out.
- fork3: reserved words that can't name bindings: `attempt`, `local`, `shared`, `reads` (also edits/takes/from/type/match/spawn).
- (fork2) Variant patterns inside TUPLE patterns (`match (a, b) { (Some(w), Some(x)) => ... }`) are unsupported:
  loup-bootstrap rejects ("unsupported pattern inside a tuple pattern"), self-hosted accepts but binds w/x to EMPTY
  values (prints blank; comparisons fail "compareTo on incomparable values"). Silent miscompile. Nest matches instead.
- fork2: b0017 done (30/30; 11 test, 19 run)
- (fork1) `var samples = [((i * 997) % 4000) - 2000 for i in 0..4096];` later used as `edits:` arg and sliced
  -> "type 'Any' cannot be sliced"; annotating `var samples: list[int] = ...` fixes it.
- fork1: b0009 done (30 run)
- (fork2) BOTH toolchains: a closure that captures an enclosing function's PARAMETER whose name equals a module-level
  binding sees the MODULE binding: `let g = "global"; func mk(g: string): fn(): string { return func() => g; }`
  -> mk("param")() returns "global". Avoid reusing top-level names as parameter names in closure-returning funcs.
- (fork2) self-hosted: `list[int]` is not accepted where `Iterable[int]` is expected ("argument 1: expected
  'Iterable[int]', found 'list[int]'"). Gen funcs taking Iterable can chain other gens; adapt lists via a gen or take list[T].
- fork3: self-hosted `loup run` runs `gen func` / `async gen func` bodies EAGERLY to completion before the consuming
  loop starts (an infinite `while (true) { yield }` generator HANGS; all producer side effects print first).
  loup-bootstrap is lazy. Use @@@CHECK bootstrap-run for rows whose point is generator laziness.
- fork3: b0025 done
- fork3: an Iterator's `close()` is NOT called when a `for` loop over it exits early with `break` (spec §1-11.3 says it is),
  on both self-hosted loup run and loup-bootstrap. Use with/Closeable or try/finally for cleanup instead.
- fork3: `-7 % 3` is -1 (truncating remainder), `-7 // 2` is -4. Machine load (~50) causes 30s checker TIMEOUTs; rerun.
- (fork2) MAJOR: self-hosted `loup run` evaluates `gen func` generators EAGERLY (runs the whole body before the
  consumer's first iteration); an infinite generator hangs and `break` does not save work. loup-bootstrap is lazy
  (interleaves yield/got). Rows whose point is laziness/infinite generators use `@@@CHECK bootstrap-run`.
- (fork2) self-hosted: `\"` inside an interpolated string i"..." prints the backslash literally (plain "..." is fine).
- (fork2) `ch.toInt()` on a one-char string from `s.chars()` parses it as a NUMBER (letters -> 0); for a code use `s.byteAt(i)`.
- fork3: self-hosted: optional chaining `opt?.field` does not parse as a call argument ("expected ',', found token"),
  and inside `i"{$ opt?.field ?? "x" $}"` it yields wrong output (prints whole struct / empty). Bootstrap is fine.
  Use `opt.map(func(u: U) => u.field) ?? "x"` instead.
- fork4: BUG (both loup run and loup-bootstrap): `for (i in a..f())` re-evaluates the END bound every iteration
  (f() called n+1 times), and `for (i in 0..n) { n = 5; }` runs to the new n. §1-6.4 says both operands are
  evaluated once before the first iteration. Workaround: bind the bound to a `let` before the loop.
- fork4: self-hosted `loup run`: in a union-type match, a guarded type arm whose guard fails does NOT fall through
  (`int(n) if (n < 0) => .., int(n) => ..` throws MatchError for 4). Guards on enum/Option/tuple/binding arms fall through fine.
- fork4: MatchError has an empty `message` (prints "Uncaught MatchError: "). Struct/named patterns `P(x = 0, y = v)`,
  `P { x: 0 }` and list patterns `[a, b]` do not parse in self-hosted match; use guards.
- fork4: reserved words that bit me as names: `attempt`, `reads`, `local`(binding), `where`, `new`.
- fork4: machine load ~45 makes many 30s checker timeouts; rerun later.
- (fork1) self-hosted front end does NOT decode escapes inside i"..." strings (`i"a\"b"` prints `a\"b`); spec §1-3.6
  notes this as open. Use a `let Q = "\"";` constant interpolated, or plain-string concatenation.
- (fork1) a list built by a comprehension and bound without annotation types as Any for SLICING
  (`let xs = [i * 2 for i in 0..5]; xs[1:3]` -> "type 'Any' cannot be sliced"). Annotate `let xs: list[int] = [...]`.
- (fork1) a lambda whose body is `match` inside another lambda's `map` (`ts.map(func(t: string) => match t {...})`)
  types as fn(...): Any in a typed list context; use a block lambda with an explicit return type.
- (fork1) `shares` and `unique` are reserved words (cannot name bindings).
- fork3: self-hosted `loup run`: a `for` loop over a `var` list that `push`es to that list iterates the ORIGINAL
  elements only (book/1.25 said it visits the added ones). Comprehensions whose element type needs inference from
  an index/interpolation expression can come out as `list[Any]` ("type 'Any' cannot be sliced"): annotate the binding.
  Arrow lambdas like `func(s: S) => not xs.any(...)` can infer return `Any`; use a block lambda with `: bool`.
- fork1: b0010 done (30 run)
- fork4: BUG (self-hosted loup run): in a match on a non-enum scrutinee (int/string/tuple), if two arms bind the SAME
  name (`(_, n) => .., ("a", n) => ..`, `c if (..) => c, c => ..`), the earlier arm sees the binding as None
  (prints empty / "no method on None" / "op_neg on non-numeric"). Enum payload patterns (`A(c)`, `B(c)`) are fine.
  Workaround: give every binding in such a match a distinct name, or use `_ if (scrutineeVar ...)` guards.
- fork4: self-hosted: `opt?.field` does not parse ("unexpected token in expression: token"); use `o.map(func(t: T) => t.f) ?? d`.
  Negative literal patterns (`-2 => ...`) do not parse; use a guard or match on the negated value.
  `for concurrent` does not parse.
- (fork2) self-hosted: an arrow lambda whose body is an `if` expression returned where `fn(int): int` is expected is typed
  `fn(int): Any` ("return type 'fn(int): Any' is not assignable"); use a block lambda `func(x: int): int { ... }`.
- `shared` and `attempt` are reserved words (cannot name a binding).
- (fork2) self-hosted: arrow lambda whose body calls a method taking a lambda (`func(s: string) => ps.all(...)`) or
  `not p(s)` is inferred `fn(string): Any` when returned/stored as `fn(string): bool`; use block lambdas with return types.
- (fork2) `fs[i](x)` (call of an indexed function value) parses `fs[i]` as a generic TYPE ("undefined type 'i'");
  bind first: `let f = fs[i]; f(x)`. `unique` is reserved too.
- (fork1) self-hosted parser rejects safe navigation `opt?.field` ("expected ',', found token"); use match / map.
  `Option.unwrap_or_else` missing at run time (TypeError). `continue`/`break` inside match block arms work.
- fork3: self-hosted: escape sequences are NOT processed inside interpolated strings: `i"a\tb\"c"` prints `a\tb\"c`
  literally (bootstrap processes them). Keep escapes in plain strings and concatenate.
- fork4: BUG (serious, self-hosted loup run): an enum VARIANT pattern inside a tuple pattern (`(Queued, Start)`,
  `(E.A, _)`, `(X(a), Y)`) matches ANY value and binds nothing (first such arm always wins). loup-bootstrap rejects it
  ("unsupported pattern inside a tuple pattern (only literals, bindings, `_` and nested tuples are supported)").
  Workaround: match the enum first, nest a second match (or guards with `==` on enum values) for the other component.
  loup-bootstrap shares the same-name-binding-across-arms bug.
- fork4: BUG (self-hosted): a guarded wildcard arm `_ if (cond) => ...` on an ENUM scrutinee is skipped even when cond is
  true (works on int/string scrutinees). Workaround: test cond with an `if` before the match.
- fork2: b0019 done (30/30; 29 run, 1 bootstrap-run)
- fork3: IMPORTANT self-hosted bug: a guard on a LITERAL scalar pattern is IGNORED: `match s { "a" if (n == 1) => X, ... }`
  and `match 5 { 5 if (false) => X, ...}` take X regardless. Guards on binding patterns (`s if (...)`), tuple patterns
  (`(1, x) if (...)`, `(1, 2) if (...)`) and enum variants work. loup-bootstrap is correct. Workaround: match on a tuple
  (e.g. `match (cmd, args.length()) { ("prune", 1) => ... }`) or bind (`c if (c == "a" and n == 1)`).
- fork3: `core.math.pow` with a fractional exponent fails at run time in self-hosted ("no libm"); `sqrt` works.
- (fork1) a parameter named `args` in a function inside a test file silently resolved to something else (length 4, wrong values) under loup test; renaming it to `argv` fixed it. Avoid naming params `args`.
- fork3: self-hosted: a caught `MatchError` has an EMPTY `e.message`. Struct patterns `P { x: 0, y }` don't parse;
  enum named sub-patterns `Rect { w = ww, h = hh }` do. Nested literal in variant `Op("+")` works.
fork4: b0033 done
- fork4: BUG (self-hosted): escape sequences inside interpolated strings are NOT processed: i"a\"b" prints a\"b,
  i"x\ty" prints x\ty (plain "a\"b" is fine). Workaround: `let Q = "\"";` and `{$ Q $}`, or concatenate plain strings.
- fork4: BUG (self-hosted): hex literal PATTERNS never match (`match 16 { 0x10 => .. }` takes `_`), although 0x10 == 16.
  Use decimal literal patterns.
- (fork2) self-hosted: an unannotated module-level comprehension over a range (`let xs = [f(i) for i in 0..n]`)
  can be typed `Any`; slicing it fails ("type 'Any' cannot be sliced"). Annotate: `let xs: list[int] = [...]`.
- fork4: self-hosted 1.30: a final `if`/`else` STATEMENT at the end of a match block arm (`X => { if (c) { a } else { b } },`)
  yields nothing (empty string / None) -- the NIFV-1 fix is 1.31.0. Use `let v = if (...) {..} else {..}; v` or a helper.
- fork3: IMPORTANT: tuple patterns may contain only literals, bindings, `_` and nested tuples. loup-bootstrap rejects
  `(A, "x") =>` / `(true, P(n)) =>` ("unsupported pattern inside a tuple pattern"); self-hosted SILENTLY treats a bare
  variant name inside a tuple as a BINDING (matches anything) and mangles `P(n)` -> wrong arm. Nest matches instead.
- fork3: union type patterns with guards: after a guarded `int(n) if (...)` arm fails, later `int(n)` arms are not
  tried -> MatchError (both toolchains). Use one `int(n) => helper(n)` arm and guard inside a binding match on n.
- fork3: enum named sub-patterns `Rect { w = width }` bind POSITIONALLY (first field), both toolchains. Use positional.
- fork3: abstract classes: `abstract class R { abstract func f(): int; }`, `class S : R { pub override func f(): int {..} }`.
- fork1: b0011 done (19 run, 11 test)
- fork2: b0018 done (30/30; 24 run, 6 bootstrap-run)
fork4: b0034 done
- (fork2) The param-shadowing bug also hits COMPREHENSIONS: inside `func f(skus: list[int])`, `[g(s) for s in skus]`
  iterates the MODULE-level `skus` if one exists (silent wrong results). Never reuse module-level names as params.
- `await` inside a comprehension is E_AWAIT_NOT_ASYNC (comprehension body is not the async func body). `borrow` is reserved.
- `\t` inside i"..." strings: avoid; concatenate "\t" from a plain string.
- fork4: self-hosted: an unannotated list comprehension is typed `Any`; methods/indexing work dynamically, but SLICING it
  is a compile error ("type 'Any' cannot be sliced"). Annotate: `let xs: list[int] = [i for i in 0..n];` (or return it
  from a function with a declared list type).
- fork4: `async gen func`: a bare `return;` is rejected ("bare 'return' in a function with declared return type
  'AsyncIterable[int]'"); end the loop with a condition instead.
- fork2: b0017 re-verified after switching 66c4f1a4 to bootstrap-run (30/30; 11 test, 18 run, 1 bootstrap-run)
- (fork1) self-hosted: a block match arm ending in an if/else chain (used as the arm's value) yields void ("return type 'void' is not assignable"); spec NIFV-1 says it is the value. Assign a var in each branch instead.
fork4: b0035 done
- (fork2) self-hosted: backslash escapes (`\t`, `\"`) inside interpolated strings i"..." are printed literally; only
  plain "..." strings process them. (`\n` in plain strings fine.)
- fork3: IMPORTANT (both toolchains): HEX literal patterns in `match` never match (except 0x00): `match 9 { 0x9 => .. }`
  falls to `_`. Write decimal literal patterns. Negative literal patterns (`-1 =>`) do not parse; use `c if (c == -1)`.
- fork3: `override` is reserved (can't name a field).
- fork2: b0020-b0024 done (all 30/30, verify ok). fork2 totals b0017-b0024: see final report.
- fork1: b0012 done (30 run); b0013 done (30 run). `attempt` and `reads` are reserved words too.
fork4: b0036 done
- fork3: b0025-b0032 done (all verify ok)
- (fork1) IMPORTANT: variant patterns INSIDE a tuple pattern, e.g. `match (a, b) { (Some(x), Some(y)) => ..., (Some(x), None) => ... }`:
  self-hosted `loup run` silently MISCOMPILES (first arm always matches, x/y bound to empty); loup-bootstrap rejects
  ("unsupported pattern inside a tuple pattern (only literals, bindings, `_` and nested tuples)"). Never use them;
  nest matches instead. (Tuple INSIDE a variant, `Some((a, b))`, works.) Also `(0, _)` literal tuple patterns are fine.
fork4: b0037 done
fork4: b0038 done
fork4: b0039 done
fork4: b0040 done (b0033-b0040 all verified ok)
- (fork1) `consume` is reserved too. Arrow lambdas whose body calls a list method (.all/.map/...) type as fn(...): Any when stored in a typed list/dict of fn; use block lambdas with an explicit return type.
- fork1: b0014 done (30 run); b0015 done (30 run)
- (fork1) `template` is reserved. Interpolating an Option in an i-string renders Some(42) as `42` and None as empty (self-hosted).
- fork1: b0016 done (30 run). fork1 finished b0009-b0016.
- fork7: b0006 done (30 run)
- fork8: a user `struct Result` collides with the prelude Result (E_REDECLARED); `reads` is reserved. `[1.5].reduce(0, func(a: float, x: float) => ...)` is NOT rejected (int init accepted for float acc) and yields 3.5.
- fork8: b0008 done (30 run)
fork6: b0004 done (30 run)
- fork7: b0007 done (30 run). Notes: `core.math` tan/log fail at run time in self-hosted ("unsupported intrinsic _host_mtan");
  `safe`, `final`, `where` are reserved names; a user `struct Result` collides with the prelude Result (E_REDECLARED);
  `spawnBlocking` closure runs at call site, so a throw escapes from the `map` creating the tasks (not at await).
- fork5: `int32 << 40` gives 1099511627776 (result not kept at int32 width, no error); `1 << 70` on int gives 64
  (amount taken mod 64) although OVF-1 says out-of-range shift on a plain int is an error. Don't claim shift errors.
- fork5: `var ready: bool;` (no initializer) is accepted by self-hosted loup run and reads as false/empty; loup-bootstrap
  fails at run time ("CondBranch on non-bool: None"). Always initialize.
- fork5: nested i-string inside an interpolation (`i"{$ f(i"x{$ n $}") $}"`) does not parse in self-hosted; bind first.
- fork5: verified: list.any/all short-circuit; `pub get prop(): bool` computed properties; Option[bool] patterns
  `Some(true)`/`Some(false)`/`None`; `ok or await f()` skips the await.
- fork5: b0002 done (30 run), b0003 done (30 run)
- fork6: b0005 done (21 run, 9 test). `async func test_*(): Task[void]` works under `loup test` (assertions run).
  Thread.spawnWith(func() => xs.all(...)) inferred Any inside a tuple return; use block lambdas `func(): bool { return ...; }`.
  A closure returned from a function whose param name matches a module-level `var` (e.g. `b`) invokes the module value
  ("value is not callable (cannot invoke 255)") - same capture bug fork2 logged.

## Audit 2026-11-18 (lead's known-bug list)
- Closure-captures-parameter bug: scratch audit2.py found 16 rows where a lambda/comprehension inside a function
  captured a parameter that shares a name with a top-level binding; fix2.py renamed those parameters to `<name>Arg`
  (b0001 b0003x2 b0004 b0007 b0010 b0012 b0014 b0015 b0018 b0025 b0027 b0031x2 b0036x2). Backup of pre-fix files in
  scratch backup/.
- List `==`: only b0032 45d5bd83 uses it, deliberately, to show the pitfall (explanation says so).
- chars()+toInt on letters: none found.
- portable/unique: capturing a unique class instance in a comprehension is E_USE_AFTER_MOVE; use a loop. Unique instances can't go in a list literal safely (avoided). Payload enum variants need named fields: V(name: int).
- embedded rework (2026-11-18): b0001-b0017 reworked to @mode(portable) LIB + harness; patches in scratch pNNNN.txt, merged with merge.py
- BUG: a closure calling a captured fn PARAMETER named like a builtin (e.g. `write`) resolves to the intrinsic ('unsupported intrinsic or unknown function write'); rename the parameter.
- BUG: arithmetic assigned straight to a uint16 CLASS FIELD (this.f = this.f + 1) is not overflow-checked (field reached 65537); doing it in a typed local first raises NumericOverflowError. Workaround: compute in a local.

## Embedded rework (2026-11-18), done
- 153 rows from sweep_embedded.py: ~120 rewritten as `@mode(portable)` LIB + host.scripted harness (or *_test file),
  ~22 non-embedded-context rows that only said "firmware"/"MCU" reworded neutrally, 8 genuine host tools given
  @@@HOST_SIDE (build tool, image packer/checker, disassemblers, calibration workstation tool, crash-log renderer,
  update tool). sweep_embedded and sweep_toolchain_talk both report 0 rows.
- Portable patterns that work: `pub unique class` with `buffer[T, N]` fields (T = int/bool/enum/Option/fn values),
  `modifier` methods called inside `safe {}` (or `pub safe func` in the lib), closures + `nonlocal`, enums with payloads
  (named fields: `V(x: int)`), Option/Result, tuples, `string` read-only with `length()`/`byteAt()`, module `let`.
  Plain `class` is rejected (E_PORTABLE_FEATURE: local class). Struct with buffer field can't be constructed -> use unique class.
- Hex literal patterns never match (use decimal patterns + comment). Reserved names hit: from, final, reads, loop(avoid).

## Audit (lc-errors, 2026-11-19)
Audit logs in audit/control_flow_logic/bNNNN.md; rulings in audit/idioms/control_flow_logic.md.
Helpers (scratchpad/cfl/): review.py bNNNN (dump rows+output), fx.py fix(batch, id8, [(old,new)]).
Toolchain gap (spec vs toolchain): `xs.enumerate()` (§1-6.8, §1-5.2) -> "type 'list[string]' has no method 'enumerate'".
Spec facts verified: `[1,2]==[1,2]` is false BY SPEC (collections compare by identity, §1-5.1 ~line 3338);
`global` only needed in closures (§1-7.3); unsuffixed literals adapt to partner width (§1-5.1 LITADAPT-1);
lambda param types are optional/inferred (§1-7.2); async lambdas exist (§1-7.2); if-expression is §1-5.4;
list/dict methods table is in §1-4.1.5; `xs[i % 3].push(x)` writes in place (§1-10.3 COLL-2).
Toolchain gap: a whole float interpolated on its own (`{$ 2.0 $}`, `println(x)` of 101.0) prints `2` / `101`;
the spec renders whole floats with `.0` (core §1-16 rendering pipeline; repr table "whole floats keep `.0`").
Lists print `2.0` correctly. Rows avoid whole floats at top-level interpolation and never describe it.
Gap: `safe {}` around `unique class` calls is unnecessary (§3-2.4.11) and runs without it; removed in b0009.
Toolchain gap: `this.count = this.count + 1` with `count: uint16` at 65535 does not raise NumericOverflowError
(the literal is meant to adapt to uint16, §1-5.1 LITADAPT-1, and uint16 arithmetic is checked, §1-4.1.1); the same
sum written `next + (1 as uint16)` on a local does raise. Rows that demonstrate the overflow keep the explicit cast.
Toolchain gaps seen in match rows (not described in rows): hex literal patterns (`0x89 =>`) do not match the
equal int (row f31833d3 uses decimal); on a union, a failed guarded `int(n) if (...)` arm does not fall through to a
later `int(n)` arm (MatchError; spec §1-9.4 tries arms in order); tuple patterns holding enum-variant patterns
(grammar allows them, §A Pattern) match the first arm (known bug). Rows avoid these shapes and do not claim they are rules.
Range bound re-read on both toolchains: `for (i in 0..xs.length())` stops early when the body shrinks `xs`
(spec §1-6.4: both operands evaluated once, so the loop should run to the original length and index past the end).
Row a94690ca keeps the buggy loop as a comment and demonstrates only the fixed `while` loop.
