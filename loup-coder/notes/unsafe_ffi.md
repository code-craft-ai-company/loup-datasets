# unsafe_ffi notes (loup-coder)

Batches: b0001..b0031 (930 rows). Topics: FFI (188, ~b0001-b0007), raw pointers (185), static mut (190),
unsafe fns/blocks (174), unions (167). Sorted by topic then kind.

## Verified syntax / behaviour (self-hosted `loup run` unless noted)

- Script: `@mode(host.scripted)`, `;` terminators, call `main();` at the end (or top-level statements).
- `.lphc` with `@mode(host.native)`: `func main()` is invoked automatically; runs under `loup run` (interpreter).
- `@mode(freestanding)` in a `.lpscr`: `loup run` runs `main()` automatically; NO top-level statements
  (E_TOPLEVEL_CONTROL_AOT). Semicolons optional. Works: local `buffer[T,N]`, `onstack var`, module `var` scalars,
  `@repr(C)` structs, `size_of[T]()`/`align_of[T]()`, `@unsafe(...)` funcs, `unsafe("…") { }` regions, `1u64` literals.
  FAILS on self-hosted: module-level `buffer` in freestanding ("unsupported instruction <other>"), raw intrinsics
  (makeBufferU64/bufGetU64: unknown on self-hosted, missing builtin on Stage0), Volatile `.read()/.write()`
  ("no method 'write' on a value of type Volatile" on both). Stage0 `bootstrap-run` does handle module-level buffer.
- Interpolation: `i"text {$ expr $}"` (NOT `{expr}` — that prints literally).
- Union types: `int | string | Cls`; match with `int(n) => …, string(s) => …, Cls(c) => …`.
  PITFALL: arm `int => …` (no parens) is a catch-all binding named `int`! Narrow with `if (v is string)`.
- `extern native "lib" func f(a: int32, s: string, h: NativeHandle, b: bytes, v: ReprCStruct): T;` type-checks in
  .lphc. Calling it under `loup run` fails ("unsupported instruction <other>"; Stage0: FfiBoundaryCheck). Never call.
  In host.scripted extern is E_EXTERN_NATIVE_WASM.
- `@unsafe("category: reason")` on extern/func/class; `unsafe("reason") { … }` region; `@unsafe("…")` on one statement.
  Categories: threadSafe, escapingBorrow, sendable, asm, distinct, overlay, mmio, init, transmute.
- `@repr(C)`, `@repr(packed)` (Wire{uint8,uint32} = 5 bytes), `@align(16)`; size_of[Vec2{f32,f32}] = 8.
- `class X { let handle: NativeHandle; new(h: NativeHandle) { this.handle = h; } func finalize(): void {…} }`;
  `del obj;` runs finalize immediately (prints). `unique class` only in host.native/dual (`unique let t = T();`).
- `interface I { func f(): int; }`, `class A implements I { pub func f(): int {…} }`.
- `synchronized class C { var n: int = 0; pub modifier func inc() … }` — EVERY method touching var fields must be
  `modifier` (even reads, E_MODIFIER_REQUIRED); callers wrap in `safe { … }`.
- `Atomic.new(0)` (int only; bool rejected): load/store/fetchAdd/fetchSub/fetchOr/fetchAnd/fetchXor;
  `compareExchange(exp, new)` returns tuple[bool,int] (`r.0`, `r.1`) — spec says bool (deviation). No `swap`.
- `Mutex.new(v)`: `withLock(func(g: MutexGuard[int]) => g.get())`, `g.set(x)`, `lock()` → guard, `g.release()`,
  `isLocked()`, `tryLock()` Option. `RwLock.new(v)`: withRead(func(g: RwLockReadGuard[int]) => …), withWrite.
- Module-level `var x: int = 0;` mutated from functions freely; inside a closure needs `global x;` first
  (E_GLOBAL_MISSING). `let G: Atomic[int] = Atomic.new(0);` at module level OK. `static var` in class OK.
