# standard_library_collections — notes

Category: 1226 rows in 41 batches. Topics (in batch order): Environment variables (b0001–b0006),
File handling (b0006–b0012), HashMaps and Sets (b0012–b0018), I/O operations (b0018–b0023),
LinkedLists and Queues (b0024–b0030), Strings and &str (b0030–b0036), Vectors (b0036–b0041).

Checker: `cd datasets/loup-coder && python3 -I tools/check_batch.py standard_library_collections bNNNN`.
Toolchain under test: `target/loup-units/loup run` (self-hosted). Checker puts loup-units on PATH,
so a program may `exec(["loup", "run", "child.lpscr"])` (handy for env-var demos). When testing by
hand, prefix `PATH=/Users/myron/ccai/repos/components/loup/target/loup-units:$PATH`.
Programs run with cwd = `out/standard_library_collections/code/` (shared by all rows!) — use
row-unique file names for scratch files and clean them up (io.fs `remove`).

## Verified syntax cheat sheet (self-hosted `loup run`)

- `@mode(host.scripted)` first line; comments `#`, doc comments `##`. `//` is floor division.
- `let` / `var` / `const`; `i"text {$ expr $}"` interpolation; filters `{$ x | upper $}`.
- No ternary: `if (c) { a } else { b }` is an expression. `and` / `or` / `not`.
- `for (x in xs)`, `for (i in 0..n)`, `while (c)`, C-style `for (var i = 0; i < n; i = i + 1)`.
  `for ((k, v) in d.entries())`. NO `enumerate`, NO `list.entries()`.
- list methods (complete): all any append clear clone contains filter first fold get indexOf
  index_of is_empty isEmpty iter join last len length map pop push reduce remove(index) reverse
  set slice sort(cmp REQUIRED) toString. NO insert/extend/sorted/forEach. Use `xs + ys`,
  `xs[:i] + [v] + xs[i:]`, slices `xs[a:b:step]`, `[0, *xs]`, comprehensions `[f(x) for x in xs if c]`.
  `xs.get(i)` returns Option. `sort` mutates; `clone()` to copy. `==` on lists = identity (gap).
- dict methods: length len is_empty get(Option) set remove(Option) contains containsKey keys values
  entries clear clone. `d[k]` throws KeyError; `d.get(k) ?? dflt`; `k in d`; `{**d, "k": v}` spread.
  Mixed values need `dict[string, Any]`. Empty `{}` is a dict; empty set: `var s: set[T] = {};`.
- set: add remove contains in length len. No union/intersection (write loops).
- string methods: length byteLength isEmpty contains startsWith endsWith indexOf lastIndexOf (-1)
  toUpperCase toLowerCase trim trimStart trimEnd split(sep) replace(a,b) substring(a,b) slice(a[,b])
  charAt repeat chars toCharList scalars scalarAt byteAt toInt toFloat compareTo; `s[i]`, `s[a:b]`.
  snake_case aliases exist. NO padStart method (system.text has padStart/padEnd/capitalize/count/
  parseInt->Result/parseFloat/splitN/reverse/trimChars/replaceAll/toBase64/toHex).
  core.string_utils: splitWhitespace toCamelCase toSnakeCase padLeft padRight isDigits isIdentifier.
- `str(x)`; `"a" + 1` is an error. `b"..."` bytes: `.length() .toHex() .toString() .decode()`, `b[i]`.
- Option: `Some/None`, `??`, `?.`, `.unwrap()`, `.unwrap_or(d)`, `.is_some()`, `match`.
  Result: `Ok/Err`, `.is_err()`, `.unwrap_err()`, `?` operator in Result-returning funcs.
- Exceptions: `try { } catch (IoError as e) { e.message } finally { }`; `throw ValueError("..")`;
  KeyError, IndexError, IoError, RuntimeError, ValueError.
- struct: `struct P { x: int; var y: int; }`, construct by name `P(x = 1, y = 2)`; value semantics.
- class: fields need `let`/`var` (+`pub`), `new(...) { this.x = x; }`, `this.` always.
  Writing a var field => `modifier func`; calling it => inside `safe { }` or a `safe func`.
  Generic class `class Box[T]`; annotate binding: `let s: Stack[int] = Stack();`.
  Param verbs: default reads; `edits xs: list[int]` + call `f(edits: xs)`; `takes`, `shares`.
  `safe func f(edits c: C)` when calling modifier on a param.
