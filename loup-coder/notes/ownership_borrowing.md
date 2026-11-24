# ownership_borrowing notes

Scratch: /private/tmp/claude-501/-Users-myron-ccai-repos-components-loup/fe58d1a5-4279-4bce-b125-5924ca351eb7/scratchpad/ownership_borrowing/
Show a batch: `python3 <scratch>/show.py b0001`. Check: `python3 -I tools/check_batch.py ownership_borrowing bNNNN`.

## Sources read
- loup-books/loup-scripting/ch19 (memory safety; THE key chapter), ch08 (classes), ch13 (concurrency), ch16 (testing)
- loup-books/loup-native/ch09 (ARC, del/finalize, weak, local/shared), ch15 (verbs, synchronized), ch16 (borrow/excl borrow/noescape),
  ch17 (unique class, consume), ch18 (lifetimes, unowned[~]), ch20 (threads, Mutex, Atomic), ch25 (patterns)
- spec core §1-10.3 (value semantics), §1-10.3.1 (no class fields in structs: E_STRUCT_CLASS_FIELD), §1-10.3.2 (move-only structs),
  §1-10.7 (`with` copy), §1-8.11 (unique class, collections of unique: UNIQCOLL-1), §1-8.9 finalization, §3-2.4.x ARC/verbs/lifetimes

## Verified syntax (all run under target/loup-units/loup run)
- `@mode(host.scripted)` top-level script; `.lphc` with `@mode(host.native)` + `func main(): void` also runs under `loup run` (use `@@@EXT lphc`).
- `println(i"x = {$ expr $}")`; `print`; lists print like `["a", "b"]`; `println(list)`.
- struct: `struct P { x: int; var y: int; }` ctor `P(x = 1, y = 2)`; fields without var are immutable. `p with (y = 9)` copy.
  Struct methods: `pub func f(): T { this.x }` (no modifier on struct methods).
- class: `class A { pub let n: string; pub var v: int = 0; var priv: int = 0; new(n: string) { this.n = n; } pub modifier func m(): void {...} }`
  Writing var field → method must be `modifier`; call modifier / write pub var from outside → inside `safe { }` or `safe func`.
  Class with no `new` → generated named ctor.
- verbs: `func f(edits xs: list[int])` call `f(edits: xs)`; `takes` → `f(takes: x)` then x unusable (E_USE_AFTER_TAKE); `shares` → `f(shares: x)`.
  A function with an `edits` CLASS parameter that calls modifiers must be `safe func`, called inside `safe {}`.
  `edits` on struct/list works without safe.
  `pub takes func close(): int` consumes receiver.
- `borrow` param: `func f(borrow n: Node): int`, call `f(borrow n)` or `f(n)`. `excl borrow` only struct/unique types; writes through excl borrow DON'T reach caller under loup run (bug) → use edits.
- `noescape fn(int): bool` param; lambdas need explicit return type: `func(n: int): bool { ... }`.
- lifetimes (all modes): `func longest[lifetime ~a](borrow[~a] x: string, borrow[~a] y: string): borrow[~a] string`;
  `struct Field[lifetime ~src] { borrow[~src] line: string; start: int; }` ; `~static`; inferred: `struct Span { borrow source: string; ... }`
  `enum Token[lifetime ~src] { Word(borrow[~src] string), Number(int), }`
  `unowned[~owner] var parent: TreeNode[~owner]?` in `class TreeNode[lifetime ~owner]` — host.native only.
- `unique let x = Obj(); let y = x;` moves (E_USE_AFTER_MOVE). `unique class` + `consume` native only.
- `weak var parent: Folder?` assign `Some(home)` (never cleared in 1.25).
- `del x;` calls `func finalize(): void` (only on del under loup run).
- `with (out = W()) { ... }` needs `implements Closeable` (close()) or `Scoped[T]` (scope_enter(): T, scope_exit(error: Option[Any]): bool).
- `try { } catch (IndexError as e) { e.message } finally { }`; `throw RuntimeError("..")`; ValueError, KeyError.
- `xs[1:3]` slice copies; `xs.clone()`; `xs.slice(a,b)`; `s.substring(a,b)`; `s[6:]`; `xs[10]` → IndexError "list index 10 out of range (len 6)".
- dict: `d.get(k) ?? 0`, `d[k] = v`, `d.contains(k)`.
- Option: `Some(x)`, `None`, `match o { Some(v) => ..., None => ..., }`, `o ?? dflt`, `o.unwrap()`, `o.is_some()`.
- Threads (scripted ok): `Thread.spawnWith(func() => f(x))` → `ThreadHandle[int]`, `h.join()`; capturing a class → E_NON_SENDABLE_CAPTURE.
  native: `class S implements Sendable { pub let n: Atomic[int] = Atomic.new(0); pub let m: Mutex[int] = Mutex.new(0); }`
  `m.withLock(func(g: MutexGuard[int]): void { g.set(g.get()+1); })`, `a.fetchAdd(1)`, `a.load()`; Mutex only int in 1.25.
  `synchronized class C implements Sendable { var h: int = 0; pub modifier func rec(): void {...} pub modifier func total(): int }` (native).
