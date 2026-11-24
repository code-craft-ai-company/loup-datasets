# loup-coder notes: types_data_structures

Toolchain used by the checker: `target/loup-units/loup run` (self-hosted). All syntax below was verified
with it on 2026-11-18 unless marked otherwise. Scratch: the session scratchpad `types_data_structures/`.

## Verified syntax cheat sheet (self-hosted `loup run`)

- Header `@mode(host.scripted)`. Statements end with `;`. Comments `#`, doc comments `##`.
- Bindings: `let` (immutable), `var`, `const`. Interp: `i"{$ expr $}"`. `println`, `str(x)`, `repr(x)`, `x.to_string()`.
- `println(opt)` of `Some(v)` prints bare `v`; `println(Err(..))` throws RenderError -> use `repr(x)` to print Option/Result.
- Ints: `int` (64-bit, overflow WRAPS silently in loup run), `int8..int64`, `uint8..uint64` with suffixes `200u8`, `-128i8`,
  `1000i16`, `18446744073709551615u64`; fixed-width overflow throws `NumericOverflowError` (catch `(NumericOverflowError as e)`, `e.message`
  = "arithmetic overflow: 260 does not fit uint8"). `n as uint8` with n=300 -> NumericOverflowError "conversion overflow: 300 does not fit uint8".
  Widening int16 -> int implicit. `int` value -> `uint8` binding needs `as`.
  `3.9 as int` = 3, `-3.9 as int` = -3. `/` truncates, `//` floors, `-17 % 5` = -2, `2 ** 10` = 1024. Bit ops `& | ^ << >>`.
  `float32` literal `1.5f32`. `1.0/0.0` prints `inf`. Whole floats print `3` standalone, `3.0` inside struct/list.
- `"42".toInt()` (0 on garbage), `"3.5".toFloat()`; `from system.text import (parseInt);` returns Result.
- `char`: `c"A"`, `.toInt()`, `.isDigit()`, `.toUpper()`, `char.of(66)` -> Option. `bytes`: `b"\x01"`, `[i]` int, `.toHex()`, `s.byteAt(i)`.
- `from core.math import (sqrt, floor, abs, pow, round);` (abs takes float).
- NOT available in loup run: `wrapping T` type ("undefined type 'wrapping'"), `@overflowWrapping` (ignored -> overflow throws),
  `uint8.checkedAdd/saturatingAdd/wrappingAdd`, `int.max()`, `int8.MAX`, `typeof`/`typeOf`, `Option.ok_or`, `Result.ok()`,
  `?` on Option (E_PROPAGATE_WRONG_RETURN), `list.insert`, `set()` constructor (use `var s: set[T] = {};`).
- Option: `Some/None`, `T?`, `?.`, `??`, `match`, `.unwrap()`, `.unwrap_or(d)`, `.is_some()`, `.is_none()`, `.map(f)`, `.and_then(f)`, `.filter(f)`.
- Result: `Ok/Err`, `.is_ok()`, `.is_err()`, `.unwrap()`, `.unwrap_or()`, `.unwrap_err()`, `.expect(msg)`, `.map(f)`, `.map_err(f)`; `?` in a fn returning Result;
  `From[E]` with `pub static func from(err: E): Self-type` on a class; `try { attempt r; } catch Err(e) { }`.
- Exceptions: `try {} catch (ValueError as e) { e.message } finally {}`; `class MyErr : Exception { new(m: string) { super(m); } }`;
  `throw ValueError("..")`. Lambda for expectThrows: `func(): void { ... }` (block lambda needs explicit `: void`); expression lambda `func(x: int) => x + 1`.
- Struct: `struct P { x: int; var y: int = 0; }`, ctor named args only `P(x = 1)`, `p with (x = 2)`, structural `==`, methods with `this`,
  `pub func`, `static func origin(): P` works (call `P.origin()`), `static let symbol: string = "m";` works (`Meters.symbol`).
  Unit struct `struct Marker {}` + `Marker()` works and prints `Marker()`. No tuple structs: use a 1-field struct (newtype) or a tuple type.
  Generic struct methods may use T (`pub func get(): T`). Struct may `implements Iface` (and be stored as `list[Iface]`).
  `let P(x = px, y = py) = p;` destructuring WORKS; struct patterns inside `match` arms do NOT parse.
  Struct fields cannot hold class instances (E_STRUCT_CLASS_FIELD). Params are `reads` by default; `edits p: P` + call `f(edits: p)`.