- Threads: `Thread.spawnWith(func() => f(i))` returns ThreadHandle[int]; `.join()`. Thread.spawn(func(){…}).
  Captured class must be Sendable (E_NON_SENDABLE_CAPTURE).
- `buffer[T, N]` works in scripts; `buffer[T, _]` param. Struct element in hosted buffer: E_BUFFER_ELEMENT_HOSTED.
- bytes: `b"hi"`, `bytesFromInts([..])`, `.length()`, `b[i]`, `.toHex()`, `.toInts()`, `.slice(i)`, `.substring(a,b)`.
- `x as uint8` is CHECKED in the interpreter (NumericOverflowError on -1 / 300). Mask first: `(v & 0xFF) as uint8`.
- `@overflowWrapping` is IGNORED by self-hosted `loup run` (bug; Stage0 honours it). Mask manually.
- Exceptions: `class E : Exception {}`; `throw E("m")`; `catch (E as e)`; `e.message()`.
- No `int.toHex()`, `toFixed`, `padStart`. String: length, toUpperCase, trim, contains, startsWith, indexOf, replace,
  split, substring, chars, repeat, toInt.
- Tests: `func test_x(): void`, `from debug.assert import (expect, expectEq, expectThrows)`;
  `expectThrows(func(): void { … }, "ctx")` lambda must be typed `(): void`. "1 passed" = file count.
- `@interchange` pack/unpack NOT available in hosted modes (no member 'pack').
- Native build (`loup build --target native`) fails to link on this mac — cannot verify real C calls.

- `reads`, `edits`, `takes`, `shares` are reserved words: cannot name a field/var.
- `@repr(packed)` struct CANNOT cross extern native (E_EXTERN_STRUCT_NOT_REPR_C); only `@repr(C)`.
- Layout facts: @repr(C){uint32,uint8,uint64}=16; reordered {u64,u32,u8}=16 (tail pad); packed=13.
  @repr(C){4×f32,u16,u16}=20 align 4.
- `fn(int): int` typed params in extern native decls type-check (callbacks).
- `spawnBlocking(func() => f(x))` returns Task; `await` at top level of a script OK; async func returns Task[T].
- `nonlocal x;` needed to assign an enclosing local inside a lambda.
- `list.slice(a, b)`; `x.is_none()`, `.unwrap()`, `?? default`; `if (c) { a } else { b }` is an expression.

- Empty set: `set[string]()` (NOT `set()`). `set.add`, `.contains`, `.length()`.
- A param without a verb is `reads`: calling a `modifier` method on a class param is E_READS_MUTATION.
  Use `func f(edits x: C)` and call `f(edits: x)`. (Synchronized-class params seemed OK.)
- Calling a fn-typed STRUCT FIELD directly `d.init()` type-checks but fails at runtime on self-hosted
  ("no method 'init' on a value of type Driver") — BUG; bind first: `let f = d.init; f()`.
- `await group { x = spawn f(); }` with `var x = 0` fails: "cannot assign 'Task[int]' to 'int'" (book example
  pattern) — avoid; use sequential awaits or a list of Task + await each.
- Work: `with (r = C()) {}` for `class C implements Closeable { pub func close() }`; `gen func g(): Iterable[T]`
  with `yield`; `atomic { }` in async code; `@unsafe("sendable: …") class X implements Sendable` in scripts;
  `Mutex.tryLock()` Option; LifetimeError on re-entrant lock / guard-after-release (catchable);
  hosted buffer runtime OOB index -> IndexError; `system.json` stringify/parse/getString;
  `system.env` platform()/getOrDefault(); `system.time` monotonicNs(); string `byteAt(i)`, `byteLength()` (NO `toBytes()`). Reserved words: from, attempt, consume, reads, edits, takes, shares. No nested i"…" inside {$ $}. Bare `return;` not allowed in gen func (use break). host.native test files are not run by loup test (use lpscr). `unwrap()` on None -> UnwrapError (e.message field, not method). PartialInit[T] works in freestanding under loup run.