- `implements Closeable` + `with (w = W(...)) { }` calls close(); `Scoped[T]` scope_enter/exit.
- `weak var parent: Folder?` assign `Some(x)`.
- enums: `enum E { A, B(int, E) }`, `match v { E.A => ..., E.B(x, r) => ..., }`.
- Generic funcs `func f[T](xs: list[T]): T where T: Comparable[T]`.
- async: `async func f(): Task[int]`, `await f()` (top level OK). Threads: `Thread.spawnWith(func() => ...)`
  returns ThreadHandle[T], `.join()`. `await spawnBlocking(func() => ...)`.
- Prelude: args() env(name)->Option readText writeText readBytes writeBytes exists exec(argv)->
  ProcResult{exit_code, stdout: bytes, stderr: bytes} print println printErr exit str repr.
- system.env: get(key)->Option, getOrDefault(key, d), platform() ("cli"), loadDotenv(path) (merges,
  does NOT overwrite existing), validate(schema, config)->Result. There is NO setenv in Loup.
  To give a child process an env var: `exec(["env", "K=V", "loup", "run", "child.lpscr"])`.
- io.fs: exists isFile isDir readText writeText appendText readBytes writeBytes listDir walk
  createDir remove removeDir copy rename readLines writeLines. io.path: join(list) basename dirname
  extname splitExt isAbsolute normalize.
- io.streams: ByteReader(bytes) remaining atEnd position peekByte; ByteWriter writeByte writeBytes
  writeString len toBytes (modifier: call inside safe); ByteBuffer; BufferedReader/Writer; concat.
- structures.priority_queue: `PriorityQueue[int](func(a: int, b: int) => a - b)` push pop peek len
  isEmpty drain. structures.ordered_set OrderedSet (Any items). structures.case_insensitive_dict.
- system.collections: map flatMap filter filterMap reduce find findIndex any all none sortBy
  sortByDesc reverse groupBy partition zip unzip distinct distinctBy flatten chunk range rangeFrom
  rangeStep repeat tabulate sum sumFloat min max minBy maxBy countWhere mapValues filterKeys
  mergeWith fromEntries toEntries.
- system.json: parse(s)->Result[Any,string], stringify, stringifyIndented.
- Tests: `from debug.assert import (expect, expectEq, expectThrows)`; `expectEq(actual, expected, ctx)`
  (ctx required). Several test_ funcs per file fine (runner reports files: "1 passed").

## Toolchain gaps found (self-hosted loup run)

- `x = spawn f()` inside `await group` types as Task[int] -> "cannot assign 'Task[int]' to 'int'"
  (bootstrap accepts it). Avoid await group or use bootstrap-run.
- `readTextAsync` / `writeTextAsync`: runtime "no method 'readTextAsync' on __cap".
- `execShell`: "interpreter v1: unsupported intrinsic". Use `exec(["sh", "-c", ...])`.
- `readLine` (stdin): undefined identifier in both self-hosted and bootstrap builds.
- `enumerate` undefined; `Channel` undefined.
- **The `in` / `not in` membership OPERATOR does not parse** in the self-hosted parser
  (`println("a" in s)` -> E1001 expected ','; inside `{$ x in s $}` it silently renders the left
  operand). Bootstrap accepts it. ALWAYS use `.contains(x)` (list, set, dict key, string).
  (`for (x in xs)` is fine.)
- Two stdlib functions with the same name collide: importing `data.toml.parse` (even aliased) and
  `system.json.parse` in one program routes BOTH to toml's parse. Use only one per program.
- `x as? dict[string, Any]` does not parse (E1002). Use system.json getString/getInt/getObject.
- Every row needs `@@@LOUP_TOPIC <phrase>` after `@@@ROW` (checker requires it).
- Triple-quoted string as a child script + `exec(["loup", "run", f])` works well (anchor = indent
  of the opener line).

## Rust topic -> Loup mapping

| Rust topic | Loup concept |
|---|---|
| Environment variables (std::env::var, set_var) | prelude `env(name)` -> Option[string]; `system.env` get/getOrDefault/loadDotenv/validate; no setenv: child env via `exec(["env", "K=V", ...])`; capability `proc`/env gating; parse with system.text parseInt -> Result |
| File handling (std::fs, File, BufReader) | prelude readText/writeText/exists; io.fs (appendText, readLines, walk, ...); io.path; IoError; `with` + Closeable for cleanup; `fs` capability |
| HashMaps and Sets | `dict[K, V]` (insertion-ordered), `set[T]`; get->Option, KeyError; OrderedSet, CaseInsensitiveDictionary |
| I/O operations (Read/Write traits, stdin) | println/print/printErr, exit codes, io.streams ByteReader/ByteWriter/BufferedReader, exec output bytes .decode() |
| LinkedLists and Queues (LinkedList, VecDeque, BinaryHeap) | user `class Node[T]` with `Option[Node[T]]`, recursive enums, list as queue (push/remove(0)), PriorityQueue |
| Strings and &str | immutable `string` (value), no &str split: slices/substring return new strings; char, bytes |
| Vectors (Vec<T>) | `list[T]` value semantics, copy-on-write, edits verb |
| memory safety (relationship rows) | ARC for classes, value copy for collections, reads/edits/takes/shares verbs, checked index, Option instead of null |
| "thread-safe"/"across threads" | Thread.spawnWith + join (interpreter global lock), values copied into threads |
| "library crate" | a Loup module file with `pub func` (+ package `.lppkg` manifest) |
| "embedded system" | fixed-capacity buffers in a script; freestanding has no env/fs |