- Operators: `struct V implements Add[V, V] { pub operator func +(o: V): V {...} }`; `Equatable[T]` with `operator func ==`; `Comparable[T]` with `compareTo` gives `<`.
- Enum: payload `enum Shape { Circle(radius: float), Rect(w: float, h: float), Point, }` (commas); unit-only `enum Dir { North; South; }`.
  Named-field variant `Move { x: int; y: int }` works. Construct `Shape.Circle(radius = 1.0)`. Match arms bare `Circle(r) =>`, guards `if (...)`,
  `_`, nested `Ok(Some(n))`, literal patterns, tuple patterns `(1, s) =>`. No or-patterns. Exhaustiveness enforced for enums.
  `e is E.A` then `e.x` / `e.0` payload access. Enum values print `Warn("s2 hot")`, `Circle(5.5)`, `Point`.
  NO methods inside enum bodies (parse error) -> use free functions taking the enum.
  Generic/recursive enums ok (`enum Tree[T] { Leaf(value: T), Node(left: Tree[T], right: Tree[T]) }`).
- Interfaces: `interface I[Out] { func f(): Out; func g(): int { default body } }`, `class C implements I[int]`, struct implements too.
  `Self` as a parameter type in an interface does NOT work (requires the interface type). Interface with `static let`/`static func`
  declared ok but calling `U.scale()` on a type parameter fails at run time (TypeError: no method on None) -> don't.
  Type alias inside a class body is rejected (`type` reserved as field name) -> module-level only.
- Generics: `func f[T](...)`, `where T: Comparable[T], T: Hashable` (commas), also `where T: Describe, T: Weighted` with user interfaces (methods callable).
  `where T: Add[T, T]` untested. Class bound in brackets `class Sorted[T: Comparable[T]]` works for `<`. `class C where ...` does NOT parse.
  Explicit type arg call `f[int](...)`. Generic class needs annotated binding: `let s: Stack[int] = Stack();`.
  Generic multi-param `func parseAll[P, O](p: P, ...) where P: Parser[O]` works. `fn(int): int` function types; `type Pred[T] = fn(T): bool;`.
  `struct Snap[T: ValueType]` accepted (bound NOT enforced in loup run).
- Type aliases: `type Celsius = float;` `type AppResult[T] = Result[T, string];` transparent.
- Collections: list `push/pop/remove(i)/length/contains/indexOf/first/last/join/sort(cmp)/reverse/clone/map/filter/reduce(init, f)`,
  comprehension `[x * x for x in xs if x > 1]`, `0..n` ranges, dict `d[k]` (KeyError), `d.get(k)` Option, `keys/values/entries`, set literal `{1, 2}`.
  BUG: dict/set lookups with struct, enum or TUPLE keys never find the entry (use string/int keys).
- Classes: `class A { pub let x: int; var n: int = 0; new(x: int) { this.x = x; } pub modifier func bump(): void {...} }`;
  modifier calls need `safe { }` or `safe func`. Generated ctor positional `A(1)` if `new` declared; named when no `new`.
- Ownership verbs: `takes j: Job` + `run(takes: j)`; `unique let u = Job(9); let moved = u;`; `shares`; `weak var parent: Folder?`.
- Concurrency: `async func f(): Task[T]`, `await f()` at top level; `Thread.spawnWith(func() => ...)` + `h.join()`, `list[ThreadHandle[int]]`;
  `Thread.spawn(func() {...})`; `Mutex.new(0)`, `m.withLock(func(g: MutexGuard[int]) { g.set(g.get() + 5); })`; `await spawnBlocking(func() => ...)`.
  BROKEN: `await group { x = spawn f(); }` -> "cannot assign 'Task[int]' to 'int'".
- Tests: `from debug.assert import (expect, expectEq, expectNeq, expectSome, expectThrows, expectNear, expectContains);`
  `expectEq(actual, expected, context)`, `expectThrows(func(): void { ... }, "ctx")` returns the Exception. `loup test` counts files.