- Freestanding local overlay inside `unsafe("overlay: …") { var r: buffer[uint32, 8] = ADDR }` in an uncalled
  function compiles under loup run.
- Machine load can be ~40-50: programs take ~20s each, checker's 30s timeout hits. Use scratch
  `bin/runall.py <batch> [prefixes]` (sequential, 300s timeout) to find real errors; run checker when load drops.

- BUG: self-hosted `loup run` evaluates `gen func` and `async gen func` EAGERLY (whole generator runs before the
  loop body; break does not stop production). Stage0 `loup-bootstrap run` is lazy. Rows whose point is laziness
  use `@@@CHECK bootstrap-run` (b0003 7a508a7d, f8567900; b0006 72a1f715; b0008 93ca8b90).
- `"sep".join(list)` does NOT exist; use `list.join("sep")`. `unique` is reserved (cannot name a binding).
- `?` works only for Result in a Result-returning function (not Option).
- println(None) prints an empty line — don't print Options directly.
- Generic classes work: `class Ring[T] {…}`, `Ring[int](3)`. `shares` verb: `f(shares: x)`.
- Double `join()` on a ThreadHandle -> LifetimeError. Result works in freestanding.

- BUG: `==` on two lists is identity, not value (`[1,2] == [1,2]` false on self-hosted); expectEq on lists fails
  ("expected X, got X"). Compare renderings `i"{$ a $}" == i"{$ b $}"` or element-wise. Tuples/structs/bytes == ok.