- async (scripted): `async func f(): Task[int]`, top-level `await f()`; `await group { a = spawn f(); }` with `var a = 0;` declared before. `atomic { }`.
- `spawnBlocking(func() => ...)` returns Task; captures must be Sendable.
- test: `from debug.assert import (expect, expectEq, expectThrows, expectSome, expectNeq, expectContains);`
  `expectThrows(func(): void { ... }, "ctx")` returns the Exception. `loup test --strict dir` reports files ("1 passed").
- NOT available: `Copyable` prelude interface (undefined type) — define own interface; `defer` doesn't run; `arc let`; sync.* imports.

## Rust topic → Loup mapping
| Rust topic | Loup counterpart |
|---|---|
| Borrowing rules | `reads` default param (read-only), `borrow`/`excl borrow` (E_EXCL_BORROW_ALIAS), verb acknowledgement at call site, modifier+safe |
| Mutable vs Immutable references | `reads` vs `edits`, `let` vs `var`, struct field `var`, modifier methods, `excl borrow` |
| Move semantics | `takes` verb (E_USE_AFTER_TAKE), `unique let` moves (E_USE_AFTER_MOVE), takes-receiver methods, move-only structs, unique class/consume (native) |
| Copy vs Clone | value types (struct/list/dict/tuple copied on assignment) vs class references shared; `clone()` on collections; `with` copy; hand-written `copy()` on classes |
| Lifetimes and elision | lifetime labels `[lifetime ~a]`, `borrow[~a]`, `~static`, inferred struct lifetimes (≈ elision), unowned[~owner] |
| Dangling references | ARC keeps referents alive; no null (Option); weak; lifetime checks E_INFERRED_LIFETIME_ESCAPE/RETURN; checked indexing |
| Slices and memory safety | `xs[a:b]` slices copy + clamp; checked indexing IndexError; substring; borrowed view structs (Field[~src]) |
| RefCell and Rc | Rc → ARC class references (shared); RefCell runtime borrow → compile-time `modifier` + `safe`; weak for cycles |
| Interior mutability | `let` binding to class whose `var` fields change via modifier; synchronized class; Atomic/Mutex (native) |
| The Drop trait | `finalize()` + `del`, `Closeable`+`with`, `Scoped[T]`, try/finally (defer not running in 1.25) |
| crates/library | Loup modules / packages; "library crate" → "a shared Loup module/library API" |
| embedded | scripted simulations with fixed-size buffers, or host.native .lphc |

## Domains / frames used (avoid reuse)
b0001 (Borrowing rules: best_practices/compare/explain_concept): log-analytics threads, tag-normalization library review, telemetry clamp,
page allocator refactor, HTTP middleware, CAN frames (native), tidyname CLI, thumbnail async, kernel ring buffer, PWM fan table E_VERB_REQUIRED,
payroll code review, feature-flag pipeline, LoRa encoder, game-console event queue noescape (native), particle compaction, fraud scoring async compare,
shop cart debugging compare, job scheduler borrow/shares/takes, geometry library zero-cost, calibration struct vs class, lexer Cursor excl borrow,
hostname longest lifetimes, DMA unique class (native), connection-pool modifier/edits/synchronized (native), CSV Field view, sensor fusion ELI5,
lgrep CLI, directory-size borrow (native), web server Atomic/Mutex (native), firmware chunk checksum async.