## More gotchas learned in b0001 (all verified)

- Every row needs `@@@LOUP_TOPIC <short noun phrase>` (checker requires `loup_topic`), placed after `@@@ROW`.
- Generic STRUCT with a `list[T]` / `dict` field: needs `struct S[T: ValueType]`; and a generic func taking it by `edits`
  (`func put[T: ValueType](edits s: S[T], ...)`) still fails E_STRUCT_CLASS_FIELD -> make such containers a CLASS with `modifier` methods + `safe {}`.
  A defaulted field `var slots: list[T] = [];` in a generic struct also fails; classes are fine.
- A struct field whose type is an INTERFACE counts as a class type (E_STRUCT_CLASS_FIELD) -> use a class with `let` fields + `new`.
- Explicit TUPLE type argument `f[(int, int)](x)` crashes the interpreter ("string index must be an int"). Non-tuple explicit args (`f[HttpReport](p)`) are fine.
- Return-type inference through a struct that implements a generic interface (`reduceChunks(MeanReducer(), ...)` where param is `Reducer[A]`)
  yields `T0` when the result is bound to an annotated/destructured binding or passed on to a typed param ("expected 'HttpReport', found 'T0'",
  "type is not indexable"). Workaround: first bind the struct to an interface-typed binding (`let m: Reducer[(int, int)] = MeanReducer();`)
  or pass an explicit non-tuple type argument. Printing the result directly works.
- TUPLE PATTERNS WITH ENUM VARIANTS ARE BROKEN: `match (s, e) { (Idle, Coin) => ..., (V.Idle, I.Go) => ... }` -> variants act as
  bindings, the first arm always matches. Use nested `match` (outer on one value, inner on the other). Tuple patterns with literals are OK.
- `"..."` escapes `\"` inside an i-string print the backslash; avoid quotes inside interpolated strings.
- `for (ch in s.chars())` yields 1-char STRINGS (no `.isDigit()`); use `"0123456789".contains(ch)`.
- Reserved words seen: `final`, `type` (as a field), `where` (as a field), `pub`/`func` inside enum bodies.
- bytes: no `+`, no `bytes.fromHex`, no `string.toBytes()`; use `list[uint8]` for byte buffers (`(v & 255) as uint8`).
- A union `uint16 | uint32` cannot be told apart at run time (MatchError); unions of distinct kinds (`int | string`) work with `is`/type patterns.
- Flaky: `IoError: read_text failed on '.../.loup-pkg-scan...txt'` happens under concurrent runs -> just rerun the checker.
- Generic interface methods (`func apply[U](...)` inside an interface) -> "undefined type 'U'".
- Interface inheritance with generics works: `interface Keyed[I, K] : Source[I] { ... }`.
- `gen func f(): Iterable[int] { yield ...; }` works with `for`.
- Class `Iterator[T]` with `pub modifier func next(): Option[T]` + `Iterable[T]` with `iter()` works in `for`.

## Rust topic -> Loup concept mapping

| Rust topic | Loup counterpart used |
|---|---|
| Associated types | No associated types in Loup. Use generic interface type parameters (`interface Parser[Out]`, `struct IntParser implements Parser[int]`), a second type parameter bound in `where P: Parser[O]`, `static let` constants on implementing structs (associated consts), and module-level type aliases to name the output type. |
| Structs (Tuple, Unit, Classic) | `struct` with named fields + named-arg ctor; tuple structs -> tuple types `(int, int)` or a one-field "newtype" struct; unit struct -> `struct Marker {}`. |
| Primitive types | int/int8..uint64/float/float32/bool/char/string/bytes, checked fixed-width overflow, `as` conversion. |
| Type aliases | `type X = T;` / generic `type R[T] = Result[T, E];` (transparent). |
| Enums and Pattern Matching | `enum` + `match`, guards, nested patterns, exhaustiveness. |
| Generic types | generic struct/class/enum/func, `where` bounds. |
| Option and Result | `Option[T]` / `T?`, `Result[T, E]`, `?`, `??`, `?.`, `From[E]`, `attempt`. |
| PhantomData | phantom type parameter on a generic struct (`struct Qty[U] { amount: float; }` with marker structs `struct Meters {}`), typestate `Conn[Open]`, `Id[User]`. Spec + Stage0 checker treat `Qty[Meters]`/`Qty[Feet]` as distinct (Stage0: "cannot assign 'Qty[Meters]' to binding 'c' of type 'Qty[Feet]'"); see bug below. |
| Trait bounds | `where T: Iface[T]`, multiple bounds by commas, bracket bounds on classes, `ValueType`. |
| "memory safety" (relationship kind) | value semantics of structs/enums/tuples/collections, ARC classes, no null, checked index/overflow, ownership verbs reads/edits/takes/shares, `unique let`, `modifier`/`safe`, `weak`, `Sendable` checks for threads. |
| contexts: async task / threads | `async func`/`await`, `Thread.spawnWith` + join, `Mutex.new`. |
| context: embedded system | fixed-width ints, fixed-size buffers in a script; freestanding mode is in loup-books/loup-freestanding (not runnable here). |
| context: library crate | Loup module / package with `pub` items. |