- `del x` ALWAYS calls finalize() immediately (spec §1-6.11), even if other refs exist; make finalize idempotent.
- Reserved: local, consume, unique, from, attempt (+ verbs). `dict[k]` returns value (not Option) - use `.get(k) ?? d`.
- `float ** fractional` unsupported in interpreter: use `from core.math import (pow);`.
- `list.remove(index)` takes an index (use indexOf); `set.remove(x)` by value OK. `list.get(i)` returns T, not Option.
- `weak var f: T?` field needs `= None` initializer. Heterogeneous class list literal needs `let xs: list[Iface] = [...]`.
- Assigning a field of a class reached through another object inside a method needs `safe { }`.
- Calling a `modifier` method on another object passed as param needs `edits` param + `f(edits: x)`.
- i"…" strings do NOT process backslash escapes (\t, \", \r\n print literally): concatenate plain "…" strings for escapes. `shared` reserved.
- Native-book features verified under loup run (.lphc): `borrow` params (+ call prefix), `[lifetime ~a]` fns returning
  `borrow[~a] string`, `struct S[lifetime ~src] { borrow[~src] f: string; ... }`, inferred `borrow` struct fields,
  `excl borrow` (changes stay local - known gap), `noescape fn`, `unowned[~owner] var parent: C[~owner]?`,
  enum with borrowed payload, `~static`. Struct with `buffer` field: declare `var n: S;` (no ctor).
- Returned closures that compose fn params (`compose(f,g)` chains) produced `none` values once (b0005 e65c3f0a);
  simple returned closure works. Avoid compose chains.

- BUG: nested if-EXPRESSIONS (`if (a) { x } else { if (b) { y } else { z } }` used as a value) yield `none` for the
  inner branch on self-hosted. Use statements / early returns instead.
- `list.sort()` without args fails on self-hosted ("expects 1 argument"); pass a comparator
  `xs.sort(func(a: int, b: int) => a - b)`; strings: `a.compareTo(b)`.
- `finalize()` that writes a field must be `modifier func finalize()`. `gen` is reserved.
- `core.math.pow` with fractional exponent is unsupported in the interpreter (no libm); `sqrt` works.
- Closures assigning an enclosing local need `nonlocal x;` (even when passed to noescape fn).
- `excl borrow` after a bound borrow result in an inner block still reports E_EXCL_BORROW_ALIAS on self-hosted;
  use the borrow result unbound.

- BUG (both toolchains): `var c = MODULE_LET_STRUCT; c.f = x;` mutates the module-level `let` struct (aliasing);
  copying from a module `var` via a function return or a local struct is fine. Build fresh structs instead.
- Reserved: where (and from, attempt, consume, unique, local, gen, shared, edits...).
- Self-hosted: a FUNCTION accessing a module-level `buffer` (even host.scripted) fails ("unsupported instruction
  <other>"); top-level access works. Use bootstrap-run for those rows.

- BUG: an ENUM or CLASS as a member of a union mixing primitives (`int | string | MyEnum`), matched with `MyEnum(c) =>`, loses its payload
  (prints empty). Use class members in unions, or keep enums out of unions.
- `T | None` as a written type fails on self-hosted ("undefined type 'None'"); use Option[T].
- `spawn` is a keyword (await group) — don't name functions spawn. `size_of[PayloadFreeEnum]()` = 8.
- Unions of classes: `match` with class patterns does NOT discriminate on self-hosted (takes first arm) — BUG. Use `if (v is B) { let b = v as B; }` (as from a union works on self-hosted, not Stage0). Common methods callable directly on the union.
- BUG (both toolchains): hexadecimal literal PATTERNS in `match` (`0x10 => …`) never match; decimal patterns work.
- `bytes(b) =>` union-member pattern raises MatchError on self-hosted; narrow `string | bytes` with `is string` instead.
- dict literals as match-arm VALUES don't parse (`X => {"k": v}` is a block); assign inside a block arm.
- `attempt` reserved also as an enum payload name. `bytes.toHex()` exists.
- RULE (brief updated 2026-11-18): never mention toolchain versions/bugs/"self-hosted"/"bootstrap interpreter"/
  "1.25"/"currently"/"today" in rows (checker TOOLCHAIN_TALK regex, also catches float literals like 1.25!).
  Cite the spec instead: Mutex/RwLock/Atomic cells hold int values, compareExchange returns (bool, int),
  guards not released on drop, re-entrant lock = LifetimeError are ALL documented in §2-1.8.2's implemented
  surface. Run everything through `python3 -I tools/loupslot.py run|bootstrap-run|test` (runall.py does).
- Atomic: no `swap`; `fetchOr(1) == 0` claims a flag; `fetchAnd(0)` takes it.
- `RwLock.new(v)` / `Mutex.new(v)`: int values only (enum value rejected: expected 'int').
- Rendering an `Err` Result inside an i-string throws RenderError; match it first.
- `size_of[Option[int]]()` -> E_SIZE_OF_UNSIZED. Union-typed struct field (`int | string`) -> E_STRUCT_CLASS_FIELD (use a class).
- Function types are `fn(A, B): R` (not `(A) -> R`). `global a, b;` not allowed: one name per `global`.
- Lambdas with block bodies: `func(g: MutexGuard[int]) { ...; }` works; `func() => { a; return b; }` does not.
- FsCapability: writeText/readText/delete/exists/... (no `remove`). Plain param mutation -> E_READS_MUTATION.
- Bitwise not is `bnot x` (not `~x`). `finalize` is NOT run when a local goes out of scope (interpreter); use `del x;`
  for a deterministic release point. `return` inside a `with` block -> "may not return on all paths": assign then return after.
- `attempt`, `consume` reserved (also as param/function names). spawnBlocking returned from a non-async helper types as Task[Any].
- system.json parse/getString/getInt return Result (use `?`). Field assignment on an ARC class instance needs `safe {}`.
- `unsafe("asm: …") asm { "insn" }` compiles in an uncalled freestanding fn (no `:::` clobber syntax).
- Overlay struct field `@unsafe("overlay: …") var regs: buffer[uint32, 16] = ADDR` compiles in freestanding.
- Lock-release region: exception inside -> lock reacquired, object usable. Calling another synchronized object's
  modifier inside a region works. Empty reason `unsafe("")` is accepted (spec: E_UNSAFE_NO_REASON) -> never demo.
- `requires edits(dst), distinct(...)` declarations compile; call-site acks `edits(a)` are undefined identifiers -> avoid.
- `__file__` undefined on self-hosted.
- No `toIntRadix`/hex parse on string: write a small hexToInt. Mutating a list param needs `edits` + `f(edits: x)`.
- spawnBlocking runs its closure eagerly: an exception thrown inside surfaces at the spawn site, not at `await`;
  convert to Result inside the offloaded function.
- EMBEDDED RULE (brief 2026-11-18): embedded-context / firmware rows need `@@@LIB_NAME x` + `@@@LIB` (@mode(portable))
  imported by the harness (`from x import (...)`), or @mode(freestanding) code, or `@@@HOST_SIDE <reason>` for real
  host tooling (Linux gateways, workstation tools). Portable verified: structs, enums w/ payloads, Result/Option,
  tuples, generics (`Ring[T]` with `buffer[T, 4]` field), fn values, `pub const`, `pub let` struct constants,
  `?` in Result fns. Not portable: @repr/@unsafe, lists, floats, string ops, interface values, module var.
  A struct with a buffer field has no default: build it via a factory (`var b: buffer[int, 4]; return S(items = b);`).
  Freestanding code runs under `loup run` with floats (`1.0f32`), @repr, extern decls, println of enums.
  runall.py writes LIB to <name>.loup next to main.<ext> (or the test dir).

## Workflow
- Each row needs `@@@LOUP_TOPIC <noun phrase>` right after `@@@ROW <full source_id>`.
- Helper: scratch `bin/fixids.py <batch> [topics.txt]` rewrites 8-char id prefixes to full ids and inserts
  LOUP_TOPIC lines from a "prefix topic" file. Print rows with
  `python3 -c "import json;[print(r['source_id'], r['kind'],'|',r['topic'],'|',r['adjective'],'|',r['context'],'|',r['verb']) for r in json.load(open('batches/unsafe_ffi/bNNNN.json'))]"`
- Verify outputs in `out/unsafe_ffi/bNNNN.verify.json` ("results" dict, stdout) — check explanation numbers match.

## Mapping (Rust topic → Loup)

| Rust | Loup counterpart used |
|---|---|
| Calling C functions (FFI) | `extern native "lib" func`, `@repr(C)` structs, `NativeHandle` + owning class w/ `finalize`, `@unsafe("threadSafe:/escapingBorrow:")`, marshalling via bytes/buffer, interface seam with pure-Loup fake for `loup run` |
| Raw pointers | no pointer types in Loup: `NativeHandle` (opaque), `buffer[T,N]` + index, overlays `buffer = addr` (freestanding), `addressOf`, arena indices/handles, Option for null, ownership verbs reads/edits/takes/shares, weak |
| static mut | module-level `var`, `const`, module `let` holding `Atomic`/`Mutex`/`RwLock`, `synchronized class`, `static var`, `global x;` in closures, `@unsafe("init:")` |
| unsafe fns/blocks | `@unsafe("category: reason")` on func/extern/class, `unsafe("…") { }` regions (no runtime effect outside synchronized), statement-level `@unsafe`, lock-release regions in `synchronized` modifiers (§3-2.4.14, E_SELF_ACCESS_UNSAFE, E_UNSAFE_NESTED), `unsafe("asm: …") asm {}`, overlays `@unsafe("overlay: …")` (+ struct overlay fields), `@unsafe("sendable:")` opt-out, threadSafe/escapingBorrow claims, check-then-assert, and "safe by default" (checked ops need no unsafe); `safe { }` is a different concept |
| Union types | union types `A | B` (tagged, safe), enums with payloads, `@interchange` `redefines:` overlays (freestanding only), `buffer` reinterpretation by manual bit ops |

## Domains / frames used
(keep appending; avoid reusing frames)
- b0001 (FFI): soil HAL orchestration, EXIF binding review, thumbnail decoder contexts, log timestamp parser threads,
  KV store layering, isatty caching CLI, archive error table refactor, 2GB log compressor, legacy config parser,
  geocoder package validation, async upload hashing, codec reentrancy probe, motor PID setpoint, camera gateway codecs,
  sensor-fusion trace ring, I2C temp chip (extern/Volatile/asm compare), packet pool (raw/finalize/unique),
  flight-logger sample layouts, image resizer async compare, card validation codes, CRC-32 port, CAN frame layouts,
  event lib callback vs poll, units conversion (extern js), wc-style CLI, rate limiter Sendable, streamx escapingBorrow,
  C ring buffer wrapper, async telemetry RLE, DNS/TLS/HTTP orchestration.
- b0021-b0025 (unions): Content-Length union, Temp enum, notification fan-out, freestanding decoder debug, tags option,
  connection lifecycle, job states, index worker protocol, audit JSON, Option fallback, request attrs, du tree,
  thresholds, Json enum, chat router, media jobs, radio status, event blob, discounts, cache states, frame asserts,
  AST enum vs classes, mV normalization, request parse, raw/scaled, IoT broker, link frames, log fields, cmd worker,
  download state; ids, lexer, plugin errors, migration refs, config schema, perms, formats, CSV tags, import errors,
  orders Option, frame types, coffee menu, string|bytes bodies, websocket opcodes, doc conversion, TypeError context,
  pricing sentinel, shipment codes, --color, proto upgrade, zip-code tagging, pitfalls, jobs, Option/await, ...
- b0025-b0031 (unsafe fns/blocks): thumbnail cache region, kv binding module, frame pool sendable, resolver region,
  DMA overlay, boot clocks, telemetry serialization, region hit counters, packet region shrink, imgkit validation,
  hash/compress threads, audio escapingBorrow, copyFrame, compare rows (regions vs spawnBlocking/threads, assertions vs
  checks, three unsafe forms, sync vs Mutex vs Atomic, overlay vs Volatile vs copy, sharing tables, repr layouts);
  metrics registry, ring buffer designs, feature flags, clz asm, reason quality, page table, arena, sensor hub,
  signup validator, crc binding, frame injection, reviewer checklist, DMA descriptors, raw terminal, gazetteer,
  safe vs unsafe blocks, decoder backends, archive offsets, plugin init, checked ops, session tokens, thumbnails,
  matrix partition, report sharing, unsafe audit scan, timed cache, token bucket, block copy wrapper, template cache,
  regex replacement; base64, event callbacks, irq masking, stream reader, job runner, word counts, region budget,
  geo offload, settings JSON, async write buffers, breadcrumbs, db closed state, frozen price table, BSRR, buffer
  pool, UART overlay field, lz bound, legacy signer, getenv, fletcher16, hash ctx with, ssl init, stage table, shared
  table, log sink, bootloader, capability table, per-worker contexts, io_uring buffers, record packing; accounts
  transfer, packed routes, threadSafe consistency, malloc del, work ring, ByteView, async plugins, header injection,
  reverse shutdown, watchdog, nested regions, parallel validation, connection pool, layout self-test, LEB128, EEPROM,
  telemetry versions, hit counter, compression pitfalls, scratch pitfalls, buffer pitfalls, ARC + del, kv client,
  unique file, request ctx structs, NUL paths, header buffer, bitmap allocator, guard misuse, resource registry;
  b0029-31: sqlite offload, order book, chunk uploader, borrow checksum, GPIO pins, trace merge, colours, TIM2 regs,
  resolver Option, CSV scan, word map-reduce, metrics batch, temp files, decoder counts, file sniffing, flash config
  CRC, hexpatch, driver claims, native cross-check, tokenizers, lock splitting, handle budgets, CRC unit, audio RMS,
  batch writer, newtype handles, image fallback, internal boundary, RLE/unit tests, generational handles, stat decode,
  retries, trace hooks, clock mask, nested with, route limits, two-phase config, call log, shards, worker table,
  base64 sizing, native maps, bounded queue, TLS steps, drop-oldest ring, header interner, fetchAdd claiming, RNG,
  timespec, partial writes, nibble table, valve control, error mapping, review tracker, cancel flag, preconditions,
  atomics refactor, geocoder memo, RAM budget.

## Audit (2026-11-19, second agent)
- TOOLCHAIN GAP: `xs.enumerate()` (core §1 `for ((i, x) in xs.enumerate())`, e.g. line 4935 of the core volume) is
  rejected on both `.lpscr` and `.lphc`: "type 'list[int]' has no method 'enumerate'". Index loops stay.
- Unwrapping `func main()` in scripts exposed two bugs: a FUNCTION reading a module-level `buffer` fails on the
  self-hosted interpreter ("unsupported instruction <other>"), so the 9 scripts whose main held a buffer keep it in a
  named function called from top level; and a top-level `var w` shadowed a loop variable captured by a thread closure
  ("operator '*' on non-numeric value"), renamed.
- TOOLCHAIN GAP: `__execmode__` (core §1-2.2) is an undefined identifier on the self-hosted interpreter in both
  `.lpscr` and `.lphc`; `if const (MODULE_CONST)` works, so build-configuration choices use a module `const`.
- BUG (both toolchains): a function-local hosted `var b: buffer[int, N]` is NOT re-zeroed per call; the second call sees
  the first call's elements (`func h() { var b: buffer[int,4]; b[0] = b[0] + 1; return b[0]; }` prints 1 then 2).
  §3-3.17c says managed-mode local aggregates are per-invocation. b0005 b9538a83's histogram printed "total 160 of 64";
  it now uses a list. Watch for other function-local buffers used by more than one call.
- `for await (x in gen())` at the top level of a scripted file: `'for await' requires an async context`, though
  a plain top-level `await` runs. Rows that consume an async generator keep it inside an `async func`
  (b0006 72a1f715).
- `RwLock[set[string]]` / any non-int lock cell: `argument 1 of 'new': expected 'int'` (matches §2-1.8.2's
  "Implemented surface (v1.20)", values as `int`).
- Hex integer literals as `match` patterns never match (`match b { 0x10 => 1, 0x7F => 2, _ => 0 }` returns 0 for
  16 and 127 under `loup run`, freestanding). Decimal patterns work; rows keep decimal patterns without
  explaining why (b0022 0b4d215a).
- Checker leniency (spec rules the toolchain does not enforce): `@repr` in `host.scripted` runs, though §3-3.10
  makes it `E_REPR_NOT_NATIVE`; `parseInt(s) ?? 0` runs, though the core volume says `??` does not interact with
  `Result`; `let xs = …; xs[0] = 1` on a `let`-bound list runs. Rows were rewritten to the spec forms
  (`host.native`, `.unwrap_or(d)`, `var`).
- A function-typed parameter named `write` cannot be called: `value is not callable (string 'write')`
  (interpreter, b0002 636dbc62); any other name works.
- Deleting an object does not finalize an object it alone holds: after `del inv`, a `FakeDoc` held only in
  `inv.doc` kept its `finalize` from running (b0002 7c8e2835). The owner's own `finalize` runs; rows close
  held resources from it.
- Function-typed parameters named `read` or `write` cannot be called (`unsupported intrinsic or unknown function
  'read'`, `value is not callable (string 'write')`): the names resolve to builtins first (b0003 8852b25b).