## Workflow
- In the .txt, write `@@@ROW <8-char id prefix>` then run `python3 <scratch>/fixids.py bNNNN` to expand to full source_ids (NEVER invent full ids).
- Every row needs `@@@LOUP_TOPIC <noun phrase>` before @@@CHECK.
- Reserved words that bit me: `from`, `consume`, `shared` (can't name params/functions). No `len()`; use `.length()`.
- Closure assigning a module-level var needs `global name;` as first statement in closure body (nonlocal for function locals).
- `10 / 4` is int division (2) on ints.

## Toolchain bugs / gaps seen
- self-hosted `loup run` rejects `x = spawn f()` inside `await group` ("cannot assign 'Task[int]' to 'int'"); loup-bootstrap runs it → use `@@@CHECK bootstrap-run` for await-group rows.
- `Copyable` interface from spec §1-8.4 example is not defined (undefined type 'Copyable').
- (from books) excl borrow writes don't propagate under loup run; finalize only on del; weak never cleared; defer doesn't run.

## forkC (b0036-b0046)
- b0036 done. Gotchas: `reads` reserved (can't name a binding); float+int needs `(x as float)`; `\"` inside i"..." prints the backslash (bug) - build JSON with `const Q = "\"";` and `+`.
- `let xs = [..]; xs.push(..)` works (let only blocks rebinding); `let p = S(..); p.varField = ..` works. Assigning to an `edits` param name (`q = ...`) → "cannot assign to immutable binding".
- b0036 domains: inventory, gazetteer, k-mers threads, weather CSV threads, histogram, LED strip, wf CLI, chat session, HTTP conn state, infusion pump, invoice JSON, URL shortener, process table, leaderboard, wallet, trace ctx, audio DSP, address validation, grid, playlist, robot arm, session cache, pricing engine, disk quota, avatar cache async, hospital audit, drone hub, toy VM, monte carlo, flow meter.

## forkD
- BUG: list `==` compares identity, not contents (`[1,2] == [1,2]` is false, both self-hosted and bootstrap). Compare `.join()` text instead.
- BUG: `defer` in self-hosted `loup run` crashes: "interpreter v1: unsupported instruction pushdefer". Never put defer in code (comments only).
- No `list.insert`, no `list.sum()`, `string.indexOf` takes 1 arg (use `s[k:].indexOf(x) + k`). Slice assignment only on local `var` list, not on params (even edits).
- bytes: `b"\x01\x02"`, `.toHex()`, `pkt[a:b]` slices bytes, `pkt[i]` int; out-of-range message says "list index".
- OBSERVED (both toolchains): slice `m[0:2]` and `m.clone()` of a NESTED list are shallow: writing `band[0][0]` changes `m[0][0]`. Plain `var copy = m` is deep. Spec table calls clone() "a shallow copy"; COLL-1 says copies independent at every depth -> divergence. Avoid relying on it; may use as a pitfall noting 1.25 behavior.
- async gen: `async gen func chunks(...): AsyncIterable[list[int]] { yield ...; }` consumed by `for await (c in chunks(..))` inside an `async func`.

## forkA
- i-strings do NOT process backslash escapes (`i"c\"d"` prints `c\"d`); build quotes with plain strings `"\""`.
- `template` is reserved (param name). Match arms whose body is an assignment need braces: `Some(h) => { h.prev = Some(p); },`.
- A `weak var` field without default makes the generated ctor require it; write `pub weak var parent: T? = None;`.
- A method storing a param (e.g. into head) needs `shares p`; mutating a class param needs `edits p` (even inside a modifier method).
- Getter returning `this.msgs` hands back a copy (`var g = box.items(); g.push(x)` leaves box unchanged) — verified.
- E_BORROW_CLOSURE_ESCAPE (closure capturing borrow[~p] bound to a plain fn local) is NOT reported by self-hosted loup run; avoid claiming it.
- E_INFERRED_LIFETIME_RETURN IS reported in scripted mode.

## forkB
- Reserved words also: `attempt`, `local` (cannot name params/vars). No prelude `parseInt`; use `s.toInt()` (or system.text parseInt → Result).
- Verified under self-hosted loup run: E_INFERRED_LIFETIME_RETURN, E_INFERRED_LIFETIME_ESCAPE (inside a function, `if` store), E_BORROW_CLOSURE_ESCAPE (needs `let f: fn(..)` binding), E_BORROW_ASYNC, E_BORROW_THREAD_CAPTURE, E_NOESCAPE_ESCAPE, E_SENDABLE_LIFETIME, E_UNOWNED_LIFETIME_MISMATCH (native). Top-level-script escape cases are NOT reported.
- Lifetime interfaces `interface R[lifetime ~src]`, `[lifetime ~a, T]` generics, `Option[borrow[~a] string]`, `with` copy of lifetime struct all run.
- Machine load can cause 30s checker TIMEOUTs; just rerun.
- i-strings don't process \" escapes; use let Q = "\"" and interpolate.
- self-hosted interpreter: no `float(x)` conversion ('unsupported intrinsic float'); avoid it.
- reserved: `local`, `unique` as names. Block lambdas must be `func(): T { ... }` (not `func() => { }`).
- BUGS (self-hosted loup run): escapes like `\n`, `\"` inside i"..." are printed literally (use plain-string pieces + join); `[1,2] == [1,2]` is false (list == compares identity; struct == works); `set` has no `clear()`; empty set literal is `var s: set[string] = {};` (no `set()`); `global a, b;` doesn't parse — one name per `global`.
- Load: checker 30s timeout can fail under heavy machine load; pre-run with forkC/pre.py (serial, no timeout) then rerun checker.
- No `chr()`; `ch.toInt()` / `.code()` on chars() items gives 0 / undefined — use an alphabet string + indexOf. `local` reserved.
- `[1] + [2,3] == [1,2,3]` printed false — don't rely on list `+`/`==`; compare element-wise.
- Machine load ~50 makes checker's 30s timeout fail; forkA runs programs via forkA/runb.py (300s timeout) then reruns checker when load drops.
- `@must_resolve unique class T` works in host.native: dropping without `takes` → E_UNRESOLVED. `implements Finalizable` (pub func finalize) works in scripts. `pub takes func close()` consumes receiver.
- A `return` inside a `with` body is not seen as a definite return: add a trailing `return` after the with block (E0001 'may not return a value on all code paths').
- empty set: `var s: set[string] = {};` (no `set()`). `new` is reserved (can't name a binding). if-expression mixing int(...) may infer Any → use var + if.
- BUG: calling a fn stored in a field list `this.actions[i]()` → 'no method actions'; bind first: `let f = this.actions[i]; f();`. `Releasable` (release()) works with `with`. io.fs has rename/copy/appendText.
- BUG (both toolchains): `with` copy of a binding that was itself created by a `with` expression aliases it:
  `let p2 = p1 with (a = 2); let p3 = p2 with (a = 3);` leaves p2.a == 3. Derive every copy from an original ctor-built value.
- with: if close() throws while the body already threw, the close() exception replaces the body's (body error lost). Structs can implement Closeable. A `del`eted var cannot be reassigned (E_USE_AFTER_DEL). Generic `class Guarded[R] implements Scoped[R]` works.
- `[1, 2] == [1, 2]` is FALSE under self-hosted loup run (list equality not structural); `global a, b;` not allowed (one name per global). In tests compare lists via join/i-string rendering.
- Struct methods can't see module-level `let` constants (undefined identifier) — use free functions or pass them in.
- expectEq(list, list) fails (list == bug); compare i"{$ xs $}" strings. async edits params work. loup test has its own 60s per-file timeout under load.
- CORRECTION: the "struct methods can't see module lets" line above was my own edit error; module lets are visible.
- Not reported (gap): element store into a `var` collection field (`this.cache[n] = v`) inside a NON-modifier method compiles; `let p = Struct(...); p.varField = 3` also compiles. Don't build claims on either.
- `with (a = X(), b = Y())` enters left→right, closes right→left (verified). `d[k].push(x)` mutates the dict's element in place (verified).
- Atomic[bool] rejected (store expects int); Atomic is int-only in 1.25; fetchOr/store/load work.
- `appendText` (and rename/copy) need `from io.fs import (...)`; writeText/readText/exists are prelude. Nested i-string inside `{$ $}` is a parse error. `\"` inside i-strings prints the backslash → build JSON with plain-string concatenation. A parameter named `env` printed as literal "env" in an i-string inside a lambda (avoid `env` as a name). `shared` reserved.
- BUG (both toolchains): `with`-copy of a struct read from a list element (for-in var, `xs[i]`, or `let x = xs[i]`) writes the change back into the source element (`for (z in day) { night.push(z with (level = 1)); }` changes day). Workaround: do the `with` inside a helper function on its parameter, or on a local `var` built by a constructor.
- i-strings do NOT process escapes: i"..
" prints a literal backslash-n; concatenate + "
" instead.
- `s.indexOf(x, start)` (2 args) not supported; use substring + indexOf. Mixed float*int is E_NUMERIC_TYPE_MISMATCH: cast with `as float`.
- `in` can't be a lifetime label name (~in fails).
- `attempt` is reserved (for-loop var named attempt → parse error); `local` reserved.
- Function types carry verbs: `list[fn(edits M): void]`, lambda `func(edits x: M): void {...}`, call `h(edits: m)`. async funcs accept `edits` params (call `await f(edits: m)`). A plain (reads) class param can't call modifiers — closures/handlers that mutate need edits.
- no string .code(); use indexOf tables for char codes. list.contains(classObj) is identity.
- list has no `insert` under self-hosted run; push then shift. `gen` reserved.
- E_MODIFIER_REQUIRED only fires for direct field assignment (this.x = ...); push / element stores on var fields in non-modifier methods are accepted (checker gap). Interface impl methods can be 'modifier'; call them in safe.
- reserved also: `gen` (field name), `final`, `consume`, `attempt`.
- forkC mapping used: Mutable vs Immutable refs -> reads vs edits verbs, let/var bindings, immutable vs var struct fields, modifier+safe, excl borrow (read-only use; writes via edits), E_WRITE_THROUGH_TEMPORARY, value snapshots.
  RefCell and Rc -> Rc = ARC class instances shared by reference (shares verb for retention, identity ==); RefCell = compile-time modifier/safe (no runtime borrow flag/BorrowMutError);
  weak back-links (never cleared in 1.25); cross-thread = Sendable + Atomic/Mutex/synchronized class (host.native); del/finalize for release; unique class/let as single-owner contrast; unowned[~] in native.
- forkC domains b0037-b0046: seat map, PDF indexer, box office, satellite tiles, ISBN, ledger threads, Kalman, REST etag, inode/hard links, adjacency graph, library loans, router config staging, temperature units, order state machine, UART rx, greenhouse, block copy, JWT, bank CSV, PNG workspace, backup blocks, packet filter, HTTP request borrow, sparse vectors, template ctx, medication orders, email dispatcher, token bucket, ECG window, tax brackets, arena, idempotency, GeoIP, receipt printer, metrics atomic vs sync, mixer, billing proration, envdiff, health checker, log tail, spreadsheet, varints, RPG bag, GPS waypoints, SemVer, BMS, vertices, CubeSat beacon, game save, RLE, password policy, cart service, firmware OTA, motor driver config, ad bidding, bitmap allocator, thermostat, gradebook, header scanner, package resolver, OCR pipeline, room booking, todo CLI, recipe scaling, elevator, CLI flags, vCard export, page tables, CDN purge, stock reservation async, CRC8, OAuth, document workflow, websocket rooms, message bus, SPI bus, firmware histogram, DOM tree, hexpatch, chat fanout, feature store, minute window, wc, JSON log lines, firewall versions, watchdog, memory budget, sensor ingest, IP counter, config hot reload, bookmarks md, market ticks, ctx pipeline async, GPIO, webhooks, deploy manifest, du, /proc snapshot, queue stats, physics, vending reducer, tar header, trade orders, ADC despike, audio frame pool, socket table, PID oven, log config, matrix norms, route counter test, coupon test, vibration ring test, ledger wrapper test, UART reg test, word count threads test, buoy codec test, settings store test, DNS host test, uniq, rate cache, pick list, spell check, Mat2, signup rules, wallet mutex, undo stack, link checker, usernames, EEPROM, req metrics, order book, LoRa AT, photo backup, e-paper, payment webhooks dedupe, resize CLI, ... (RefCell batches: job graph progress, tenant settings, glyph cache, thermostat observers, git-like repo, inode cache, notes async, chat room, calibration borrow, progress bar compare, device tree weak vs unowned, org chart, metrics registry, graph lib, build graph, buffers compare, sessions index, conn pool, scan stats, user registry, EXIF, textures del, tokenizer vocab, I2C bus, event bus, button callbacks, rate table, plugin storage, invoice links, flag store, task DAG, file handles, stop flag, crawler, response builder, DNS cache, venue booking, avatar cache weak, reservations, logger, file sync, scene materials, stream stats, packet bufs, TCP conn, device config, DMA channel, quotas, basket async, font metrics, env CLI, LRU list, dialogs leak, price agg, phase board, static site, FX rates, interner, essays, service registry, LCD menu, byte counter, catalog, config tree, parser pool, HAL LEDs, transactions takes, log lint, routes snapshot, pkg checksums, polygon, inventory items, API quota, middleware ...)
- list has no lastIndexOf (strings do).
- `attempt` reserved. Calling a fn stored in a list field: bind first (`let step = this.steps[i]; step(x)`), `this.steps[i](x)` is parsed as a method call. Private class fields are inaccessible outside (E_FIELD_PRIVATE).
- E_EDITS_STRUCT_ASYNC: async func may not take a STRUCT by edits (class edits OK). Callee-style generic parse trap: `dict[key]()` parses as generic call — bind first: `let f = d[key]; f();`. Reserved: where, shared, consume, from, reads, atomic. No list.insert(). finalize() cannot assign var fields (needs modifier).
- BUG: list == list compares identity (false for equal contents) on both toolchains; expectEq on lists therefore fails. Compare xs.join(",") strings instead.
- forkD done: b0047-b0058 all verify ok (Slices -> slice copies/clamping/checked indexing/lifetime view structs/E_MOVE_OUT_OF_BORROW; Drop -> finalize+del, Closeable/Releasable/Scoped with, try/finally, takes-close, @must_resolve, unique class del).
- Load note: under heavy machine load the checker's 30s timeout kills slow-starting programs; precheck with a no-timeout runner, then retry the checker.
- Closures assigning an enclosing function's local need `nonlocal x;` (native main too).
- More reserved words: reads, final, consume, shared, attempt, local, from, in. Reassigning `x = f(takes: x)` in a loop -> E_USE_AFTER_TAKE.
- BUG?: in a host.native loop, `match probe(x) { Some(acc) => { ...; f(takes: acc); } }` reports E_USE_AFTER_TAKE "previous iteration" for the fresh match binding. Work around: move the match into a helper function called from the loop.
- `s.indexOf(sub, start)` not supported (1 arg only).

## forkG
- An `edits` parameter cannot be rebound (`buf = other` -> "cannot assign to immutable binding"); write its fields instead.
- b0010 domains: notesync CLI, physics units, hospital bed board, image upload, GC content threads, audio batchconvert clone, spectrometer E_STRUCT_CLASS_FIELD, CSV recursion slices, session store getter, astronomy catalogue, podcast peak threads, lab results async, patient merge, Monte Carlo pi native, profile update with, weather frame, synth block unique let, k-mer table, top-like proc table, line-editor undo, hyperparameter sweep, PriceBook threads, ledger Money/Account, packet histogram native, course enrollment, freight scans async, compiler token stream, lab plate prototype, API gateway route table, telemetry dashboard stale read.

## forkF
- BUG (both toolchains): `var p = xs[i]; p.f = v` (struct read from a list element, also `let w = xs[i]; var w2 = w;`) writes back into xs[i]. Workaround: copy inside a helper `func withX(s: S): S { var c = s; c.f = v; return c; }` called with xs[i]. dict values (`var e = d[k]`) copy correctly.
- BUG (both toolchains): inside a function, `var c = moduleLetStruct; c.listField.push(x)` mutates the module-level struct's list. Top-level copies are fine. Workaround: build fixtures via a function returning a fresh struct, or pass the struct in as a parameter.
- BUG (self-hosted only): a `set` field is not copied with its struct (`var f2 = f1; f2.s.add(1)` changes f1.s). Use list fields in copy demos.
- BUG (self-hosted, native lane): a binding named `at` captured by a Thread.spawn closure resolves to a string ("no method 'add' on a value of type string"); rename it.
- `template` reserved (binding name).
- forkG: async tests work: `async func test_x(): Task[void] { let v = await f(); ... }` under loup test (a plain `func test_` cannot await).
- forkG: reserved also `gen` (field name), `edits` (param name), `final`, `shared`, `local`.
- forkG done: b0010, b0011, b0012 verify ok (b0011 = 13 test rows; b0012 Dangling rows: Option APIs, ARC eviction, generational handles, backward-removal loop, E_BORROW_THREAD_CAPTURE comment, borrow vs shares, weak menu tree, del texture, async ARC, fd table Option, inferred-lifetime Seg views, unowned[~owner] native).

## forkE
- b0002-b0005 done (Borrowing rules). Modes: 108 run, 11 test, 2 bootstrap-run (await group), 0 none; 23 rows are .lphc native.
- Self-hosted loup run: `for (x in xs)` while pushing to xs iterates only the original items (snapshot); native book says native visits appended ones. Don't claim either.
- `async safe func` doesn't parse; write `safe async func f(edits c: Cls): Task[void]` (class edits in async OK).
- `match` producing Option from a bare `None` arm needs an annotated binding: `let r: Option[string] = match ...`.
- forkF done: b0006-b0009 verify ok (Borrowing write_snippet tail; Copy vs Clone -> struct/collection value copies vs class references, clone() (shallow), slices, `with` copies, hand-written duplicate()/clone(): Self incl. covariant overrides, E_STRUCT_CLASS_FIELD, Sendable copies into threads vs Sendable class with let fields / synchronized class / Atomic in native).

## Post-completion audit (main, 2026-11-18)
- Closure-captures-parameter bug (closure resolves to same-named module binding): static scan (scratch closaudit.py) found 2 rows
  (b0008 1cbec910 top-level `start`, b0013 d8f6382e top-level loop var `r`); renamed the top-level bindings, re-verified.
- `ch.toInt()` on 1-char strings is 0: four hash rows (b0026 896eb317, b0029 e84a5562, b0033 6ffc20fc, b0035 7cd03b74) rewritten to
  `s.byteAt(k)`; b0026's duplicate detector previously reported a false duplicate. Re-verified.
- All 58 batches: verify ok, every row has LOUP_TOPIC, no diversity errors (scratch divsweep.py).
- From now on run Loup only via tools/loupslot.py; no subagents.

## Portable-library rework (embedded rows), main
- Portable lib pattern: `unique class X { var data: buffer[int, N]; pub var n: int = 0; }` constructed `X()`; structs with plain fields; enums for errors; no lists/strings building/float/class.
- `pin == "PA5"` (string ==) in a portable module is reported E_PORTABLE_FEATURE ("string operations that allocate") although the spec lists `==` in the subset: compare bytes with byteAt instead.
- borrow[~a] field of a unique-class type in a struct: E_STRUCT_CLASS_FIELD; unique class holding `unowned[~]` of another unique: E_MOVE_OUT_OF_BORROW in ctor. Use struct descriptors + borrow[~a] fields instead.
- A closure capturing an `edits` parameter (to call its modifier) is E_MOVE_OUT_OF_BORROW.
- Byte strings: `\u{02}` escapes work (`\x02` does not).
- A host.native .lphc harness may import a portable lib (threads/atomics stay in the harness).
- Buffer index out of range in a portable lib raises IndexError ("list index N out of range (len M)") under loup run.
- Portable modules get the freestanding frame-escape rule: a class instance created in a function/ctor and returned inside or stored into another instance is E_FRAME_INSTANCE_ESCAPES; take it as a `takes` parameter instead.
- `with` over Closeable/Scoped is unusable in portable modules in practice: scope_exit(error: Option[Any]) trips E_PORTABLE_FEATURE (Any). Use a scoped helper `withX(..., body: noescape fn(edits X): R)` or a `takes` release instead. `defer` crashes the self-hosted interpreter, avoid.

## Audit (lc-types, 2026-11-19)
- Toolchain gap: `list.enumerate()` is not a method on lists ("type 'list[string]' has no method 'enumerate'") although core §1-6.8 / §3475 examples use `for ((i, x) in xs.enumerate())`. Repro: `for ((i, x) in ["a"].enumerate()) {}`. Index loops kept.
- Toolchain gap: E_SAFE_ALIAS_MUTABLE (§3-2.4.12) is not reported: `let c = C(); let alias = c; safe { c.inc(); }` runs. Rows must not rely on it being reported at run time; describing it from the spec is fine.
- Verified enforced: E_SAFE_CONTEXT_REQUIRED (modifier outside safe), E_USE_AFTER_TAKE, E_MODIFIER_REQUIRED for reads of var fields in synchronized classes (spec §3-2.4.13 "guarded-field READS").
- Mode table §1-2.6: borrow / excl borrow / borrow[~name] / lifetime ~name / noescape / unowned are available in all modes, so host.scripted rows using them are valid.
- Toolchain gap: escapes inside i-strings are not processed: `i"{\"id\": \"{$ id $}\"}"` prints the backslashes. JSON-building rows keep string concatenation for that reason.
- No `list.insert` (neither stdlib reference nor toolchain); use an index shift.
- Toolchain gap: E_SAFE_BLOCK_AWAIT (§3-2.4.12) is not reported: `safe { await f(edits: c); }` runs. Rows found and fixed by scan (safeawait.py): b0005 0c8393e6, b0006 fb17129a, b0011 23e7ad34, b0057 7cd427c7, 949e5f5d.
- Bulk topic fix (lc-types audit): 50 rows had LOUP_TOPIC saying host.native while the code is a portable LIB + host.scripted harness; topics changed to 'portable firmware code'. Record each in its batch audit log as 'FIXED topic'. Rows:
  b0007 25eed6b8
  b0008 5a8df183
  b0011 b3760c77
  b0024 fe87a929
  b0024 bf57fa02
  b0025 d082f82c
  b0026 c372f5e4
  b0026 f8fb1291
  b0026 f901797b
  b0027 22c23206
  b0027 4b8c1672
  b0027 5f4ce914
  b0027 620c9e2f
  b0029 6c0e6675
  b0029 9afc1514
  b0029 eb27627f
  b0030 9fa66351
  b0030 e4b0186f
  b0030 456178e6
  b0031 afb984c8
  b0032 e4a0abb2
  b0032 fc7bf8ff
  b0032 27a91673
  b0032 add5f6ef
  b0033 91e4962a
  b0033 0eab8f47
  b0034 9a61c61c
  b0034 b887c127
  b0034 dd0bdc89
  b0035 090ce5ff
  b0035 1781e080
  b0035 b61f56dd
  b0036 8c8a0221
  b0036 26c2bef0
  b0037 a0ba5768
  b0037 491c890f
  b0038 0a4e5095
  b0039 5059525c
  b0041 6ac0e913
  b0041 9090002d
  b0041 be21b073
  b0042 4d630c78
  b0043 355d8632
  b0043 c42a7af2
  b0044 8706b52e
  b0044 8ae24d1d
  b0046 76decff2
  b0053 1ea5f322
  b0058 390bddec
  b0037 a0ba5768
  b0012 8592e89c (native -> portable)
- Toolchain gap: E_DEL_NOT_FINALIZABLE (§1-6.11) is not reported: `del x;` on a class with a plain `func finalize()` but no `implements Finalizable` runs. 44 rows did this; each is fixed in its batch (scan: grep `^\s*del \w` without Finalizable).
- Atomic[bool] (§2-1.8.2; runtime volume: "`Atomic[bool]` stores 0/1") is rejected: `Atomic.new(false)` is typed
  `Atomic[int]`, so `if (flag.load())` gives "if condition must be 'bool', found 'int'" and `store(true)` gives
  "argument 1 of 'store': expected 'int', found 'bool'". Rows keep `Atomic[int]` 0/1 flags (b0019 24f5a17d).
- A lambda with an `edits` parameter is not treated as a safe context (`func(edits b: OrderBoard, …) { b.move(…) }`
  gives E_SAFE_CONTEXT_REQUIRED); §3-2.4.12's implicit-safe rule names "a function or method", so lambdas keep an
  inner `safe { }` (b0021 4f1fec97). Named functions and async functions with `edits` parameters are safe contexts.
- `attempt` cannot be used as a variable name (parse error "expected identifier, found 'attempt'").
- A non-`modifier` method that calls a mutating method on a `var` collection field (`this.trace.push(...)`) is
  accepted (§3-2.4.11 makes it E_MODIFIER_REQUIRED); fixed by hand (b0022 ffe692cf, 1af9d7de).
- A top-level call passing an ARC class instance `edits:` outside any safe context is accepted
  (E_SAFE_CONTEXT_REQUIRED per §3-2.4.12's table); fixed by hand (b0021 0156156c, 183c1d31; b0022 8fa6da3a).
- `unique class` declared in a host.scripted file is rejected (E_UNIQUE_CLASS_ARC_BINDING "only valid in
  @mode(native) or @mode(freestanding)"), though §1-2.6 marks it available in every mode. Repro: a host.scripted file
  with `unique class Ring { pub var pos: int = 0; }` and `unique let r = Ring();`. The same class in a portable
  library imported by a host.scripted harness runs.
- A plain `let x = UniqueClass()` binding is accepted (§1-8.11 makes it E_UNIQUE_CLASS_ARC_BINDING); fixed by hand in
  134 rows.
- SPEC CONFLICT (for the lead): §1-8.11 "Thread transfer" says a `unique class` value may be MOVED into a
  `Thread.spawn` closure; §2-1.8.1 says classes are never implicitly Sendable and capture of a non-Sendable class is
  E_NON_SENDABLE_CAPTURE. The toolchain follows §2-1.8.1. Rows teach the §2-1.8.1 rule (b0030 222d28eb, b0031
  25831215) and avoid the "no move into a closure" claim.
- A `match` arm binding passed to a `takes` parameter inside a `while` loop is reported as consumed "in a previous
  iteration of the loop" (E_USE_AFTER_TAKE), though each iteration binds it afresh (b0031 3faec788 keeps a
  `var owned = img;` re-binding). Outside loops passing the arm binding directly works (b0030 c12ac045).

## Spec conflict: where `unowned[~name]` is available (found b0041 4f483e34)
- core §1-8 (instance fields, "Scope", line ~6657): "`unowned[~name]` fields are available in all six modes".
- compilation §3-2.4.3 header ("Applies to `@mode(host.native)` and `@mode(freestanding)`") and the core grammar note
  (~line 12149, "valid in `@mode(host.native)` and `@mode(freestanding)` files") limit it to native and freestanding.
- Rows make no mode-availability claim for `unowned` until this is settled.

## Toolchain: a plain class bound with `unique let` still needs `safe` for modifier calls (b0041 0436fb93)
- `unique let solo = ProgressRef(); unique let b = solo; b.advance(10);` -> E_SAFE_CONTEXT_REQUIRED ("ARC receiver").
  §3-2.4.11 exempts `unique` receivers. Rows keep the `safe {}` around such calls.

## Toolchain: `modifier` methods in interfaces do not parse (b0042 81b789c8)
- core §1-11 "`modifier` methods in interfaces" (line ~7991) allows `modifier func put(...): void;` in an interface.
- Repro: `interface Storage { modifier func put(key: string, value: string): void; }` -> E1001 "expected '(', found 'func'".
- 81b789c8 keeps a non-modifier `put` (which also hits the "non-modifier mutating method accepted" gap).

## Toolchain: match arm with a bare assignment body does not parse
- `None => crawling = false,` -> E1011 "expected pattern in match arm". Use a block arm `None => { crawling = false; },`.

## Async: a task can throw before its first await
- `safe { t = resolve(edits: c, name); }` raised the callee's exception at the start call, outside a `try` placed around
  `await t`. Rows put the anchored start inside the same `try` as the await.

## Toolchain: async generators run ahead of the consumer (b0048 d2400a83)
- §2-1.4: an `async gen func` yields lazily, one value per `for await` request.
- Repro: a generator that prints before each `yield`, consumed by `for await` with an `await` per item, printed all three
  "materializing" lines before the first item was processed. The row no longer prints from the generator.

## Toolchain: `for await` at the top level of a host.scripted file
- Top-level `await f()` works, but a top-level `for await (c in gen())` fails: "'for await' requires an async context".
  Rows put the loop in a named `async func` and await it.

## Toolchain: a `with` body that always returns still needs a trailing return (b0052 af34d87c, e4583bde)
- `func f(): string { with (r = R()) { if (c) { return "a"; } return "b"; } }` -> E0001 "function 'f' may not return a value
  on all code paths". Rows avoid the shape: they keep the result in a local, assign it inside the block (an early `return`
  inside the block still works) and return it after the block, so no unreachable `return` appears.

## Toolchain: an i-string nested inside another i-string's `{$ $}` does not lex
- `println(i"x {$ exists(i"{$ name $}.part") $}")` -> E0001 "unexpected character: $". Bind the inner i-string to a local.

## Toolchain: `with` and modifier exit hooks (b0056 5f4447db)
- A `Scoped[T]` whose `scope_exit` is a `modifier` needs the `with` statement inside `safe {}` (E_SAFE_CONTEXT_REQUIRED at
  the `with`), while a `Closeable` whose `close()` is a `modifier` is accepted in a `with` outside `safe` (the default
  `scope_exit` calls it). The spec says nothing either way; rows wrap the first case in `safe {}`.

## i-string escapes, again (escape sweep after b0057)
- The checker records whatever a row prints, so an i-string with `\n` or `\t` silently produced literal backslash text:
  three older rows (b0016 573f0ae8 byte counts, b0040 82d2e1f1 / 83104915 tab columns) and five of my own i-string
  conversions (b0053 32243582, b0054 7c034200 / eaec20d8, b0056 4862dfeb, b0057 8a3c5d6c). All fixed: escapes stay in
  plain string literals joined to the i-string, or the separator is spaces. A final sweep greps every recorded output for
  `\n` / `\t`.

## Thread closure inside a function reads a same-named module-level binding instead of the parameter (found in the count sweep)
`func spawnValidator(takes rows: list[string], offset: int): ThreadHandle[list[string]] { return Thread.spawnWith(func() => validate(rows, offset)); }`
called from a script that also has a top-level `let rows = [...]` (7 rows, partitions of 3): every thread validated the
whole module-level `rows` with its own offset, so stdout listed nine errors including rows 10 and 13. Lexical scoping
(§1-7) says the parameter shadows the module binding inside the function. The checker accepts any stdout, so it passed.
Avoided in b0035 13fe1996 by naming the parameter `partition`. A scan of the category for other function-local names
(parameters, locals, loop variables) that shadow a top-level binding and are read inside a lambda found no other case.