## Toolchain bugs found (self-hosted `loup run`)

1. User generic type arguments are not checked: `let bs: Box[string] = Box[int]-value` and passing `Qty[Meters]` to a `Qty[Feet]`
   parameter are accepted (Stage0 `loup-bootstrap run` rejects both). Built-in `list[int]` -> `list[string]` is rejected.
2. dict/set keyed by struct, enum or tuple: lookup with an equal value never finds the entry.
3. `await group { x = spawn f(); }` -> "cannot assign 'Task[int]' to 'int'" (book Listing 13-4 fails).
4. `wrapping T` type undefined; `@overflowWrapping` ignored; `T.checkedAdd` etc. missing.
5. Calling a static interface member through a type parameter (`U.scale()`) fails at run time (no method on None).
6. `Self` in interface method signatures is treated as the interface type.
7. `ValueType` bound not enforced.
8. Fixed-width type lost through inference: `var c = start` (start: uint16) and `xs[0] * 30i16` (xs: list[int16]) do
   unchecked arithmetic (printed 65540 / 36000). `2u16 ** 20u16` unchecked. `-1 as uint8` with a literal operand prints -1.
   (Plain `int` overflow also wraps silently.) Annotating the binding restores checking.
9. Value semantics broken by aliasing: `cfg.inner with (f = v)` mutates `cfg.inner`; `x with (...)` / `x.f = v` on a struct
   obtained from `dict.get(k).unwrap()` mutates the dict's stored entry.
10. `?` inside a function whose declared return type is a generic Result ALIAS -> E_PROPAGATE_WRONG_RETURN.
11. `xs[i](v)` (call a function stored in a list) parses `xs[i]` as type arguments ("undefined type 'i'").
12. Lambdas returning an if-expression with list concat, and comprehensions producing i-strings, infer `Any`.
13. Generic struct with `list[T]` field rejected (E_STRUCT_CLASS_FIELD) even with `T: ValueType`; explicit tuple type args
    `f[(int,int)](..)` crash; inference through struct implementing a generic interface yields `T0`; tuple patterns with enum
    variants bind instead of test; `Mutex.new` only typed for int payloads; `float ** fractional` unsupported.
14. User interface names `Closeable`/`Releasable` clash with stdlib interfaces ("defined by more than one module").
15. Hex integer literal patterns in `match` never match (`match 11 { 0x0B => ... }` falls through; decimal `11 =>` works). Repro: `match c { 0x01 => "h1", _ => "other" }` with c=1 gives "other". Rows fixed: b0008 d29e47d3, b0027 48337d4f.
16. An imported `pub type` alias is undefined (E0001) in the importing script's function signatures and in its own `type` declarations; a top-level `let x: list[Alias]` works. Repro: lib `pub type Code = uint8;`, main `from ali import (Code); func f(c: Code): int {...}` -> undefined type 'Code'. Workaround: spell the underlying type in harness signatures (b0048, b0049).
17. `Mutex[uint32]`: `Mutex.new(0u32)` and `g.set(<uint32>)` are rejected ("expected 'int', found 'uint32'"); Mutex only took int here. Workaround: Mutex[int] + explicit narrowing (b0048 ee4311bf).