## Domains / sentence frames used (keep varied)

b0001: env best_practices + compare (see out/b0001.txt).

## Toolchain gaps found by the batch workers (b0002-b0041), self-hosted `loup run`

Syntax / parser:
- `?.` optional chaining does not parse; use `(opt ?? x).m()` or `match`.
- Raw strings `r"..."` rejected; `i"""..."""` (triple-quoted interpolated) not supported; nested
  `i"..."` inside `{$ $}` does not parse.
- Escapes in the literal text of `i"..."` (`\n`, `\t`, `\"`) print literally. Use `i"..." + "\n"`.
- Interpolation filters (`| upper`, `| trim`, `| escape`, `| join`, user filters) are undefined /
  fail at run time.
- `as? list[Any]` / `as? dict[...]` do not parse (use system.json getArray/getObject).
- `t.1.1` lexes as a float; destructure. `CHECKS[k](args)` parses as a generic call; bind first.
- Named-argument constructor inside a `=>` lambda body fails to parse; use a block lambda.
- `a..b` only allowed as a for/comprehension source. `[0] * n` unsupported (use collections.repeat).
- `__name__` undefined (bootstrap has it). `readLine` undefined everywhere.
- Reserved words (cannot name bindings): from reads takes shares shared unique template unsafe
  attempt final local consume where gen.

Typing:
- `xs.get(i)` is typed/behaves as `T` (throws IndexError), not `Option[T]`.
- Comprehension / `{**a, **b}` results often type as `Any`; `chunk`/`partition` give `list[T0]`
  unless the source is annotated. Annotate bindings.
- Lambdas using `and`/`or`/`reduce` infer `fn(..): Any`; use block lambdas or named functions.
- A `list[T]` is not accepted where `Iterable[T]` is expected.
- Calling a function stored in a struct field `s.f(x)` fails ("no method"); `let f = s.f; f(x)`.
  Imported stdlib functions can't be passed as values; wrap in a lambda.
- Generic struct field initialised from a slice -> E_STRUCT_CLASS_FIELD.

Runtime semantics:
- SERIOUS: a comprehension inside a function that names a module-level binding uses the global
  instead of the parameter (audit script: scratchpad/standard_library_collections/f6/audit.py).
- Comprehension-built lists alias their copies (`var c = grid` then writes through c change grid).
- Lists and module globals captured by `Thread.spawnWith` closures are shared, not copied (spec
  §2-1.8.1 says value copy). Teach "return results, merge on main thread".
- Tuple / struct / enum dict keys and set elements compare by identity; use string/int keys.
- `==` / `expectEq` on lists compare identity; compare `str(a) == str(b)`.
- Same-name stdlib functions collide (toml/json/csv `parse`, ini/json `stringify`), even when
  module-qualified; one per program, or use a helper child script via exec.
- `exec` passes args through a shell-like layer: `$` expanded, `"` stripped. Base64 or printenv.
- `io.fs.remove` / `createDir` silent on missing/existing paths; `removeDir` on non-empty
  succeeded silently.
- `readText` does not validate UTF-8 (system.text.fromBytes does).
- `string.toBytes()` type-checks but fails at run time; use `system.text.toBytes(s)`.
  `bytes` has no `+` and is not iterable with `for`; `bytes.slice(a, b)` works.
- `bytesFromInts` does not clamp (spec says clamp to 0..255).
- Negative string index throws IndexError (lists accept negatives); `substring(0, -1)` -> "".
- `readUntil` throws EndOfStreamError when the delimiter is missing.
- `system.json.stringify` throws TypeError on non-string dict keys.
- `data.ini` round trip drops comments and adds an empty section.
- `--deny-all` ignored by self-hosted `loup run` on macOS.
- `debug.assert.expectContains` only accepts list[Any].
- Calling a modifier method on a field object needs `safe {}` even inside a modifier method.
- Intermittent IoError on `.loup-pkg-scan*` temp files when many agents run loup concurrently.

