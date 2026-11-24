# cargo_tooling notes (loup-coder)

Category: Cargo & Tooling, 37 batches, 1081 rows. Topics: Benchmarking (171), Cargo.toml configuration (190),
Dependencies and features (188), Documentation comments (179), Testing (173), Workspaces (180).
Batches are sorted by topic then kind: b0001-b0006 Benchmarking, then Cargo.toml, ...

## Rust topic -> Loup concept mapping

| Rust topic | Loup counterpart (honest) |
|---|---|
| Benchmarking (criterion, `cargo bench`) | Hand-rolled harness in the program: `core.time.timeIt(fn): Duration` (monotonic), `system.time.monotonicNs/processCpuNs/threadCpuNs/resolutionNs`, `debug.profiler.Profiler` (spans; `Profiler.manual()` + `advanceClock` for exact numbers; `report()`, `stop().toFlameGraph()/hotFunctions(n)`). `loup-bootstrap bench` exists (discovers `bench_*` funcs with ONE param in `*_bench.*`/`bench_*.*`/`benchmarks/`, flags --warmup/--iterations/--baseline/--save/--format json) but its executor does not time the function: reports 0ns (toolchain gap). No `loup bench` in the self-hosted CLI. |
| Cargo.toml configuration | `<name>.lppkg` / `package.lppkg` TOML manifest (§1-13.3): name/version/loup/authors, `[build]` entry/delivery/mode/profile/strict_deps/separate, `[test]` pattern/parallel/timeout, `[options]` (closed enumerated domains), `[permissions] grant` (Pkg §1-13.4f), `[exports] modules` (§1-13.4d), `[delivery.X]` include/exclude, `[providers.X]`, `[time_travel]`, `[dev-overrides]`. Closed sections: unknown key = E-BUILD-MANIFEST. Programs parse/validate/generate manifests with `data.toml`, or write a temp package and drive `loup run --option` via `io.proc`. |
| Dependencies and features | `[dependencies]`/`[deps]`, `[dev-deps]`, path deps (`{ path = "../x" }` or path-shaped bare string), version constraints (^ ~ >= <= exact range) = registry deps (registry NOT available in 1.25: `loup install` refuses), bare non-path non-constraint string = E_DEPENDENCY_SPEC_INVALID, `LOUPPATH`, `strict_deps` (E_IMPORT_UNDECLARED). Cargo "features" -> `[options]` + `if const (options.x == "v")` (E_OPTION_UNKNOWN / E_OPTION_VALUE_INVALID / E_OPTION_UNSET), and `[providers.X]` (provider selection at the package boundary; Loup has no #[cfg]). |
| Workspaces | No workspace manifest in Loup. Multi-package = path-dependency closure (transitive, BFS, first binding wins, Pkg §1-13.4c), LOUPPATH roots (package dir under root; hyphen -> underscore directory spelling), namespaced packages (`acme.http-tools` in `acme/http_tools/`, E_PACKAGE_LOCATION), project root discovery = nearest enclosing manifest, `[exports] modules` (E_IMPORT_PRIVATE_MODULE), `[build] separate` (per-package objects, freestanding). |
| Documentation comments (/// //!) | `##` doc comments attach to the next declaration (§1-3.2); `#` plain comments; no `//!` module docs (a `##` with no following decl is not rendered). `loup doc <module> [--format md|html|json] [-o path] [--title]` documents pub funcs, pub structs/classes (fields+methods), enums (variants), pub macros. Not interfaces, not `pub let`. Doc examples are NOT run (no doctests): test them in a `_test.lpscr`. |
| Testing (unit/integration) | `loup test [DIRS] --strict`: files `*_test.lpscr`/`*_test.loup`, arg-less `func test_*(): void`; `debug.assert` (expect, expectEq, expectNeq, expectSome, expectContains, expectThrows, expectNear); `testing.skipTest`. Each file in its own process; `LOUP_TEST_TMP`, `LOUP_TEST_FILE` env vars. `expectEq` cannot compare lists (no element-wise ==): compare length + join. |

## Verified syntax cheat sheet (self-hosted `loup run`)

- `@mode(host.scripted)` first; `#` comment, `##` doc comment; `//` is floor division.
- `let`/`var`/`const`; `i"x={$ expr $}"` interpolation; `"""` multiline strings; `r"raw"`.
- funcs: `func f(a: int, b: string = "x"): int { ... }`; lambdas `func(n: int) => n * 2`, `func(): void { ... }`; `fn(int): int` type.
- closures mutating outer var need `nonlocal x;` (top-level var: `global x;`).
- struct: `struct P { x: int; var y: int = 0; pub func m(): int {...} }`, construct by name `P(x = 1)`; `p with (x = 2)`.
- class: `class C { pub let a: int; var b: int = 0; new(a: int) { this.a = a; } pub modifier func bump(): void {...} }`;
  calling a `modifier` method needs `safe { ... }` or a `safe func`; `edits` param verb to mutate an argument.
- enum: `enum E { A; B; }` or `enum E { A(x: int), B }`; `match v { A(x) => ..., _ => ... }` (no or-patterns).
- Option: `Some/None`, `?? default`, `.unwrap()`, `.unwrap_or(x)`, `.is_some()`; Result `Ok/Err`, `?` operator.
- exceptions: `class MyErr : Exception {}`; `throw MyErr("msg")`; `try {} catch (IoError as e) {} finally {}`; `ValueError`, `RuntimeError`.
- list: push/pop/remove(i)/length()/contains/indexOf/join/sort(cmp)/map/filter/reduce(init, f)/any/all; slices `[a:b]`; comprehensions.
- dict: `d.get(k) ?? 0`, `k in d`, `.entries()`, `.keys()`, `d[k] = v`. Empty set needs annotation `var s: set[string] = {};`.
- `Any`: `v as? dict[string, Any]` -> Option; `match v { string(s) => ..., int(n) => ... }`.
- system.text: padStart, padEnd, parseInt, parseFloat, capitalize, count.
- io: `from io.fs import (createDir, removeDir, writeText, exists, readText)`, `from io.proc import (run)`: `r.exit_code`, `r.stdout.decode()`; `from io.path import (join)`; prelude `env(name)` -> Option.
- time: `from core.time import (timeIt, Duration)`; `from system.time import (monotonicNs, processCpuNs, resolutionNs)`. Duration: totalNanoseconds(), totalMilliseconds().
- profiler: `from debug.profiler import (Profiler)`; `Profiler.manual()`, inside `safe { p.enter("x"); p.advanceClock(5); p.exit(); p.time("y", f); }`, `p.report()`, `p.stop().toFlameGraph()`.
- `if const (target.pointer_width == "64") {...}` works in scripts; `options.x` needs a manifest declaring it.
- subprocess pattern works: write temp package under `env("TMPDIR") ?? "/tmp"`, run `["loup", "run", "--option", "k=v", path]`, `["loup", "doc", file, "--format", "json"]`, `["loup", "test", "--strict", dir]`, `["env", "LOUPPATH=" + root, "loup", "run", file]`; `removeDir` in finally. Make dir names unique (monotonicNs suffix).

## Toolchain bugs / gaps found

- A comprehension inside a tuple/list literal is typed `Any` (`[(spec, [x for ...])]` fails against `list[(T, list[int])]`); bind it to an annotated `let` first.

- Interpolating a `Result` that is `Err` (`i"{$ r $}"`) throws `RenderError: rendered an Err value`; `match` it first.

- Nested interpolation (`i"... {$ [i"x{$ e $}" for ...] $}"`) does not parse; compute the inner string first.
- Heterogeneous list literal `[None, Some("x")]` needs an annotation `list[Option[string]]`.

- `x in d` membership inside compound conditions (`if (n in flags and ...)`, `not (k in d)`) fails to parse; use `d.contains(x)` everywhere.
- `dict[k](args)` parses as generic args; bind first: `let f = d[k]; f(args)`. Same for struct fn fields: `let f = s.field; f()` (`s.field()` is a method call -> TypeError).
- `core.math.sin` unsupported in the self-hosted interpreter (`_host_msin`); `list.repeat` doesn't exist (string repeat does).
- `runtime.has(...)` not available (TypeError on __cap); `freestanding.overflow == "checked"` false under loup run (default probably still "wrap" in this toolchain) - don't claim either.

- `x in this.field` (membership test with `this.` on the right) fails to parse in the self-hosted front end, with misleading error lines elsewhere; use `this.field.contains(x)`.
- `__name__` is undefined under self-hosted `loup run` (E0100); no main guard.
- `spawnBlocking(f)` runs `f` eagerly in the self-hosted interpreter: an exception from `f` surfaces at the `spawnBlocking` call, not at `await`; wrap both in the same try. No real overlap between "parallel" tasks.
- `if` expression as a comprehension element (`[if (c) {a} else {b} for i in ...]`) fails to parse; use a helper func.
- `global a, b;` multi-name not accepted; one name per `global` line.
- comprehension results may be typed `Any` and then can't be sliced; annotate `let xs: list[int] = [...]`.

- SELF-HOSTED i-strings do not process escapes: `i"a\"b\tc"` prints the backslashes literally (bootstrap is fine). Never put `\"`, `\t`, `\n`, `\{` inside `i"..."`; build such text with plain strings + `str()` concatenation.
- `nonlocal x` from a closure where `x` is a `var` declared INSIDE a `for` body: the write is lost (reads 0) on both toolchains. Declare captured vars at function scope, before the loop.
- `await group { a = spawn f(); }` rejected by self-hosted checker ("cannot assign 'Task[int]' to 'int'"); use `let t = f(); a = await t;` or `spawnBlocking`.
- Transient: `IoError: read_text failed on '$TMPDIR/.loup-pkg-scan...txt'` under concurrent runs; rerun the checker.
- Interfaces cannot declare `modifier func` methods (parse error); do setup in constructors.
- `str.indexOf(needle, from)` does not exist (1 arg only).
- Reserved words that bit me: `macro`, `shared`, `attempt`, `template`, `unique`, `new` (as a variable name) (also avoid: shares, takes, reads, edits, unique, borrow, portal, lifetime, type, del, suspend, requires, volatile, consume, extern, sealed, final, gen, defer, do, onstack, typeof, atomic).
- Machine overload (load avg 40-60 from other agents) makes the checker's 30s timeout fire on trivial scripts; pre-check sequentially with scratch `pre.py` (240s timeout) and rerun the official checker when load drops. Keep programs light.
- `gen func` result (Iterable[int]) is not accepted where `list[int]` is passed and vice versa: param `Iterable[int]` rejects a list argument.
- Calling a `modifier` method on a parameter needs the `edits` verb (`func f(edits p: Profiler)`, call `f(edits: p)` inside `safe`); a closure that keeps an object uses `shares`.

- `core.uuid.uuid4()` under self-hosted `loup run`: `TypeError: no method 'entropy' on a value of type __cap`.
- `__file__` undefined under self-hosted `loup run` (E0100), though the book shows it.
- `target.arch` etc. not usable as run-time values (only inside `if const`).
- `loup run` (self-hosted and bootstrap) ignores `[dependencies]` path deps: "unresolved package import"; LOUPPATH works (module at package dir root, not `src/`).
- `loup build` fails to link on this macOS SDK (clang/libSystem.tbd arch mismatch).
- `loup-bootstrap bench` finds `bench_*` functions but reports mean 0ns (executor runs module, never times the function).
- `loup doc`: module-level `##` comment (no following decl) not rendered; `pub let` and interfaces not documented.

## Domains / frames used (keep varied)
(see per-batch log below)
- b0001 (Benchmarking): firmware filter, slug lib, GPS CSV CLI, /health JSON, invoice rounding review, zipgrep --bench, access-log status, HTTP latency wrapper, Adler-32, gateway frames, log compaction, thumbnail pipeline, package-index dedup, csvq baseline, data-logger budgets, ring buffer, prime sieve clocks, weather frame hex, route-lookup histogram, subprocess orchestrator, PID profiler, signup endpoint, tokenizer budget, popcount, exchange quotes async, JSON-lines Welford, geometry harness, compression self/total, u32 packing, FIR filter.
  Openings used: "Our firmware team", "I maintain", "My CLI tool", "A Loup web service", "Code review request", "I'm designing", "Give me the smallest", "Our Loup HTTP service", "I want to optimize", "We are implementing", "On a build box", "In review I flagged", "My Loup deduplication", "I keep a benchmark", "For a data logger", "On a memory-constrained", "When I parallelize", "In short:", "I'm benchmarking a", "Should a benchmark", "I'm debugging a flaky", "For the signup endpoint", "I can't predict", "I'm new to performance", "How do you benchmark async", "Our benchmark for a", "Teach me how to", "Explain self time", "Explain why timing", "Show me, in plain".

## Verified dependency/feature demos (real subprocess)
- Dependency options through LOUPPATH work: package under root declares [options]; consumer run with `env LOUPPATH=root loup run --option pkg.opt=v file` or root manifest `[options."pkg"] opt = "v"`; bad value -> E_OPTION_VALUE_INVALID.
- `loup-test.toml` with `louppath = "../packages"` (relative ok) makes `loup test` resolve packages; without it unresolved import -> FAIL.
- `loup run --package-of <file-in-package> driver.lpscr` makes a driver outside the package read that package's [options].
- `loup run` on entry inside a package reads nearest manifest's [options]; closed-section bad key -> E-BUILD-MANIFEST exit 2.

## Progress log
- b0001-b0009 verified ok (2026-11-18). Cargo.toml topic starts b0006 (rows 22-30) and runs to ~b0012.
- Opening check: run scratch `openings.py` before the checker; "show an example of" blew the 4% cap (rewrote 18). Vary openings: questions, user stories, "Our X...", "Debugging story:", imperative verbs, "In review...".
- Workflow: write bNNNN.txt with 8-char ids -> scratch fixids.py -> pre.py (sequential, long timeout, prints failures) -> official checker.

## loup doc facts (verified)
- `loup doc f.loup [--format md|html|json] [-o path] [--title T]`; needs loup-doc on PATH (checker PATH has it).
- Documents: pub func, pub struct (all fields), pub class (pub fields + pub methods, with `##` member docs; summary = first doc line), pub enum (variants; variant docs empty). NOT: non-pub items, interfaces, `pub let`, module-level `##` with no following decl.
- JSON shape: {"title", "types": [{kind,name,signature,doc,members:[{kind,code,doc}]}], "functions": [{...}]}. `-o out.md` prints "wrote out.md (N func(s), M type(s), md)".
- Doc examples are never executed: emulate doctests by extracting ```fenced``` blocks from `##` text and running them with `loup run` (subprocess) or put them in `_test.lpscr`.
- loup doc also: accepts .lpfree files; ignores `pub from` re-exports and `pub type` aliases (alias names appear in signatures); a trailing `## x` on the same line after a declaration attaches to nothing; markdown (tables, `# Examples` headings, fences) inside `##` passes through verbatim; blank lines and plain `#` comments between a `##` block and its declaration do NOT detach it.
- b0001-b0020 verified ok. Docs topic b0019(row10)-~b0025, then Testing, then Workspaces. Instruction text must never contain the word Rust (even 'C/Rust-style').
- loup doc signatures DROP ownership verbs (edits/shares/takes), the modifier keyword and weak (weak field shows as Option[T]); state those in prose. var/let not shown either.
- 2026-11-18: checker gained TOOLCHAIN_TALK lint (mentions of 1.2x versions, "self-hosted", "loup-bootstrap", "this toolchain", "not yet implemented"...). Scrubbed all b0001-b0022 text (scratch detalk.py) and re-verified b0001-b0021 OK. Never mention versions, gaps, "observed behaviour" or loup-bootstrap in rows; describe behaviour neutrally or avoid.
- b0022-b0025 verified. Testing topic starts b0025 row 9 (best_practices); test-mode rows: b0024 (10), b0025 (17).
- More bugs: `spawnBlocking(...)` returned directly from a non-async function (or bound with an annotated Task[(string,int)]) is typed Task[Any] -> type error; push into an untyped list at the call site, or wrap in an async func and `await` it. `list.get(i)` throws IndexError (not Option). `list.removeAt` absent: use `list.remove(i)`. `str.parseInt()` absent: `from system.text import (parseInt)`. io.fs remove file = `remove(path)`. `list.sort()` needs a comparator. Duration: `totalNanoseconds()` (no toNanos). Parameter without verb mutated -> E_READS_MUTATION (good demo).
- loup doc under heavy load once returned empty stdout (transient; checker rerun passed).
- loup test facts (verified): `--file <path>`, `--filter <sub>`, `--jobs n`, `--timeout s`, `--max-mem MB`, `--format pretty|json|junit`, `--allow-skip names`, `--option n=v`, `--louppath`. Corpus tests: `func test_x(c: string)` + `func cases_x(): list[string]` -> checks `test_x[<case>]`. Top-level `await` in a test file works (compute at load, assert in sync tests). --strict: a skip fails the file unless allow-skip (loup-test.toml) / --allow-skip; FAIL line `x test_bad: <context>: expected 3, got 2`; summary `test: N passed, M failed, 0 timeout, 0 stale across K file(s)`; json has total/passed/failed/skipped/results[name,status]/files[verdict]. testing.runTest(name, fn) -> TestResult{name, outcome, message: Option, durationNs}; TestSummary(list).render() "tests: 3 passed: 1 failed: 1 skipped: 1", allPassed().
- b0026-b0027 verified. Facts: `consume` is a reserved word. Capturing a class instance in spawnBlocking -> E_BLOCKING_CAPTURE ("classes are never implicitly Sendable; declare `implements Sendable` with Mutex/RwLock/Atomic var fields"). `xs[-1]` indexes from the end. ByteReader.readByte past end throws "ByteReader.readByte: end of stream". `0u8 - 1u8` -> NumericOverflowError "-1 does not fit uint8". loup test: a file with no test_ functions is STALE (exit 0 without --strict; --strict counts it as failure). A `func test_x(n: int)` (non-string param, no cases_) is silently not run. `loup test --option units=km dir` sets the test package's [options]. allow-skip in loup-test.toml is a string: `allow-skip = "test_hw_*"`.
- Class constructor: calling a modifier method on a constructor parameter -> E_READS_MUTATION; assign to the field first and call `this.field.m()`.
- b0028 verified. Script-style test file (no test_ funcs) + `<name>.out` beside it: `loup test --strict` compares stdout ("x output differs from ... — line 1: expected [5], got [4]"). Concurrency primitives need no import: `Atomic.new(0)`, `Mutex.new(0)`, `class X implements Sendable { pub let a: Atomic[int] = Atomic.new(0); }` (see notes/concurrency_parallelism.md).
- b0029-b0030 verified. Async lambdas (`async func(): Task[bool] {...}` as expression) are rejected (body typed as returning bool); use named async funcs. `Thread.spawnWith(f).join()` rethrows; `synchronized class X implements Sendable` with modifier readers works across spawnBlocking; `Mutex[int]` field + withLock works; `loup test --timeout 2` reports "1 timeout".
- Workspaces facts (verified live, b0031): two LOUPPATH roots with same package -> first wins; module missing in first copy -> E0102 "package 'util' ... has no module 'more'; the package 'util' at '<r2>/util' is shadowed by the earlier root". `loup run --verbose` prints `[resolve] LOUPPATH roots: [...]`, `[resolve] 'util.id' -> package 'util' v1.0.0 at '...' (root '...')`, `[resolve]   shadows package ...`. Cross-package import cycle -> E_CIRCULAR_IMPORT "import cycle detected: a/m.loup → b/m.loup → a/m.loup". [exports] -> E_IMPORT_PRIVATE_MODULE message names package and exported list. `pub from .registry import (register)` in exported api works. Root/app manifest `[options."drv"] buf = "large"` sets a LOUPPATH member's option; `--option drv.buf=small` overrides. Namespaced `acme.plugins.gzip` at root/acme/plugins/gzip/ with manifest `acme.plugins.gzip.lppkg` works. Unresolved import lists searched roots. strict_deps NOT enforced by `loup run` (self-hosted `loup check` absent) -> model only. `loup fmt <files>` rewrites in place (default indent 2; `--indent-width 4`), `--check` only validates parsing.
- GOTCHA: a script located INSIDE a LOUPPATH root resolves sibling packages as its own source tree (plain modules) -> [exports] NOT enforced. Put consumer scripts outside the package root (base/app + base/pkgs). Struct fields are private across packages unless `pub name: T`. A function parameter named `args` used inside a comprehension's iterable resolves to the prelude `args()` (silently wrong) -> name it `cmd`. Reserved: `where`, `shared`, `shares`, `consume`.
- b0031-b0033 verified. A member package named after a reserved stdlib namespace (`net`, `io`...) cannot be imported (resolves to stdlib) -> pick other names. ALWAYS eyeball subprocess demos' output: a failing child still exits the parent 0.
- BUG: capturing an instance of a class IMPORTED from another package in a spawnBlocking closure compiles and runs (no E_BLOCKING_CAPTURE), while a same-file class is rejected. Don't demo cross-package capture. Facts: E_IMPORT_RESERVED_NAMESPACE for member named net; E0108 'cannot import private symbol'; `if const (IMPORTED_PUB_CONST)` works; nonexistent LOUPPATH root silently skipped; unprefixed --option for member option -> E_OPTION_UNKNOWN '... in [options]'; top-level closure writing var needs global (inside func: nonlocal); TOML [options.acme.drv] nests (keys [acme]) vs [options."acme.drv"].
- `loup run script --flag`: dash-dash args after the script are consumed by loup run; pass script flags after `--` (`loup run s.lpscr -- --version`). Package names may not contain underscores (E0102 'package name ... not usable').
- BUG: importing the same name from two modules (`from a.boot import (init); from b.boot import (init);`) is not rejected; the first import silently wins. Always alias; never demo the collision. synchronized Sendable class from a member works across spawnBlocking.
- 2026-11-18: ALL 37 batches written and verified (verify.json ok, none stale). Workspaces b0031-b0037.
- 2026-11-18 embedded rework: 33 rows -> @@@LIB_NAME/@@@LIB @mode(portable) + host harness/test; 93 rows @@@HOST_SIDE (benchmarks, manifest/build, docs, CI tooling) with instruction stating it runs on the build host. Portable facts: unique class + buffer[int,N] storage (buffer locals in host.scripted unsupported by interpreter), no try/catch, no checkedAdd/wrappingAdd methods, no ~ (use bnot), module let with // flagged -> use const, if const freestanding.x == ".." works, unique class captured in a closure is moved (E_USE_AFTER_MOVE). Known-bugs audit: closure/param collisions (incl. args) renamed in 16 rows, chars().toInt() hashes fixed in 19 rows via byteAt, no list ==, no tuple-of-enum match. All 37 batches re-verified; sweeps 0.

## Audit (2026-11-19, lc-macros)
- GAP: `list.enumerate()` (core §1 shows `for ((i, x) in xs.enumerate())`) -> "type 'list[string]' has no method 'enumerate'". Keep index loops.
- GAP: an UN-annotated list comprehension bound with `let xs = [...]` is aliased by a later `var c = xs` (and by `xs.clone()`): edits through `c` show in `xs`. `let xs: list[int] = [...]` behaves as a value. Repro: `let o = [(i*7)%10 for i in 0..5]; var c = o; c[0] = 9; println(o);` prints 9 first.
- GAP: `int` (int64) arithmetic overflow wraps under `loup run` (`9223372036854775807 + 1` prints the minimum) although §1-4.1.1 says every fixed-width op, `int` included, is checked; `int32` is checked. Don't demonstrate int64 overflow.
- REAL: `loup build init NAME` writes NAME/NAME.lppkg = `[package] name/version` + `[build] entry = "src/main.loup", target = "native"`, src/main.loup (host.dual main), tests/. The book's ch11/ch16 template (authors, [test], [dev_dependencies]) describes loup-bootstrap init.
- GAP: `CapabilityError` (built-in per §1-18.1) is "undefined identifier" under `loup run`; rows that need it define a stand-in exception and say so.
- No stdlib deque/queue: `list.remove(0)` as a FIFO is the available form.
- Flake: a row that runs `loup test` on a generated directory once reported a test file as `(0 ok, 0 failed, exit 1)` under load; reruns pass. Not reproducible on demand.
- AUDIT (lc-stdlib, 2026-11-19, b0024-b0028): `loup test` DOES await `async func test_*` (a failing expectation after `await` fails the test), although testing reference §23.6 lists un-awaited async tests as a known limitation. Rows should neither claim test functions must be synchronous nor rely on the limitation.
- AUDIT: struct fields are private to their module (E_FIELD_PRIVATE when a test file reads a fixture module's struct field) unless declared `pub` (7118879e had a silently failing second test file because of this).
- AUDIT: a check of b0025 once reported fe424aa8 as `(0 ok, 0 failed, exit 1)`; the same file passed under loupslot test and on the checker rerun (transient, like the earlier flake).
- Audit b0029-b0033 (lc-unsafe, 2026-11-19): `(m.get("k") ?? noTable) as? dict[string, Any] ?? noTable` parses and runs as intended (cast binds tighter than `??`), so the typed-fallback rewrite needs no extra parentheses. `shared` is reserved (a local named `shared` is E1001). Under machine load three rows recorded stdout WITHOUT the `loup test` summary line their program prints (b0030 c93058be, b0033 ac9be5f8, b0033 b797020c); a plain re-run records it. After a checker run, scan `loup test`-driving rows for a missing `test:` line.
- `attempt` is a reserved word: `let attempt = ...` fails to parse ("expected identifier, found 'attempt'"). Avoid it as a variable name.
- Audit b0019-b0023 (2026-11-19, lc-errors): loup doc of a module whose source uses a reserved word (`borrow`) prints `error[E1001]` on stdout and the parent row still passes (exit ignored) -> eyeball doc output. Doc comments are "accessible via reflection" (§1-3.2): rows must not claim the running program cannot see them. A negative list index counts from the end, so `xs[len - 1 - i]` with `i` past the end returns a wrong element instead of IndexError. `parseInt(...) ?? 0` and `parse(json) ?? 0` type-check (Result supports `??`). Flake: under the checker's parallel runs, rows that run `loup doc --format json` on a module with `async func` occasionally get empty stdout (KeyError downstream); not reproducible alone, reruns pass.
- GAP: Testing Reference §23.1 says discovery uses the manifest `test.pattern` and the project `tests/` directory; the real `loup test` (with or without `[test] pattern = "**/*_test.loup"`) runs only `*_test.lpscr`/`*_test.loup` files and skips `tests/golden.lpscr`, `lexer.test.lpscr`, `test_resolver.lpscr` (checked 2026-11-19).
- R6 layout pass b0019-b0037 (2026-11-19, lc-errors): 47 top-level TOML/source literals became `"""` strings (spec §1-14: newline after the opener and before the closer are dropped, so text ending in `\n` needs an empty line before the closer). Each conversion was checked equal to the original literal under `loup run`. GAP: Stage0 (`loup-bootstrap`) drops that trailing empty line (`"""\na\n\n"""` is "a" there, "a\n" per spec and under `loup run`), and an indented `"""` inside a function fails to parse on Stage0. Rows run on `loup run`; don't mention the gap.