## Domains / frames used (keep varying)

(see per-batch txt files; each worker keeps its own list)

## Gotchas learned in b0002/b0003

- Arithmetic on fixed-width STRUCT FIELDS is not overflow-checked (`this.level + other.level` with int16 fields gave 39000). Compute in
  `int`, clamp, then `as int16` (the conversion IS checked).
- A class can declare only ONE `From[E]` (two `static func from` overloads -> "method 'from' ... requires 'AgeError'").
- Generators (`gen func ... Iterable[T]`) run EAGERLY to completion before the consumer sees the first item (spec says lazy). Never claim laziness.
- `Mutex.new((0, 0))` with a tuple mis-types (expects int). Use a struct payload: `Mutex[Progress]`.
- Under heavy machine load (load avg ~50 from other agents) every `loup run` takes 40s+ and the checker's 30s timeout fails all rows.
  Pre-run serially with scratch `prerun.py bNNNN [idprefix..]` (400s timeout), then rerun the checker when load drops.
- `(await f(x))?` works inside an async func returning Task[Result[..]].
- `safe func g[T](edits x: Iface[T])` + calling with an interface-typed `let` binding works.
- `Mutex.new(x)` is typed as Mutex[int] ONLY in the self-hosted checker (struct/dict/tuple payloads -> "argument 1 of 'new': expected 'int'"). Use Mutex[int] counters.
- `s.indexOf(sub, start)` not supported (1 arg only): use `start + s[start:].indexOf(sub)`.
- `fns[c](arg)` (call the result of indexing) parses as an explicit generic call -> "undefined type 'c'". Bind first: `let f = fns[c]; f(arg)`.
- `from` is reserved (parameter names) -> use origin/dest.
- BUG: `opt?.field` on an `Option[Struct]` yields the whole struct, not the field (printed `Doc(...)`). Use `match` / `.map(func(d: Doc) => d.author)`.
- `local` is reserved (binding names).
- `expectEq(a, b, ctx)` on LISTS/DICTS compares by identity (fails even when equal, message shows equal values). Use
  `expect(a == b, ...)` or compare `repr(...)` strings. Structs/enums/scalars are fine with expectEq.
- More reserved words: `attempt`, `unreachable`, `consume`, `shared`, `local`, `from`, `final`.
- Range `a..b` only allowed as a for/comprehension source: `[f(i) for i in 0..n]`, never `[0..n]` or `(0..n).map`.
- Block lambdas used as values in map need an explicit return type: `func(r: T): string { ... }`.
- Union of structs: `match` type patterns `IpT(x)` bind None at run time -> use `if (t is IpT) {...} if (t is CidrT) {...}`; the else branch is NOT narrowed.
- Tuple with Any element: returning `("x", Profile(...))` where `(string, Any)` expected fails; bind `let v: Any = ...` first.
- A struct cannot hold a `Mutex` (class type); a class holding one isn't Sendable -> pass `Mutex[int]` around directly (alias `type HitCounter = Mutex[int];`).
- `==` on two LISTS or DICTS compares IDENTITY (per spec; collections compare by elements only inside structs/tuples). Compare contents with
  `repr(a) == repr(b)` (or element-wise). Structs, tuples, enums compare structurally.