## Final status

All 41 batches verified (`ok: true`), 1226 rows: run 1157, test 68, bootstrap-run 1 (uses
`__name__`), none 0. Category-wide: no near-duplicates, top 4-word opening "show an example of"
28 (limit 49).

## Mapping detail used across batches

- Environment variables: env()/system.env (get, getOrDefault, loadDotenv no-overwrite, validate);
  no setenv -> child env via exec(["env", "K=V", ...]) / `env -i`; parseInt/parseFloat Result;
  snapshot structs into threads/async; injected lookup functions; secret masking; *_FILE secrets.
- File handling: prelude whole-file calls + io.fs + io.path over capability-gated runtime.fs();
  IoError at boundaries; try/finally; with + Closeable / Scoped[T]; write-temp-then-rename; lock and
  PID files; io.streams; data.csv / data.ini / system.json.
- HashMaps and Sets: insertion-ordered dict[K, V], set[T] with hand-written set algebra,
  system.collections dict helpers, CaseInsensitiveDictionary, OrderedSet, per-thread maps merged.
- I/O: println/print/printErr + exit codes, args(), exec/ProcResult + io.proc, io.streams
  Readable/Writable (ByteReader/Writer/Buffer, Buffered*, copyStream, concat), template fences.
- LinkedLists and Queues: class Node[T] with Option links, weak prev links, recursive enum lists,
  list as FIFO/stack/ring buffer, two-stack queues, arena/index lists, PriorityQueue.
- Strings: one immutable `string` value type (no borrowed slice type), char, bytes, length vs
  byteLength, chars/scalars, system.text, core.string_utils, core.shlex, system.regex.
- Vectors: list[T] value semantics, copy-on-write, reads/edits/takes, checked indexing, slices,
  comprehensions, system.collections, per-thread results.

## Rework passes (2026-11-18)

- Closure-capture audit (param captured by a closure/comprehension vs same-named top-level binding):
  static scan flagged 76 rows; a run with the parameter renamed changed output for 9 rows, 8 of which
  were only string literals. One real wrong-output row fixed: b0002 691d3e24 (top-level `raw` ->
  `rawOrigins`). Scripts: scratchpad fix/closure_audit.py, closure_dyn.py.
- Toolchain-talk cleanup: 82 rows rewritten so they teach spec behaviour (no "current toolchain",
  versions, identity-equality or tuple-key bug talk); rows built around a bug got new tasks
  (2803d0e9, 3bc294a9, 857589ff, 119f4041, d34fe0c5, 47f048be ...).
- Embedded rework: 150 rows. 91 got `@@@HOST_SIDE` (Linux gateways, host tools, simulators; the
  instruction was tweaked where the hosted context was not explicit). 59 became a
  `@mode(portable)` library (`@@@LIB_NAME` + `@@@LIB`) plus a host.scripted harness or test.

### Portable-subset facts verified on the self-hosted toolchain
- Storage: `buffer[T, N]` fields in a struct or `unique class`; `var s: S;` gives zeroed storage
  (calling `S()` fails: "missing required field" for the buffer). Struct copies copy the buffer.
- Works: buffers of int/uint8/bool/char/enums (with payloads) and `func(...)` values; `for (i in 0..N)`,
  `while`, tuples, Option/Result, `?` operator, `with (...)`, struct fields `= None` defaults,
  `unique class` with `modifier` methods (harness calls them inside `safe {}`), `safe func` with
  `edits` param, const, generic-free function values, `byteAt`/`byteLength`, `char.toInt()`,
  `match` on STRING literals.
- Rejected (E_PORTABLE_FEATURE): lists/dicts/sets, floats, string concatenation/interpolation, AND
  `name == "LIT"` string equality (flagged as an allocating string op although the spec allows `==`;
  use `match name { "LIT" => ... }`). `match` on `char` literal patterns does not parse
  (E1011 expected pattern) -> compare `c.toInt()`.
- Buffer index out of range raises IndexError on the host lanes.
- In a harness, a closure assigning a top-level var needs `global x;` (not `nonlocal`).

## Audit (lc-functions), toolchain gaps found
- io.fs `rename` / `copy` shell out to mv/cp and do NOT raise on failure (missing source, permission
  denied): the mv/cp message goes to stderr and the call returns normally. `remove` on an entry of a
  chmod-555 directory also returns normally and leaves the file. Repro:
  `from io.fs import (rename); try { rename("nope", "x"); println("no error"); } catch (IoError as e) { println(e.message); }`
  prints "no error". Hard-fail policy (core §1-18) says these should throw IoError. Rows must not
  demonstrate IoError through rename/copy/remove; use readText / writeText (which do raise).
