# Loup execution modes: what a training set must demonstrate, mode by mode

This document analyses the seven Loup execution modes one at a time and lists, for each, the language features a
training set has to demonstrate: the syntax variations, the data types and the error-handling variations that belong
to that mode. Every item has an id (`HS-ERR-03`). The rows in `rows/<mode>/` and `data/<mode>.jsonl` give each item
about five prompt/answer variations, and every one of those programs was run, built or booted on the toolchain
(`README.md`, "Verification").

Sources: the Language Reference v1.20 volumes in the Loup repository (`specs/loup-language-core-v1_20.md` §1-2.4 to
§1-2.6 for the modes and the feature matrix; `-runtime-`, `-compilation-` and `-data-` for the rest), the four Loup
books (`loup-books/`, published at https://code-craft.ai/references), the `loup-programmer` skill (toolchain 1.36),
and the toolchain itself (Loup 1.36.2, built from `code-craft-ai-company/loup` at 2b55bf2c).

## How to read the item tables

| Column | Meaning |
|---|---|
| Id | `<mode>-<area>-<nn>`. Mode prefixes: `HS` host.scripted, `HD` host.dual, `HN` host.native, `WS` web.scripted, `WC` web.compiled, `FS` freestanding, `PT` portable. Areas: `SYN` syntax and control flow, `TYP` data types, `ERR` error handling, `OOP` classes/structs/interfaces, `OWN` ownership and memory, `CON` concurrency, `IO` host capabilities and the stdlib, `MOD` modules and the mode's own rules, `HW` hardware, `OPT` performance, `TPL` templates, `UI` web and UI, `XPL` cross-platform code with seams (§8) |
| Demonstrate | What the rows must show, including the syntax variants and data types to rotate through |
| Error variations | The failure paths the rows cover: exceptions, `Result`/`Option`, panics, or compile-time rejections (`reject` rows) |
| St. | Implementation state on Loup 1.36.2: **✓** runs on the toolchain; **◐** partly (the rows use only the working part, and the note says which part); **S** specified only, so the item is listed for completeness and gets no runnable rows |

The **five variations** of an item vary along these axes, so that no two rows of an item are the same program with
renamed identifiers:

1. **Prompt form:** a task ("write…"), a question ("how do I…"), a bug report with a failing snippet ("this fails
   with E_…; why?"), a review or refactor request that pastes code, and a concept question ("explain… with an example").
2. **Domain:** finance, games, embedded, logistics, science, web back ends, CLI tools, healthcare, compilers, and so on.
3. **Data types:** each item rotates the types it can take (`int` / sized ints / `float` / `string` / `bytes` /
   `list` / `dict` / `set` / tuple / struct / enum / class / `Option` / `Result`).
4. **Outcome:** a success path, a handled failure, and, where the item has one, a compile-time rejection showing the
   real diagnostic (`reject` / `fs-reject` rows).
5. **Syntax variant:** the alternative spellings the item lists (e.g. `f(x = 1)` vs `f(x: 1)`, `defer stmt;` vs
   `defer { … }`, `match` vs `??` vs `?`).

## "host.compiled"

The request names a `host.compiled` mode. There is no such mode: §1-2.4 defines seven, and the v1.16 names
`@mode(compiled)` and `@mode(native)` were retired in v1.17 (`E_MODE_UNKNOWN`). "Host, compiled ahead of time" is
covered by two current modes:

- **`host.native`** (`.lphc`): AOT only; the mode for direct machine access.
- **`host.dual`** (`.loup`): one source, run as a script by `loup run` or built to a native binary by `loup build`.

Rows that teach mode choice include this mapping (`HD-MOD-01`, `HN-MOD-01`).

## The modes at a glance

| Mode | Ext. | Entry point | Module scope | Memory | Exceptions | Host capabilities | Verified here by |
|---|---|---|---|---|---|---|---|
| `host.scripted` | `.lpscr` | top-level statements, in order | any statement | ARC | ✓ | `runtime.fs/proc/net`, prelude I/O | `loup run` |
| `host.dual` | `.loup` | `func main(): void\|int` | declarations, constant initialisers | ARC | ✓ | ✓ | `loup run` (script path) |
| `host.native` | `.lphc` | `func main(): void\|int` | as `host.dual` | ARC, `unique` | ✓ | ✓ | `loup run`; `loup build` for native-only features |
| `web.scripted` | `.lpweb` | top-level statements | any statement | ARC | ✓ | none (`E_CAPABILITY_NOT_WEB`) | `loup run` on the host |
| `web.compiled` | `.lpweb` | `func main()` (bootstrap / `loup run`) | as `host.dual` | ARC | ✓ | none | `loup run`; Wasm build where it runs |
| `freestanding` | `.lpfree` | `@entry` function | declarations, `const`, module `var` | static storage, `@allocator` | ✗ (`Result` + `attempt`) | none | `loup build` + QEMU x86_64 boot |
| `portable` | `.loup` | none (library) | declarations, `let` constants, `const` | the importer's | ✗ | ✗ | imported by a `host.scripted` harness and by a freestanding kernel |

The feature matrix of §1-2.6 is the authority for what each mode allows. The sections below take each mode in turn,
say what is special about it, and list its items.

---

## 1. `host.scripted` — scripts on an operating system (`HS`)

**What the mode is.** The script mode of a hosted OS process (§1-2.4.3): `loup run file.lpscr` interprets the file
from the top. It is the mode with the most features: dynamic typing (`Any`, `dynamic class`), the full capability
surface (`runtime.fs`, `runtime.proc`, `runtime.net`), the prelude I/O functions, template fences, async/await,
`ScriptWorker`, `spawnBlocking`, the ownership verbs, `weak`, `runtime.compile`, and the `__name__ == "__main__"`
guard. It does not have `asm`, `@repr`, `Volatile[T]`, `@vectorize`, `Thread`/`ThreadPool` or a `main()` the runtime
calls. Because it is where most code is written, it carries the core-language items; the other modes link back to
them and add what differs.

**Entry and layout.** Top-level statements run in order. A `main()` declared in a script is an ordinary function that
the script calls itself. `args()` / `runtime.args()` give the arguments; `exit(n)` sets the status.

### 1.1 Syntax and control flow

| Id | Item | Demonstrate (syntax variations, data types) | Error variations | St. |
|---|---|---|---|---|
| HS-SYN-01 | File shape and statements | `@mode(host.scripted)` first, `#`/`##` comments, `;` and one statement per line, shebang line | `E_MODE_POSITION`, `E_MODE_UNKNOWN` (`@mode(scripted)`), `//` read as floor division | ✓ |
| HS-SYN-02 | Bindings | `let` / `var` / `const` (with a `const func` call), type annotations vs inference, `T?`, tuple destructuring `let (a, b) = …`, `type` aliases | assigning a `let` (`cannot assign to immutable binding`), `E_CONST_NOT_EVALUABLE` | ✓ |
| HS-SYN-03 | Literals | `1_000_000`, `0xff`/`0b1010`/`0o17`, `2.5e-3`, `c"A"` char, `b"…"` bytes, escapes `\u{1F600}`, multiline `"""` with indentation stripping | `E_LITERAL_OVERFLOW` (`let b: uint8 = 300`) | ✓ |
| HS-SYN-04 | Operators | `/` vs `//` vs `%` on negative ints, `**`, `and/or/not` vs `&&/\|\|/!`, bitwise `& \| ^ bnot << >>`, `+=`, `??`, `?.`, `is`, `as` | `IntegerDivisionError`, `E_NUMERIC_TYPE_MISMATCH` (`1.5 + 2`) | ✓ |
| HS-SYN-05 | Conditionals | `if / else if / else`, `if` as an expression (no ternary), `if const` on a build key | `E_IF_EXPR_NO_ELSE`, `E_BRANCH_NO_VALUE`, `E_CONDITION_PARENS` | ✓ |
| HS-SYN-06 | Loops | `for (x in xs)`, `for (i in 0..n)`, `for (var x in xs)`, C-style `for (var k = 0; …; …)`, `while`, `do { } while ();`, labelled `break outer;`, `continue`, iterating `d.entries()` | `E_BORROW_LOOP_MUTATION` (pushing to the list being iterated) | ✓ |
| HS-SYN-07 | Block loops | `for (block in data by N) { … } tail (rest) { … }` over `bytes` and `list[int]`, `for ((at, block) in data by N)`, `tail (_) {}` | `E_FOR_BLOCK_TAIL_REQUIRED`, `E_FOR_BLOCK_SIZE_NOT_CONST`, `E_BORROW_WRITE` (writing the block) | ✓ |
| HS-SYN-08 | `match` | literals, ranges of guards `n if (n > 0)`, tuples, enum variants with payloads, `Some`/`None`, `Ok`/`Err`, union members `int(n)`, `_`, block arms with a final value, `match` as an expression and as a statement | `Non-exhaustive match`, `E_MATCH_ARITY` | ✓ |
| HS-SYN-09 | Functions | default and named arguments (`f(x = 1)`, `f(x: 1)`), `fn(int): int` types, lambdas `func(x: int) => x * 2`, `noreturn`, rest and keyword-only parameters *(rest and keyword-only parameters do not parse yet)* | calling with a wrong arity/type; `E_NORETURN_RETURNS` | ◐ |
| HS-SYN-10 | Closures | capture by reading, `nonlocal` / `global` for assignment, counters and accumulators, closures stored in a list or dict | `E_GLOBAL_MISSING` (assigning without `nonlocal`) | ✓ |
| HS-SYN-11 | Generators | `gen func … : Iterable[T]` with `yield`, consumed by `for` and comprehensions, infinite generator with `break` | — | ✓ |
| HS-SYN-12 | Comprehensions and slicing | list/set/dict comprehensions with `if`, nested, `xs[1:3]`, `xs[-1]`, `s[0:5]`, step slices, `[0, *xs]` spread | `IndexError` on an out-of-range index | ✓ |
| HS-SYN-13 | Strings and interpolation | `i"…{$ e $}…"`, filters (`upper`, `trim`, `join(", ")`, `default`), string methods (`split`, `replace`, `startsWith`, `index_of`, `repeat`), `len()` vs `byteLength()`, `chars()` | `"n=" + 5` rejected; plain `"{x}"` printed literally | ✓ |
| HS-SYN-14 | `defer` and `with` | `defer stmt;`, `defer { … }` (last first, also on an exception), `with` over a `Scoped[T]` resource | cleanup still runs when the body throws | ✓ |
| HS-SYN-15 | Macros | `macro` / `pub macro`, invocation `name!(args)`, a macro that builds a check or a repeated statement | `E_MACRO_ARITY` (macros are hoisted, so use before declaration is fine) | ✓ |
| HS-SYN-16 | Reserved words and naming | renaming `type`, `match`, `from`, `in`, `new` bindings; contextual words (`by`, `tail`, `weak`) usable as names | `` `type` is a reserved word `` | ✓ |

### 1.2 Data types

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HS-TYP-01 | Integers | `int` (64-bit), `int8…uint64`, explicit `as` conversions, checked arithmetic, `wrapping T`, `T.wrappingAdd` / `checkedMul` (returns `Option`) | `NumericOverflowError`, `E_NUMERIC_TYPE_MISMATCH` between widths | ✓ |
| HS-TYP-02 | Floats | `float`/`float32`, `core.math` (`sqrt`, `floor`, `PI`), `n as float`, `x as int` truncation, NaN/inf checks | `int` + `float` without `as` | ✓ |
| HS-TYP-03 | `bool`, `char`, `bytes` | `c"x"`, `b"\x89PNG"`, `bytes.len()`, `.decode()`, `bytesFromInts` | `readText` of a non-UTF-8 file (`IoError`); `decode()` itself is lossy (U+FFFD) | ✓ |
| HS-TYP-04 | `decimal` and `bigint` | money as `decimal` with scale, factorial in `bigint` | — | S |
| HS-TYP-05 | Lists | `push`, `pop`, `sort(cmp)`, `map`/`filter`/`reduce`, `contains`, `index_of`, value semantics (`var b = a` copies), element-wise `==` | `IndexError`, `pop()` on empty | ✓ |
| HS-TYP-06 | Dicts | literal, `d[k]` vs `d.get(k) ?? d`, `containsKey`, insertion order, `entries()`, `dict[string, Any]` for mixed values | `KeyError` | ✓ |
| HS-TYP-07 | Sets and tuples | `set[T]` add/contains/len, tuple index `t[1]`, tuple return values, tuples as dict keys | — | ✓ |
| HS-TYP-08 | `Option[T]` | `Some`/`None`, `??`, `?.`, `match`, `unwrap_or`, `is_some`, `map`, `expect(msg)`; `x!` vs `x.unwrap()` | `UnwrapError` (catchable) vs `x!` panic (not catchable) | ✓ |
| HS-TYP-09 | `Result[T, E]` | `Ok`/`Err`, `match`, `map_err`, `unwrap_or`, `is_ok`, a string error vs an enum error type | `RenderError` when an `Err` is printed | ✓ |
| HS-TYP-10 | Structs | named construction (`P(x = 1, y = 2)`; positional construction is refused today), defaults, `var` fields, methods, `this with (x = …)`, `==` by fields, value copies | `E_STRUCT_CLASS_FIELD`, assigning an immutable field | ✓ |
| HS-TYP-11 | Enums | unit and payload variants, named payload construction, structural `==`, methods via `match`, enums as state machines | `E_MATCH_ARITY`, missing variant | ✓ |
| HS-TYP-12 | Union types and `Any` | `int \| string` parameters with `match int(n) =>`, `v is string` narrowing, `Any` with `as`, JSON values as `Any` | a failed `as` conversion | ✓ |
| HS-TYP-13 | Type aliases and generics | `type Celsius = float`, `func first[T](xs: list[T]): Option[T]`, `class Stack[T]`, `where T: Comparable[T]` and inline bounds | a type argument that misses the bound | ✓ |
| HS-TYP-14 | Multi-dimensional arrays | `array[float, 2]`, section expressions `a[1:3, :]`, shape | — | ◐ |
| HS-TYP-15 | Complex numbers | `complex64`, `re()`, `im()`, `conj()`, `norm()`, arithmetic | — | ✓ |

### 1.3 Error handling

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HS-ERR-01 | `try`/`catch`/`finally` | one catch, several catches in order, `catch (A \| B as e)`, `finally` for cleanup, reading `e.message` | an exception no clause catches, exit status 1 | ✓ |
| HS-ERR-02 | Throwing built-in exceptions | `ValueError`, `KeyError`, `IndexError`, `IoError` (`e.code`), `CapabilityError`, `NumericOverflowError`, `IntegerDivisionError` | which runtime error each operation raises | ✓ |
| HS-ERR-03 | User exception classes | `class ParseError : Exception {}`, fields on an exception, a hierarchy caught by its base | catching the base vs the leaf | ✓ |
| HS-ERR-04 | Exception chaining | `throw WrapError("…") from e`, walking `cause` | — | ✓ |
| HS-ERR-05 | `Result` and `?` | `?` in a function that returns `Result`, early return, mapping errors at a layer boundary | `E_PROPAGATE_NOT_RESULT` (`?` on an `Option` or outside a `Result` function) | ✓ |
| HS-ERR-06 | `attempt` | `value = attempt parse(x);` inside `try { } catch Err(e) { }`; mixing `attempt` and exceptions | an `Err` taken by the `catch Err` arm | ✓ |
| HS-ERR-07 | Option-based absence | `?? default`, `?.` chains, `expect` with a message, returning `Err` from a `None` arm | `UnwrapError` | ✓ |
| HS-ERR-08 | Panics and `unreachable` | `panic("msg")`, a reached `unreachable`, `x!`; exit 1 and not catchable | contrast with a catchable exception | ✓ |
| HS-ERR-09 | Exit status | `exit(n)`, uncaught exception → 1, `@@@EXPECT_EXIT` rows | — | ✓ |
| HS-ERR-10 | Compile-time diagnostics | reading `file:line:col: error[CODE]: message`; the common fixes (`E_CONDITION_PARENS`, `E_SAFE_CONTEXT_REQUIRED`, `E_VERB_REQUIRED`, `E_OVERRIDE_REQUIRED`) | one `reject` row per diagnostic | ✓ |

### 1.4 Classes, interfaces and ownership

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HS-OOP-01 | Classes | fields (`pub let`, `var` with defaults), `new(...)`, the field constructor `P(x = 1)`, static fields and factories, `this.` | `member 'x' of class 'P' is private`, `E_BARE_FIELD` | ✓ |
| HS-OOP-02 | Inheritance | `class Dog : Animal`, `super(...)`, `super.m()`, `override`, `final`, `abstract class` / `abstract func`, `sealed` | `E_OVERRIDE_REQUIRED`, `E_ABSTRACT_INSTANTIATION` | ✓ |
| HS-OOP-03 | Interfaces | interface with default methods, `implements` several, interface-typed lists, `Comparable[T]` enabling `<`, `Equatable[T]` with `operator func ==` | a class missing a method | ✓ |
| HS-OOP-04 | Operator overloading | `implements Add[T, R]` + `pub operator func +`, `Mul`, `==`; on a struct and on a class | a mismatched operand type | ✓ |
| HS-OOP-05 | `modifier` and `safe` | `modifier` methods, `safe { }` blocks, `safe func`, field assignment from outside | `E_MODIFIER_REQUIRED`, `E_SAFE_CONTEXT_REQUIRED` | ✓ |
| HS-OOP-06 | Parameter verbs | `reads` (default), `edits` with `f(edits: x)`, `takes` with `f(takes: x)`, `shares`, grouped `f(x, edits(x))`, receiver verbs `pub takes func close()` | `E_READS_MUTATION`, `E_VERB_REQUIRED`, `E_USE_AFTER_TAKE`, `E_EDITS_ALIAS` | ✓ |
| HS-OOP-07 | `requires` and `distinct` | `requires edits(dst), distinct(dst, src)` and the call-site `distinct(a, b)` | `E_DISTINCT_ALIAS`, `E_REQUIRES_UNACKNOWLEDGED` | ✓ |
| HS-OOP-08 | Values vs references | list/struct copy vs class sharing, mutation visibility, identity vs `Equatable` | — | ✓ |
| HS-OOP-09 | `unique let` and `borrow` | single-owner bindings, moves, `borrow` parameters, `lifetime ~a` on a function returning a borrow | `E_USE_AFTER_MOVE`, `E_MOVE_OUT_OF_BORROW` | ✓ |
| HS-OOP-10 | `weak` and `dynamic class` | a parent back-pointer `weak var parent: Node?`; a `dynamic class` used as a property bag *(`obj!{expr}` with a computed name does not parse; use `getField`/`setField`)* | reading a weak reference after release | ◐ |

### 1.5 Concurrency

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HS-CON-01 | `async`/`await` | `async func f(): Task[T]`, `await`, top-level `await`, sequential awaits | an exception surfacing at the `await` | ✓ |
| HS-CON-02 | Structured concurrency | `await group { a = spawn f(1); b = spawn f(2); }`, `TaskGroup` | one child failing | ✓ |
| HS-CON-03 | Channels and semaphores | `sync.channel` `channel[T](n)`, `send`/`recv`/`close`, `for (v in rx)`, `sync.semaphore` | `ClosedChannelError` | ✓ |
| HS-CON-04 | `spawnBlocking` and `ScriptWorker` | offloading blocking work and awaiting the `Task` | an exception inside the worker | ✓ |
| HS-CON-05 | `synchronized` classes and `atomic {}` | a counter class guarded by `synchronized`, an `atomic { }` read-modify-write | `E_MODIFIER_REQUIRED` on a guarded method | ✓ |

### 1.6 Host capabilities, stdlib and modules

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HS-IO-01 | Files | prelude `readText`/`writeText`/`exists`, `io.fs` (`readLines`, `listDir`, `walk`, `createDir`, `remove`), `io.path` | `IoError` with `e.code` | ✓ |
| HS-IO-02 | Processes and environment | `exec([...])` and `ProcResult`, `io.proc.run/output`, `env(name)`, `system.env.getOrDefault`, `args()` | a non-zero exit (no throw), a missing variable | ✓ |
| HS-IO-03 | Capabilities | `loup run --deny-all --allow-fs`; `runtime.fs()` style access; why a script fails without a grant | `CapabilityError` with `.capability` | ✓ |
| HS-IO-04 | Data formats | `system.json` (`parse` → `Result[Any, string]`, `stringifyIndented`, `getString`), `data.csv`, `data.toml`, `data.ini`, `data.query` | malformed JSON (`Err`), `TomlParseError` | ✓ |
| HS-IO-05 | Text and regex | `system.text` (`parseInt` → `Result`, `padStart`, `toHex`), `system.regex` (`Regex`, `findFirst`, groups, `Regex.compile` → `Result`) | `RegexError`, `parseInt("4x")` is `Err` | ✓ |
| HS-IO-06 | Collections library | `system.collections` (`sortBy`, `groupBy`, `zip`, `partition`, `chunk`, `distinct`), `structures.priority_queue` | empty-input edge cases | ✓ |
| HS-IO-07 | Time, random, ids | `core.time` (`Instant`, `Duration`, `timeIt`), `core.datetime` (`Date.addDays`), `core.random` (`Random(seed)` in `safe`), `core.uuid` | invalid ISO date | ✓ |
| HS-IO-08 | HTTP handler | `net.http` `Request`/`Response`, a router function tested with `parseRequest` (no socket) | `notFound()`, a bad request line | ✓ |
| HS-MOD-01 | Modules and imports | `from a.b import (x, y as z);`, `import a.b as m;`, `pub` exports, a sibling module, relative imports, `pub from … import` re-export, `__name__ == "__main__"` | `cannot import private symbol`, an import list without parentheses | ✓ |
| HS-MOD-02 | Tests | a `*_test.lpscr` with `func test_*(): void`, `debug.assert` (`expect`, `expectEq`, `expectThrows`, `expectNear`), `testing.skipTest` | a failing assertion's report | ✓ |
| HS-MOD-03 | Cross-mode imports | a script importing a `host.dual` module and a `portable` module; `prefer compiled` | — | ✓ |
| HS-TPL-01 | Template fences | ```` ```(html):(none) ```` and ```` ```(text):(none) ````, `{$ $}`, `{% for (x in xs) %}…{% end %}`, `{% if %}`, `.render({})` | escaping untrusted text | ✓ |
| HS-OPT-01 | Performance habits in scripts | block loops, comprehensions over manual loops, avoiding repeated string `+`, `dict` lookup vs list scan, `prefer compiled` hot module | — | ✓ |

---

## 2. `host.dual` — one source, script or native binary (`HD`)

**What the mode is.** The write-once mode (§1-2.4.4): the same file runs as a script under `loup run` and compiles to
a native binary with `loup build`, with identical behaviour. It is the default for projects (`loup-bootstrap init`
writes `src/main.loup` in `host.dual`). Everything `host.scripted` has at the source level is available, plus
`Thread`/`ThreadPool`, `ThreadLocal`, `@lockOrder`, `@signalSafe`, `extern native` (typed bridge on the script path).
What it forbids is what cannot work on both paths: top-level control flow (`E_TOPLEVEL_CONTROL_AOT`), non-constant
module initialisers, and native-only features (`asm`, `@vectorize`, `native.mem`: `E_NATIVE_ONLY_IN_DUAL`).

**Entry and layout.** `func main(): void` or `func main(): int` with no parameters (`E_MAIN_SIGNATURE` otherwise); the
`int` is the exit status. Arguments come from `runtime.args()`. Module scope holds declarations, `const` and `let`
constants only.

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HD-MOD-01 | Choosing `host.dual` | why a library or project is `host.dual`; the mapping from "host.compiled"; `.loup` extension | `E_MODE_UNKNOWN` for `@mode(compiled)` | ✓ |
| HD-MOD-02 | `main()` entry and exit status | `func main(): void`, `func main(): int` returning 0/2, `runtime.args()` parsing, `exit(n)` | `E_MAIN_SIGNATURE` (`main(args: list[string])`), an uncaught exception exiting 1 | ✓ |
| HD-MOD-03 | No top-level control flow | moving statements into `main()`, constant module initialisers, a `let` table of constants, a module-init function called from `main` | `E_TOPLEVEL_CONTROL_AOT` (also for a `__name__` guard) | ✓ |
| HD-MOD-04 | Projects and manifests | `name.lppkg` (`[build] entry`, `delivery`), `src/` layout, path dependencies, `[options]` read with `if const (options.x)` | an unresolved import | ◐ |
| HD-MOD-05 | Library modules | `pub` API in a `.loup` module imported by a script and by another `host.dual` file; re-exports | `cannot import private symbol` | ✓ |
| HD-SYN-01 | Core language under `main()` | functions, `match`, loops, strings and collections inside `main`; helper functions; `const` tables | — | ✓ |
| HD-TYP-01 | Typed data models | structs/enums/classes as the data model of a small program (inventory, ledger, router table); explicit types at every boundary | `E_NUMERIC_TYPE_MISMATCH` | ✓ |
| HD-ERR-01 | Errors through `main` | exceptions caught in `main` and turned into an exit code; `Result` returned by helpers and matched in `main` | exit status 1 on an uncaught exception; `return 2` on bad usage | ✓ |
| HD-ERR-02 | `Result` pipelines | `?` chains through helper layers; an error enum with payloads; `map_err` at layer boundaries | `E_PROPAGATE_NOT_RESULT` | ✓ |
| HD-OWN-01 | Ownership verbs at API boundaries | `edits` on mutators, `takes` for sinks, `reads` default, `modifier`/`safe` in a library class | `E_USE_AFTER_TAKE`, `E_SAFE_CONTEXT_REQUIRED` | ✓ |
| HD-OWN-02 | `weak` references | parent/child trees, observer lists with `weak var`, `[weak self]` capture | — | ✓ |
| HD-OWN-03 | `consume` and `unique let` | `unique let` builder then `consume` into a shared ARC reference | `E_USE_AFTER_MOVE` | ◐ |
| HD-CON-01 | Threads | `Thread`/`ThreadPool` (script path emulates them), `@lockOrder(n)` on `synchronized` classes, `ThreadLocal[T]` *(`Thread`, `ThreadPool`, `Mutex`, `Atomic`, `Sendable` run; `ThreadLocal[T]` is not defined)* | lock-order violation | ◐ |
| HD-CON-02 | Async in a program | `async func main(): Task[int]`, awaiting helpers | — | ◐ |
| HD-IO-01 | Host I/O in a program | files, processes and environment from `main`, a CLI tool with sub-commands parsed from `runtime.args()` | `IoError`, `CapabilityError` | ✓ |
| HD-MOD-06 | Native modules from scripts | a `host.dual`/`host.native` module imported by a script, `prefer compiled`; what crosses the boundary (ints, strings, lists, dicts) | a script-only type crossing the boundary | ◐ |
| HD-ERR-03 | Dual-path restrictions | the error for each forbidden feature in `host.dual` and the fix (move to `host.native`) | `E_NATIVE_ONLY_IN_DUAL` (`@vectorize`, `native.atomic`), `E_ASM_NOT_COMPILED` (`asm`), `E_TOPLEVEL_CONTROL_AOT` | ✓ |

---

## 3. `host.native` — ahead-of-time native binaries (`HN`)

**What the mode is.** The AOT native mode (§1-2.4.5, Vol 3 §3-2): compiled by LLVM (or Cranelift, or the self-hosted
`loup-llvm`/`loup-llbe`) with ARC, zero-overhead C FFI and direct machine code. It has everything in `host.dual` plus
the features that need machine code: `asm { }` with `@unsafe`, `Volatile[T]` and `volatile borrow`, `@vectorize`,
`native.atomic` fences, `native.mem`, `unique class`, `PinnedRef`/`OwnedHandle`, `for concurrent` with
`@strategy(simd|threadPool)`, LTO/PGO. `loup run` also interprets a `.lphc` file (calling its `main()`), which is how
most rows are verified; rows about native-only features are built.

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HN-MOD-01 | When to use `host.native` | the decision against `host.dual`/`host.scripted`; `.lphc`; `loup build` vs `loup run` of the same file | `E_MODE_UNKNOWN` for `@mode(native)` | ✓ |
| HN-MOD-02 | `main()` and exit codes in a binary | `func main(): int`, `runtime.args()`, `printErr` usage message, return codes | `E_MAIN_SIGNATURE`, `E_TOPLEVEL_CONTROL_AOT` | ✓ |
| HN-SYN-01 | Core language in native code | functions, generics, `match`, collections, strings in a `.lphc` program | — | ✓ |
| HN-TYP-01 | Sized integers and overflow | `uint8…int64` arithmetic, checked conversions, `wrapping uint32` hashes (FNV-1a, CRC), overflow methods | `NumericOverflowError` | ✓ |
| HN-TYP-02 | Structs as values | packed records, value copies, struct methods, `with` copies, arrays of structs | `E_STRUCT_CLASS_FIELD` | ✓ |
| HN-OWN-01 | ARC classes | object graphs, shared references, the cost model of ARC (retain/release), cycles and `weak` | a leak from a cycle without `weak` | ✓ |
| HN-OWN-02 | `unique class` | single-owner handles (`File`, `Socket`), `reads func`, `takes func close()`, moves | `E_USE_AFTER_MOVE`, `E_UNIQUE_CLASS_CONSUME` | ✓ |
| HN-OWN-03 | `borrow`, `excl borrow`, `noescape fn` | read-only borrowed parameters, exclusive borrows of structs, `noescape fn` callbacks (no ARC traffic) | `E_NOESCAPE_ESCAPE` (storing the callback) | ✓ |
| HN-OWN-04 | Lifetimes | `[lifetime ~a]`, `borrow[~a] T` returns, `unowned[~a]` fields | returning a borrow of a local | ◐ |
| HN-OWN-05 | `onstack` and buffers | `onstack var`, `buffer[T, N]` locals and fields for fixed scratch space *(`onstack` is freestanding-only (`E_ONSTACK_NOT_FREESTANDING`); host.native uses `buffer[T, N]`)* | `E_BUFFER_INDEX_RANGE` | ◐ |
| HN-ERR-01 | Exceptions in native code | `try/catch/finally` across calls, user exceptions, exception → exit code; what a binary prints for an uncaught exception | exit status 1 | ✓ |
| HN-ERR-02 | `Result` in hot paths | `Result` and `?` instead of exceptions for expected failures (parsers, decoders) | `E_PROPAGATE_NOT_RESULT` | ✓ |
| HN-ERR-03 | `panic`, `unreachable` and traps | invariants that abort, `unreachable` in a `match` default | not catchable | ✓ |
| HN-HW-01 | Inline assembly | `asm { "rdtsc" out: lo = "=a", hi = "=d" }`, `in:` operands, `clobbers`, `@unsafe("reason")` | `E_ASM_NOT_COMPILED` outside native/freestanding; missing `@unsafe` | ◐ |
| HN-HW-02 | `Volatile[T]` from a hosted process | a register block mapped through UIO; `volatile borrow` parameters | `volatile` outside `borrow` | ◐ |
| HN-HW-03 | `extern native` C FFI | declaring C functions (`strlen`, `getpid`), `OwnedHandle`/`BorrowedHandle`, `@unsafe` boundaries | `FfiError`; calling from a script | ◐ |
| HN-CON-01 | OS threads | `Thread.spawn`, `ThreadPool`, `SharedMutex[T]`, `core.atomic` counters, `Sendable` captures *(runs as a script; `Atomic`/`Mutex` fields do not build natively yet)* | `E_SHARED_FIELD_NOT_SHAREABLE` | ◐ |
| HN-CON-02 | `for concurrent` | data-parallel loops over ranges, `@strategy(simd)` / `@strategy(threadPool)`, disjoint array writes *(runs as a script; native builds refuse `for concurrent`)* | `E_FOR_CONCURRENT_SHARED_MUT`, `E_FOR_CONCURRENT_BREAK_CONTINUE` | ◐ |
| HN-OPT-01 | Block loops for SIMD-shaped code | `for (block in data by 16) … tail (rest)` in checksums, hex encoders, vector sums | `E_FOR_BLOCK_TAIL_REQUIRED` | ✓ |
| HN-OPT-02 | Seams | a `seam` with a `default` and a `when (target.arch == "x86_64" and build.lane_compiled)` arm; `seam.member(...)` fallback | `E_SEAM_SIGNATURE`, `E_SEAM_MEMBER_MISSING` | ✓ |
| HN-OPT-03 | Compile-time evaluation | `const func` tables (CRC table, powers), `if const (target.arch == …)`, `const` aggregates | `E_CONST_NOT_EVALUABLE` | ✓ |
| HN-OPT-04 | `@vectorize` and build flags | `@vectorize` on a loop, `--lto`, PGO profiles, `--release` | `E_VECTORIZE_WRONG_MODE` in scripted modes | ◐ |

---

## 4. `web.scripted` — Loup in the page (`WS`)

**What the mode is.** The browser script mode (§1-2.4.1): source delivered to the browser and run by the runtime
(`loup-rt.wasm` + `loup-web.js` run `<script type="text/loup">`). It has the language and the stdlib minus the host
capabilities: `runtime.fs/proc/net` are `E_CAPABILITY_NOT_WEB`; the browser modules are `web.dom`, `web.storage`,
`web.js`, `web.components` and `ui.web`. Top-level statements run in order. `loup run app.lpweb` runs the same file on
the host, which is how its language rows are verified; DOM rows can only run in a page (`none` rows with the reason).

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| WS-MOD-01 | Mode and file | `@mode(web.scripted)`, `.lpweb`, top-level statements, one entry script per page, `<script type="text/loup">` | `E_MODE_POSITION` | ✓ |
| WS-SYN-01 | Core language in the browser | variables, functions, closures, `match`, collections, interpolation in page logic (cart totals, form validation) | — | ✓ |
| WS-TYP-01 | Page data models | structs/enums for UI state (todo items, filter enum), `Option` for missing form fields, dicts for lookup | `KeyError` | ✓ |
| WS-ERR-01 | Validation and error reporting | `Result`-returning validators, `try/catch` around parsing user input, messages for the user | a thrown `ValueError` caught at the event boundary | ✓ |
| WS-ERR-02 | Host capabilities are absent | why `readText`/`runtime.fs` cannot be used in the browser, and what to use instead (`web.storage`, `fetch`) *(`E_CAPABILITY_NOT_WEB` is not reported yet; in the page the call fails with "capability 'fs' is not available")* | `E_CAPABILITY_NOT_WEB` / `CapabilityError` | ◐ |
| WS-TPL-01 | HTML and CSS fences | ```` ```(html):(none) ```` rendering a list, CSS fences, `{% for %}`/`{% if %}` | escaping user text | ✓ |
| WS-UI-01 | DOM and events (`web.dom`) | querying elements, setting text, click handlers, timers *(runs only in a page; rows verified in Chrome on the browser runtime)* | — (runs only in a page) | ✓ |
| WS-UI-02 | Storage (`web.storage`) | `localStorage` persistence of settings *(runs only in a page; rows verified in Chrome on the browser runtime)* | missing key → `None` | ✓ |
| WS-UI-03 | Signals and components (`ui.web`) | `signal`, element builders, `mount`; a counter and a filtered list *(runs only in a page; rows verified in Chrome on the browser runtime)* | — | ✓ |
| WS-UI-04 | JS interop (`web.js`) | calling a JS function with string arguments and being called back *(runs only in a page; rows verified in Chrome on the browser runtime)* | — | ✓ |
| WS-CON-01 | Async in the page | `async` handlers, `await` on a fetch-like task | an exception surfacing at the call | ◐ |
| WS-CON-02 | Threads in the page | `Thread.spawnWith` / `join` fan-out, `ThreadPool`, a `Sendable` class with `Atomic[T]` / `Mutex[T]` fields; results that do not depend on thread timing | `E_NON_SENDABLE_CAPTURE`, an exception raised again by `join()` | ✓ |
| WS-MOD-02 | Modules in the browser | importing a `.lpweb` module, `pub` API, stdlib imports allowed in `web.scripted` | importing a host-only module | ✓ |

---

## 5. `web.compiled` — Wasm built ahead of time (`WC`)

**What the mode is.** The browser AOT mode (§1-2.4.2, Vol 3 §3-1): compiled to a `.wasm` module at build time. Same
language as `web.scripted` plus build-time constructs (`asm` in Wasm with `@unsafe`, the Wasm subset of `@repr`,
`for concurrent @strategy(simd)` to Wasm SIMD); module scope holds declarations only (`E_TOPLEVEL_CONTROL_AOT`), and
`Any`/`dynamic class` draw `W_ANY_IN_AOT_MODE`. On the current toolchain a `web.compiled` file cannot import standard
library modules (`E_COMPILED_IMPORT_SCRIPTED`). Rows are verified with `loup run` and, where the program fits what
Wasm builds run today, with a Wasm build run under `loup-launcher --run-bare`.

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| WC-MOD-01 | Mode and entry | `@mode(web.compiled)`, `func main()`, declarations-only module scope, `namespace` after `@mode` | `E_TOPLEVEL_CONTROL_AOT`, `E_MODE_POSITION` | ✓ |
| WC-MOD-02 | Self-contained modules | pure computation without stdlib imports (math, formatting by hand, parsing) | `E_COMPILED_IMPORT_SCRIPTED` | ✓ |
| WC-SYN-01 | Core language compiled to Wasm | functions, loops, `match`, structs, enums, lists in a compute kernel (image filter, pricing, scoring) | — | ✓ |
| WC-TYP-01 | Typed numeric code | `int32`/`float32` for Wasm-friendly data, explicit conversions, `wrapping uint32` hashing | `NumericOverflowError` | ✓ |
| WC-ERR-01 | Errors in compiled web code | `Result` returns to the caller, `try/catch` in `main`, `throw` instead of `panic` | exception escaping `main` | ✓ |
| WC-TYP-02 | Avoiding `Any` | typed alternatives to `Any`/`dynamic class` and the advisory | `W_ANY_IN_AOT_MODE` | ✓ |
| WC-OPT-01 | Wasm-oriented performance | block loops, `const func` tables, structs over classes, `for concurrent @strategy(simd)` | `E_FOR_CONCURRENT_STRATEGY_NOT_AVAILABLE` in `web.scripted` | ◐ |
| WC-HW-01 | Build-time-only constructs | `asm { }` Wasm with `@unsafe`, `@repr` subset; why they make the file one-way (not JIT-deliverable) | `asm` in `web.scripted` | S |
| WC-UI-01 | Exports to JavaScript | `@jsexport` functions, `extern js` imports | — | S |
| WC-MOD-03 | Wasm build and run | `loup build --target browser` / `--target cli`, running the module | — | ✓ |
| WC-CON-01 | Threads in compiled web code | `Thread.spawnWith` / `join`, `ThreadPool`, `Sendable` classes with `Atomic[T]` / `Mutex[T]` fields, built to Wasm and run | `E_SENDABLE_UNPROTECTED_VAR`, an exception raised again by `join()` *(in a Wasm build it escapes at the spawn: loup#4915)* | ◐ |

---

## 6. `freestanding` — bare metal (`FS`)

**What the mode is.** No OS, no libc, no Loup runtime (§1-2.4.6, Vol 3 §3-3): kernels, bootloaders, firmware. The
entry is an `@entry` function wired to the linker's entry symbol; a manifest with `[build] mode = "freestanding"`,
`arch` and a `[linker] script` is required. There are no exceptions (`E_FREESTANDING_EXCEPTIONS`): errors are
`Result`/`Option`, `?`, and `attempt` in a `try` with only `catch Err` arms. There is no heap by default (classes need
an `@allocator`), no growable collections, no string building, no async, no `Any`. In exchange it has `asm`,
`Volatile[T]`, `volatile borrow`, `@repr`/`@align`/`@section`, `@interrupt`/`@naked`/`@callconv`,
`@panic_handler`, `@interruptSafe`/`InterruptGuard`, `buffer[T, N]` and overlays, `MaybeUninit`, `PartialInit`,
`reinterpret`, `DmaBuffer`, `native.atomic.hwFence`. Integer arithmetic is checked and calls the panic handler on
overflow, division by zero or a trapped bounds check.

Rows are verified by building the kernel and booting it under QEMU (x86_64): a row supplies `src/app.lpfree` with
`appMain()`, and the kit in `tools/fskit_x86_64` supplies the boot code, the serial console (`putc`, `putStr`,
`putLine`, `putInt`) and a panic handler that prints `PANIC`. Rows about entry points, interrupts, sections and panic
policy supply a whole package and are built (`fs-check`) or rejected (`fs-reject`).

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| FS-MOD-01 | Package and entry | manifest (`[build] mode/arch/panic`, `[linker] script/entry`, `[freestanding]`), one `@entry` function, never returning (`while (true) {}` / `hlt`) | `E-BUILD-FREESTANDING` without a linker script; `main()` instead of `@entry` (`E-BUILD-NO-ENTRY` at link) | ✓ |
| FS-MOD-02 | Module scope | `const` registers and sizes, module `var` state, `let` tables, no top-level statements, `@section` placement of data | `E_TOPLEVEL_CONTROL_AOT` | ✓ |
| FS-SYN-01 | Functions and control flow | `while`, counted loops, `for (i in 0..n)`, `match` on integers and enums, early returns, recursion depth awareness | — | ✓ |
| FS-SYN-02 | Block loops over buffers | `for (block in buf by 4) … tail (rest)` over `buffer[uint8, N]` (checksum, packet parse); `tail` omitted when `N` divides `M` *(with `bounds = "trap"` the build fails internally; rows use a manifest without it)* | `E_FOR_BLOCK_TAIL_REQUIRED` / `E_FOR_BLOCK_TAIL_UNREACHABLE` | ◐ |
| FS-TYP-01 | Integer widths and checked arithmetic | `uint8…uint64`, `as` casts, overflow traps, `wrapping uint32` for checksums, `@overflowWrapping`, explicit overflow methods | an overflow reaching the panic handler (PANIC row) | ✓ |
| FS-TYP-02 | Structs and layout | structs as values, `@repr(C)` / `@repr(packed)`, `@align(n)`, `size_of[T]()` / `align_of[T]()` | — | ✓ |
| FS-TYP-03 | Enums and `match` | state machines (UART, protocol parser), payload enums, exhaustive matches, enum error codes | — | ✓ |
| FS-TYP-04 | `buffer[T, N]` | locals (zero-filled), struct fields, constant-index checks, run-time bounds with `bounds = "trap"`, passing buffers | `E_BUFFER_INDEX_RANGE` (constant index); a trapped run-time index (PANIC) | ✓ |
| FS-TYP-05 | Strings without a heap | string literals, `byteLength()`, `byteAt(i)`, `==`; printing through a byte sink | interpolation and `println` fail at link time; build output byte by byte (string `+` is not refused yet, so rows never use it) | ✓ |
| FS-TYP-06 | `Option` and `Result` values | returning `Option` from lookups, `Result[int, ErrCode]`, `??` defaults | — | ✓ |
| FS-ERR-01 | `Result` and `?` | error enums, `?` propagation through driver layers | `E_FREESTANDING_EXCEPTIONS` (`throw`) | ✓ |
| FS-ERR-02 | `attempt` | `value = attempt f();` in `try { } catch Err(e) { }`, defaults on failure | a `catch (X as e)` exception clause refused | ✓ |
| FS-ERR-03 | Panic policy | `[build] panic = "halt" \| "abort" \| "custom"`, `@panic_handler(msg, file, line): noreturn`, what triggers it (`panic`, `unreachable`, `x!`, overflow, bounds) | `E_PANIC_HANDLER_SIG` (returning `void`) | ✓ |
| FS-HW-01 | MMIO with `Volatile[T]` | `Volatile[uint8].at(addr).read()/.write()/.modify()`, endian variants, `mmioPtr` | `@volatile` does not exist | ◐ |
| FS-HW-02 | `volatile borrow` register blocks | `@repr(packed) struct Regs` + `func f(volatile borrow r: Regs)` polling a status bit | `volatile` on a non-borrow parameter | ◐ |
| FS-HW-03 | Inline assembly | port I/O (`out dx, al`), `rdtsc`, `cli`/`hlt`, operands and clobbers, `@unsafe("reason")`, `unsafe("…") { }` regions | missing `@unsafe` under `asm = "unsafe-only"` | ✓ |
| FS-HW-04 | Interrupts | `@interrupt(arch: "x86_64", has_error_code: false)` with `frame: borrow InterruptFrame`, `@interruptSafe` callees, `InterruptGuard` | `E_INTERRUPT_SAFE_VIOLATION` | ✓ |
| FS-HW-05 | Naked functions, sections, calling conventions | `@naked` / `@callconv(naked)` asm-only bodies, `@section(".text.boot")`, boot headers | a naked function with Loup statements | ✓ |
| FS-MEM-01 | Overlays and raw memory | `@unsafe` `buffer[uint64, 8] = addr` overlays, `MaybeUninit[T]`, `PartialInit[T]`, `reinterpret[T, U]` *(`MaybeUninit[T]` is not available yet; overlays, `PartialInit` and `reinterpret` work)* | `E_OVERLAY_NOT_UNSAFE` | ◐ |
| FS-MEM-02 | Classes with an allocator | `@allocator` / `@deallocator` bump allocator, then class construction; `unique class` drivers | `E_ALLOCATOR_SIG_V16`, `E_DEALLOCATOR_SIG`, `E_USE_AFTER_DEL` | ◐ |
| FS-MEM-03 | Stack discipline | `onstack var`, `@no_zero_locals`, `[freestanding] stack_size`, `--stack-report` | — | ◐ |
| FS-OWN-01 | Ownership in kernels | `unique` drivers, `borrow` / `excl borrow` parameters, `edits` on state structs, `modifier`/`safe` relaxed rules | `E_USE_AFTER_MOVE` | ✓ |
| FS-CON-01 | Atomics and fences | `core.atomic` on module state, `native.atomic.hwFence(order)`, `synchronized` with `attachLock`, `@lockOrder` *(`core.atomic` cannot be imported in freestanding code; `native.atomic` and the address intrinsics work)* | — | ◐ |
| FS-MOD-03 | Stripped features | what is refused and the replacement: `list`/`dict` → `buffer`, exceptions → `Result`, `println` → device writes, `async` → polling loops | `E_FREESTANDING_EXCEPTIONS`, `E_FREESTANDING_RUNTIME`, `E-CODEGEN-UNHANDLED-METHOD` | ✓ |
| FS-MOD-04 | Portable libraries in a kernel | importing a `@mode(portable)` driver library into the kernel | `E_PORTABLE_IMPORT` | ✓ |
| FS-OPT-01 | Compile-time configuration | `const func` tables, `if const (freestanding.* / target.arch / options.*)`, seams with per-arch arms | `E_CONST_NOT_EVALUABLE` | ✓ |
| FS-DBG-01 | Debug portals | `portal` statements in `--debug` builds, the on-target ring | — | S |

---

## 7. `portable` — one library for every mode (`PT`)

**What the mode is.** A `@mode(portable)` module (§1-2.4.7) is a library compiled into each importer in the
importer's mode: the same source runs in a `host.scripted` script, under `loup test`, in a `host.dual`/`host.native`
program and in a freestanding image. It is checked against the PORTABLE-SUBSET whoever imports it: integers, `bool`,
`char`, structs, enums with payloads, `match`, `Option`, `Result`, tuples, generics, operator methods, function values
and closures, read-only strings (`length`, `byteLength`, `byteAt`, `==`), `buffer[T, N]` fields of structs and
`unique class`es, module `let` constants and `const`, `defer`, `with` over `Scoped[T]`, `del`, `consume`, macros,
`const func`, `if const`, `attempt`. Outside it: floats, `list`/`dict`/`set`, string building, module `var`,
top-level statements, `main()`, interface-typed values, `local class`, exceptions, `async`, `runtime`. Errors are enum
values. A portable module imports only portable modules (`E_PORTABLE_IMPORT`).

Rows are verified by importing the library from a `host.scripted` harness (`run`); the freestanding items also import
it into a kernel and boot it (`fs-boot`).

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| PT-MOD-01 | Library plus harness | `@mode(portable)` library in `name.loup`, `pub` API, a `host.scripted` harness that imports it and prints | `loup run` of the library itself runs nothing | ✓ |
| PT-MOD-02 | Same library, several importers | the library imported by a script and by a freestanding kernel; `__execmode__` reads `"portable"`; `if const` keys of the importer | `E_PORTABLE_IMPORTER` from a web module | ✓ |
| PT-MOD-03 | The subset boundary | each refused feature and its portable replacement (float → fixed-point ints, list → `buffer`, string `+` → bytes into a buffer, interface value → enum + `match`, module `var` → state struct) | `E_PORTABLE_FEATURE` (one `reject` row per feature) | ✓ |
| PT-MOD-04 | Imports | importing another portable module and `core.sensitivity`; why a stdlib import is refused | `E_PORTABLE_IMPORT` | ✓ |
| PT-TYP-01 | Fixed-point numbers | milli-units and ppm scaling instead of floats, rounding with `//` and `%`, explicit overflow methods | `NumericOverflowError` at the harness | ✓ |
| PT-TYP-02 | Structs, enums and tuples | value types with methods, payload enums, tuple returns, `==` | `E_MATCH_ARITY` | ✓ |
| PT-TYP-03 | Storage in `buffer[T, N]` | a ring buffer / fixed table as a struct with a `buffer` field, value-copy semantics of buffers, index checks | an out-of-range index | ✓ |
| PT-TYP-04 | `unique class` state | a driver object as a `unique class` with a buffer field, `edits`/`takes` | `local class` refused (`E_PORTABLE_FEATURE`) | ✓ |
| PT-TYP-05 | Generics and operators | generic functions over integer types with bounds, operator methods on a fixed-point struct | — | ✓ |
| PT-ERR-01 | Errors as enums | `Result[T, ErrEnum]`, `?`, `attempt`, the harness formatting the error for printing | `throw` refused (`E_PORTABLE_FEATURE`) | ✓ |
| PT-SYN-01 | Function values and closures | strategy functions passed in, closures capturing `let` values | — | ✓ |
| PT-OPT-01 | Compile-time constants | `const` tables, `const func` lookup tables, `if const (options.…)` feature switches | `E_CONST_NOT_EVALUABLE` | ✓ |

---

## 8. Cross-platform code with seams — every mode (`XPL`)

**What a seam is.** A `seam` (Vol 1 §1-24) is the language's construct for code that differs by target: a named set
of module-level functions whose signatures are stated once (the contract), with an optional `default` body per
function and **arms** that supply other bodies under a build condition: `when (target.os == "windows") { … }`
inline, or `when (target.arch == "aarch64") import uart_pl011;` for a variant in its own file. A build selects at
most one arm (the first whose condition holds); a member the arm does not supply keeps its default; `seam.member(…)`
inside an arm calls the default body. A caller cannot tell which body it got, and the call is a direct call with no
run-time dispatch (§1-24.5). Seams are allowed in every mode (the §1-24 diagnostics are marked "All").

**When to reach for one** (`docs/loup-cross-platform-with-seams.md`): a *set of functions* whose bodies differ per
target, chosen at build time. One differing line stays an `if const`; a choice made while the program runs is an
interface; a whole type composed per board is a `template foundation` / `overlay` (§1-23). Write the default first
(it is what every other target and the interpreters run), then the arms, and keep the observable behaviour of every
arm equal to the default's.

**How the build keys reach a seam.** Arms read the §1-13.3 keys: `target.os`, `target.arch`,
`target.pointer_width`, `build.lane_compiled`, `build.delivery`, `build.mode`, `freestanding.*`, `options.*`. `loup run` selects by
the host's keys; an arm whose bodies contain `asm` adds `build.lane_compiled` to its condition so that interpreters
take the default (§1-24.2 rule 7). `loup build --arch/--os` selects another target's arm.

Every mode carries the same core item (`*-XPL-01`) so that a model learns seams are not a native-only feature; the
modes with targets of their own add items for what is particular to them.

| Id | Item | Demonstrate | Error variations | St. |
|---|---|---|---|---|
| HS-XPL-01 | Seams in a script | a `seam` with a `default` and inline arms on `target.os` (path separator, line ending, config directory, shell command) and on `target.arch`; `seam.member()` from an arm; the script calling the members as plain functions | `E_SEAM_SIGNATURE` (an arm body's signature differs) | ✓ |
| HS-XPL-02 | Seam rules and diagnostics | helpers inside `default`/arms are private; first true arm wins; a member with no default must be supplied | `E_SEAM_NOT_MEMBER` (`pub` helper or unknown member), `E_SEAM_OUTSIDE_ARM`, `E_SEAM_NO_DEFAULT`, `E_SEAM_MEMBER_MISSING`, `E_CONST_NOT_EVALUABLE` (a run-time condition) | ✓ |
| HS-XPL-03 | Seam vs `if const` vs interface | choosing the construct: one differing line (`if const`), a set of functions per target (seam), a choice at run time (interface); refactoring an `if const` chain repeated in several functions into one seam | — | ✓ |
| HD-XPL-01 | One source, interpreter and binary | a `host.dual` program whose seam has a portable default and an arm for the compiled lane (`build.lane_compiled`); the same output from `loup run` and from the binary | — | ✓ |
| HD-XPL-02 | Import arms per operating system | `when (target.os == "windows") import sys_win; when (target.os == "macos") import sys_mac;` with a module per system; required members (no `default`) so an uncovered system does not build | `E_SEAM_MEMBER_MISSING`, `E_SEAM_ARM_EMPTY` | ✓ |
| HN-XPL-01 | Per-architecture machine code | a default in plain Loup and an `x86_64` arm using `asm` (`rdtsc`, `popcnt`, `crc32`) under `when (target.arch == "x86_64" and build.lane_compiled)`; an `aarch64` arm; the arm's result equal to the default's | `asm` in an arm without `build.lane_compiled`: the interpreter selects it and fails at run time (`unsupported instruction: InlineAsm`) | ✓ |
| HN-XPL-02 | Seams across a library | a `pub seam` in a library module imported by an application; a variant module per target (import arm); the application never naming a platform | `E_SEAM_SIGNATURE` in an import arm's module | ✓ |
| HN-XPL-03 | Pointer width and word size | `target.pointer_width` arms (32 / 64) for word-size constants and hashing; required members | `E_SEAM_MEMBER_MISSING` on an uncovered width | ✓ |
| WS-XPL-01 | Seams in browser scripts | a seam whose default is the browser body and whose arm serves a host run of the same file, keyed on `target.os` (`"browser"` in a page); why `target.arch` cannot tell them apart (a Wasm delivery reads the build's arch, §1-13.3) | `E_SEAM_SIGNATURE` | ✓ |
| WC-XPL-01 | Seams in compiled web code | a numeric kernel with a default body and a Wasm arm keyed on `build.delivery` (`"cli"` / `"browser"`); the same file run by `loup run` and built to Wasm | `E_SEAM_NOT_MEMBER` | ✓ |
| FS-XPL-01 | Board and architecture seams in a kernel | a console seam (`putc`, `init`) with an x86_64 port-I/O arm and an aarch64/riscv64 MMIO arm; a timer seam; `freestanding.*` and `options.board` conditions; a kernel that names no architecture outside its seams | `E_SEAM_MEMBER_MISSING` for a board no arm covers | ✓ |
| FS-XPL-02 | Seams with interrupt and asm bodies | arms whose bodies hold `asm` (`cli`/`sti`, `hlt`, `wfi`) and `Volatile` MMIO; a default that panics or polls | `E_SEAM_SIGNATURE` | ✓ |
| PT-XPL-01 | A portable library with a seam | a `@mode(portable)` library declaring a seam whose arm is selected by the importer's target (`target.os == "none"` for a kernel, the host otherwise); imported by a script and by a kernel | `E_PORTABLE_FEATURE` in an arm body | ✓ |

## Coverage summary

| Mode | Items | Of which ✓ | ◐ | S (no rows) |
|---|---|---|---|---|
| host.scripted | 69 | 65 | 3 | 1 |
| host.dual | 17 | 12 | 5 | 0 |
| host.native | 22 | 14 | 8 | 0 |
| web.scripted | 13 | 11 | 2 | 0 |
| web.compiled | 11 | 7 | 2 | 2 |
| freestanding | 27 | 19 | 7 | 1 |
| portable | 12 | 12 | 0 | 0 |
| seams (all modes) | 13 | 13 | 0 | 0 |
| **all** | **184** | **153** | **27** | **4** |

The states above are the ones measured while the rows were written (Loup 1.36.2, 2026-12-29): every ◐ and S item
was tried, and an item moved when its rows showed it working or failing. A ◐ note in an item's "Demonstrate" cell says
what does not work yet; the rows use only the working part. The S items with rows (`WC-HW-01`, `WC-UI-01`) have
`reject` rows only, teaching the rule. The toolchain problems found along the way, each with a minimal repro, are in
`notes/<agent>.md` and summarised in `README.md`, "Findings".