- MatchError has an empty `message`; catch `(MatchError as e)` and print your own text.
- i-strings (`i"..."`) do NOT process escapes: `\n`, `\"`, `\\` print literally. Use plain "..." strings concatenated with `+` for escapes.
- A literal brace in an i-string needs no escape: i"{'a': {$ x $}}" prints {'a': 3}; \{ prints the backslash.
- Calling a function-typed STRUCT FIELD as `r.check(x)` is dispatched as a method ("no method 'check' on Validator"). Bind first: `let f = r.check; f(x)`.
- Generic struct fields read from outside the struct may need `pub` (E_FIELD_PRIVATE "member 'items' of class 'FrozenRegistry' is private").
- Closures assigning an outer module `var` need `global name;` as the first statement (`nonlocal` for an enclosing function's var).
- Nested i-string inside an interpolation `{$ f(func(o) => i"...") $}` does not parse; bind the value first.
- A generic struct with `list[T]` field constructed inside a generic function fails E_STRUCT_CLASS_FIELD even with ValueType -> use a class with `pub let` fields.
- `unique` is reserved too.

## Progress log
- b0001-b0054 verified ok (ALL 54 batches) (2026-11-18). Workflow: write bNNNN.txt in one go, run checker, fix from verify.json, rerun.
  Helper scripts in scratch: openings.py (opening counts / near-dups), prerun.py (serial long-timeout runner).
- `reads`/`edits`/`takes`/`shares` are reserved (parameter names). `let x = match ... { ... None ... }` may need an annotation (cannot infer from bare None).
- `with` on an instance of a generic struct fails ("expected 'T0'"); construct a new value instead.
- `string * int` repetition is not supported; use `["x" for i in 0..n].join("")`.
- Negative literal patterns (`-16 => ...`) don't parse; use `c if (c == -16) => ...`. Explanation must be >= 120 chars.
- (b0021-b0023) `expect`/`expectEq` REQUIRE the context-message argument (arity error otherwise). `sealed`, `unique` are reserved too.
  `string.codePointAt` does not exist; use `s.byteAt(i)`. `char.of(n).map(...) ?? x` mistypes; match the Option instead.
- (b0024) CHECKER RULE: instruction+explanation+CODE must not match TOOLCHAIN_TALK ("self-hosted", "today's/current
  toolchain|interpreter", "does not yet", "bug in the", version-like `1.2x`/`1.3x` incl. float literals like 1.25!). Teach per
  spec; avoid the construct. Rewrote 25 older rows in b0002-b0021 to comply and re-verified.
- (b0025) no `list.sorted()` (use `clone()` + `sort(cmp)`), no `removeAt` (use `remove(i)`), no `float.sqrt()/.round()` (import from core.math).
- (b0028) `gen` and `spawn` are reserved/special (field `gen` fails to parse; user `func spawn` mis-resolves). No int->hex
  formatting exists: never print `0x{$ v $}` (it shows decimal); say "address 72" instead.
- (b0030) BUG: `var c = start` (start: uint16 param) and `xs[0] * 30i16` (xs: list[int16]) lose the fixed-width type, so the
  arithmetic is unchecked (65540 printed). Always annotate (`var c: uint16 = start;`, `let a: int16 = xs[0];`). `shared` reserved.
- (b0031) `attempt` reserved again (bit me twice). `float ** fractional` unsupported in interpreter. `-1 as uint8` with a literal
  operand prints -1 (unchecked); via a variable it throws. chars() items are strings: `c.byteAt(0)` gives the UTF-8 lead byte.
- (b0031) BUG: `**` on uint16 values is unchecked (2u16 ** 20u16 printed 1048576); demonstrate overflow with `*` instead.
- (b0033) a comprehension producing i-strings infers list[Any] (slicing fails) -> annotate list[string]. `from` reserved in tuple patterns too.
- (b0035) `override`, `local` reserved. Struct field defaults `var x: uint16 = 60;` work and NodeConfig() uses them.
- (b0036) struct fields must be declared `var` to be assigned (p.x = ..., edits params); `let`-style fields are immutable even on a var binding. Class field writes from a function need a modifier method + `edits` param + safe {}.
- (b0038) BUG: `cfg.inner with (f = v)` (with on a nested struct FIELD) mutates the original cfg.inner (aliasing; value
  semantics broken). Workaround: construct the new inner struct explicitly, then `cfg with (inner = newInner)`.
  `attempt`/`local` reserved again as field/binding names.
- (b0039) `consume` reserved (function name); `fn` is a keyword (field name). 
- (b0044) interface default methods work through bounds; generic interfaces (Conv[A,B]) work; modifier calls on a class param need `edits` (also for async funcs).
- (b0047) BUG: `var mine = dict.get(k).unwrap(); mine.f = 999;` mutates the struct stored in the dict (aliasing). Use `with`
  to derive a new value instead. User interface named `Closeable` clashes with a stdlib interface (rename).
  ALSO: `x with (...)` where x came from dict.get(...).unwrap() mutates the dict's entry too. Build a fresh struct
  explicitly (`Profile(name = x.name, visits = 999)`). `Releasable` also clashes with a stdlib interface name.
- (b0048) BUG: `?` inside a function whose declared return type is a generic Result ALIAS (`LibResult[T]`) gives
  E_PROPAGATE_WRONG_RETURN; spell the return type out (`Result[T, E]`). Classes captured by Thread.spawn closures must
  `implements Sendable` (var fields must be Mutex/RwLock/Atomic).
- (b0050) `xs[i](v)` (calling a function stored in a list) parses `xs[i]` as type args -> bind `let f = xs[i];` first.
  Lambdas whose body is an if-expression with list concat (`acc + [x]`) infer Any -> use named funcs / explicit vars.
- (rework) PORTABLE LIB pattern verified: @@@LIB_NAME x / @@@LIB `@mode(portable)` + harness `from x import (...)`.
  Works in portable: interfaces + structs implementing them, generic funcs with `where A: Iface[C]` (call with explicit
  type args `f[A, C](..)` — inference yields T1), Option/Result, tuples, enums (commas), `pub let` struct fields,
  `pub const`, `as uint8`, string byteAt/length. Struct `buffer[T,N]` field: interpreter demands it in the ctor
  ("missing required field") -> avoid buffers; keep libs pure (state in, state out).

- Embedded rework (portable LIB + host harness): all 181 flagged rows done (b0001-b0053); sweep_embedded 0, sweep_toolchain_talk 0. 181 rows now carry @@@LIB_NAME; no HOST_SIDE, no check none.
- (portable) `e.key == k` on string fields/params is rejected as an allocating string operation (E_PORTABLE_FEATURE); key portable tables by int. `reads` is reserved as a parameter name.
- (portable) generic struct with `Option[T]` fields built inside a generic function -> E_STRUCT_CLASS_FIELD 'Option[unknown]' even with T: ValueType and explicit type args; use T fields plus a presence bitmask. `~` is not an operator (use `bnot`).
- Tuple-of-enum match bug (team-lead, brief): audit found one row, b0010 7847dae3, which described the bug as language semantics; rewritten as a neutral nested-match decision-table row. No other `match (a, b)` on enum tuples in any LIB or CODE.
- Extra toolchain-state wording missed by sweep_toolchain_talk ("today's `loup run`", "current `loup run`", "crashes the interpreter today") fixed in b0003, b0004 (x3), b0009, b0010, b0011, b0013, b0015, b0017.

## Toolchain gaps found during the audit (lc-ownership, 2026-11-19)
- `list.enumerate()` (core §1-6.8 "In loops"): `type 'list[string]' has no method 'enumerate'`. Rows keep index loops.
- A class implementing only `Iterator[T]` is not accepted by `for (x in obj)`: "type 'C' has no member 'iter'".
- `match` with type patterns over a union of structs (§1-9.5): `func f(t: IpT | CidrT) { return match t { IpT(ip) => ip.addr ..., CidrT(c) => ... }; }`
  fails at run time with `no method 'split' on a value of type None` (the binding is None). `is` narrowing with if/else works.
- Hex and octal integer literals as `match` patterns never match: `match 32768 { 0x8000 => "hex", _ => "other" }` prints
  `other` (same for `0o100000`); decimal literal patterns work. Rows compare with `==` instead.
- `dict` keyed by an enum value: every insert makes a new key (`d[Level.Info]` twice -> `{Info: 1, Info: 1}`, `d.get(Level.Info)`
  is None). Rows key by a string from one exhaustive `keyOf` match instead.
- Whole floats render without `.0` in interpolation / `println` of a bare float (`{$ 4.0 $}` -> `4`), while core §1-16.4
  (repr table: "as the rendering pipeline (whole floats keep `.0`)") says they keep `.0`. Inside an enum or list they print `4.0`.
  Recorded outputs of many rows show `4` / `3` for whole floats; explanations must not describe that as Loup behaviour.
- Spec rule enforced in rows, not by the checker: an async function may not call `Thread.spawn` (runtime §2-1.8.3); rows use
  `spawnBlocking` (§2-1.9.3), which runs. Rows still calling `Thread.spawn*` inside `async func` when found by the scan:
  b0020 bf2091a0, b0022 0d8f1722, b0024 ac63f075, b0037 f1d547f7, b0047 0e696ef8 (all fixed).
- A `match` arm block whose tail is an `if`/`else` expression, in a recursive function, can yield an empty value:
  `Mul(l, r) => { let a = s(l); let b = s(r); if (a == one) { b } else { Expr.Mul(l = a, r = b) } }` printed an empty line
  (d7a6fb6e). The same logic with statement `return`s works. Rows with blank lines in recorded stdout to re-check:
  none left (b0041 f82371d9, b0049 2c20c002 and b0052 5c4b4d79 checked: their blank lines are intended header/body separators).
- A generic struct with a `list[T]` field cannot be constructed inside a generic function: `struct Page[T] { pub let items: list[T]; }`
  built in `func paginate[T](...)` is `E_STRUCT_CLASS_FIELD ... resolves to class type 'list[unknown]'`, also with `T: ValueType` on
  both (core §1-10.3.1 says the check runs against the resolved type). Rows keep a class there.
- Calling a function-typed field directly (`t.render(x)`, `this.producer()`) works on `this`, on parameters and on locals
  built in the same function, so rows call it directly. It fails at run time ("no method 'render' on a value of type
  Exporter") when the struct value came out of a list, a dict lookup / `Option` pattern, or a module-level binding used in
  another function: b0013 a0cf0499 (loop over `list[Validator[T]]`), b0017 11a854ae (module-level `Codec` in a test
  function), b0017 959a43b4 (`Some(e)` from a dict). Those rows keep a local binding (`let render = e.render;`) and do not
  mention it.
- i-strings do not process backslash escapes (`i"a\nb"` keeps the two characters `\n`); rows build such text with plain
  `"..."` pieces and `+` (b0022 3d4e87e1 had repaired the output with `.replace("\\n", "\n")`; b0030 has the same shape).
- Phantom (marker) type arguments are not distinguished by the checker: `func save(p: Payload[Checked])` accepts a
  `Payload[Unchecked]` and runs (core §1-12 makes `Payload[Checked]` and `Payload[Unchecked]` distinct reified types, so the
  call should be a type error). PhantomData rows state the spec rule and never execute the mismatching call.
- A value bound from a `?` expression skips the checked narrowing of a later `as` (§1-4.1.1): with
  `let n = parseInt(p).mapErr(func(e: string) => "bad")?; return Ok(n as uint8);`, `"300"` gives `Ok(300)` (a `uint8`
  holding 300), while the same value bound through `match parseInt(p) { Ok(v) => v, Err(e) => { return Err(..); } }`
  throws `NumericOverflowError` as specified. Rows bind with `match` when the value is narrowed afterwards (b0042 a3757830);
  a scan found no other row narrowing a `?`-bound value.
- `with` on a struct read out of a collection updates the stored element in place (value semantics, §1-10 / §1-10.3):
  `let xs = [P(name = "bo", visits = 1)]; let c = xs[0] with (visits = 50);` leaves `xs[0].visits == 50`; the same
  happens for a `let m = xs[0];` / `d.get(k).unwrap()` binding and for a `for` loop variable. Passing the element to a
  function whose body does the `with` is correct, and so is building the new value with the constructor. A scan of the
  category found one row where the aliasing would be visible (b0047 4359b8f0, which keeps the constructor form); the
  other `with`-on-element sites assign the result back to the same slot or never read the original again.
- `?` inside a function whose declared return type is a generic `Result` alias (`pub type LibResult[T] = Result[T, LibError];`
  `func f(): LibResult[int] { let n = g()?; ... }`) is `E_PROPAGATE_WRONG_RETURN` ("can only be used inside a function
  returning Result"), although aliases are transparent (§1-4.6). b0048 5076acdf uses `match` / `map` in the alias-typed
  functions instead of `?`.
- An imported `pub type` alias is "undefined type" in a function signature of the importing module (§1-4.6 compiler's
  rule, "an alias across modules", says it names its target there): `from bootsteps import (BootStep); func boot(seq:
  list[BootStep]): string` is `E0001 undefined type 'BootStep'` (also `IrqHandler` in a parameter, `Entry` in a local
  alias). Rows b0048 95f2e48c, c52a9fc4 and fb8b7031 spell the target type in the importing module.