- An arrow lambda `func(a: list[int], b: list[int]) => a + b` is typed `fn(..): Any` (list `+`
  result not inferred), so passing it to a generic like `mergeWith` fails to unify
  ("expected 'fn(T1, T1): T1', found 'fn(list[int], list[int]): Any'"). Workaround that is also
  fine style: block lambda with a declared result, `func(a: list[int], b: list[int]): list[int] { return a + b; }`.

## Tuple-pattern match bound through `let (x, y) = match (a, b) { ... }` yields non-numbers (portable lib on host.scripted)

In a `@mode(portable)` library function, `let (x, y) = match (a, b) { (Some(p), Some(q)) => (p, q), _ => { return Err(...); } };`
with `a, b: Option[int]` type-checks but `x * y` then fails at run time with
"interpreter v1: operator '*' on non-numeric value". Two separate `match s.pop() { Some(v) => v, None => { return ...; } }`
work. Seen in b0025 8121beb7; the row uses the two-match form.

## A thread closure capturing `list[SomeClass]` is accepted (Vol 2 §2-1.8.1 says not Sendable)

`let xs = [Obj(1)]; Thread.spawnWith(func(): string { let o = xs[0]; safe { o.status = "x"; } return o.status; })`
runs and mutates the caller's object. Vol 2 §2-1.8.1 makes `list[T]` Sendable only when `T` is, so this capture
should be E_NON_SENDABLE_CAPTURE (the spec's own implementation note says only captures whose declared type is a
non-Sendable class are diagnosed). b0027 18a90b7b used to demonstrate the "leak" as if it were legal; it now shows the
alias on the owner's thread and the forbidden capture as a commented line.

## `xs.map(s.field)` where the field is `fn(string): string` gives `list[Any]`

`current = current.map(stage.apply)` with `current: list[string]` and `apply: fn(string): string` is rejected
("cannot assign 'list[Any]' to 'list[string]'"). A typed comprehension over a local copy of the function works:
`let apply = stage.apply; current = [apply(img) for img in current];` (b0028 608d9a09).

## `system.text.parseInt` wraps on overflow instead of returning Err

`parseInt("99999999999999999999")` returns `Ok(7766279631452241919)`; the stdlib source documents "Returns Err on invalid
input" and a value that does not fit `int` is not a valid int. b0030 683880a6 dropped that input rather than show
parseInt accepting it.

## The `escape` filter works in template fences but not in i-strings

`i"{$ t | escape $}"` fails with `undefined identifier 'escape'`; inside a ```` ```(html):(none) ```` fence
`{$ name | escape $}` works (§1-16.4 lists `escape`). b0030 c05c94f5 uses the filter in its fence; 898eadfb (not a
template) keeps a small escapeHtml function.

## `const` rejects triple-quoted string, `char` and `bytes` literals

`const BANNER = """..."""`, `const G: char = c"\u{2713}"` and `const M = b"PC\x02"` are all E_CONST_NOT_EVALUABLE;
§1-6.2 makes any literal a const-expression. b0031 186a7703 keeps them as `let` and its explanation says so.

## i-strings do not process `\t` (and other backslash escapes) on the self-hosted runner

Already in other categories' notes; seen here in b0035 69a4bd13, where `i"line {$ i $}  said\tloudly"` produced a
literal backslash-t so the whitespace-collapsing demo printed `said\tloudly`. The row now builds that caption with a
plain string literal; the recorded output shows the collapsed tab.

## `bytesFromInts` wraps out-of-range values instead of clamping

The prelude reference (stdlib §21.13) says each element is clamped to 0..=255; `bytesFromInts([300, -1]).toHex()` gives
`2c` for 300 (wrapped). b0039 14612e72 explains the spec rule and only tests whether values fit, so the row does not
depend on either behaviour.

## Concurrent rows can see each other's directory listings (suspected)

The checker runs three rows of a batch at once in the same cwd. b0007 8581c683 once recorded a stray `63/o.svg` in
`walk("b7_thumbs")`; the only `logo.svg` in the batch is written by a different row (744b5a3f, `img/logo.svg` under its
own `b7_site_src`), so the listing looks contaminated by another process's walk (cf. loup#1192 staging names), not by a
real file. The row now walks its own `$TMPDIR/thumbs-<monotonicNs>` root and removes it in `finally`; three re-runs
were identical. Rows of one batch that shared a scratch file name were renamed apart (b0008 c56d96a5, b0021 0aa8e17b,
b0022 accbb7fe, b0023 82aa14da).
