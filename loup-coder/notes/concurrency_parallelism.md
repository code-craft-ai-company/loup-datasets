# concurrency_parallelism notes

Toolchain: `target/loup-units/loup run` (self-hosted). Scratch: the session scratchpad `concurrency_parallelism/`.

## Verified syntax cheat sheet (self-hosted `loup run`, .lpscr, `@mode(host.scripted)`)

- No imports needed for `Thread`, `ThreadHandle[T]`, `ThreadPool`, `Mutex`, `MutexGuard[int]`, `RwLock`,
  `RwLockReadGuard[int]`, `RwLockWriteGuard[int]`, `Atomic`, `spawnBlocking`, `spawnWorker`. `sync.*` does NOT exist.
- `Thread.spawn(func(): void { ... })` -> `Thread` (join(): void); `Thread.spawnWith(func(): int { return ...; })` -> `ThreadHandle[int]`, `join()` returns value or rethrows body's exception.
  Second `join()` -> `LifetimeError` "join() on an already-joined thread ...". `h.detach()`, `Thread.sleep(ms)`,
  `Thread.hardwareConcurrency()` (returns 1 under self-hosted run), `Thread.current().name` (prints `main`).
- SELF-HOSTED RUN: thread bodies run EAGERLY at the spawn site ("in thread" prints before "after spawn"). Never write a
  thread that waits for something another thread does later (hang). Fan-out then join is fine.
- `Mutex.new(0)` / `RwLock.new(0)` / `Atomic.new(0)`: INT ONLY (`Atomic.new(true)` -> type error). Use synchronized class for other state.
- Mutex: `m.withLock(func(g: MutexGuard[int]) => g.set(g.get() + 1))`, `withLock` returns body value;
  `m.lock()` -> guard, `g.release()`; relock without release -> catchable `LifetimeError` ("already held by THIS thread");
  `m.tryWithLock(f)` -> `Option` (None when held); `m.isLocked()`. `with (g = m.lock())` NOT supported (E_WITH_NOT_SCOPED).
- RwLock: `readLock()`, `writeLock()`, `.release()`, `readerCount()`, `withRead(func(g: RwLockReadGuard[int]) => g.get())`, `withWrite(func(g: RwLockWriteGuard[int]) => g.set(v))`.
- Atomic: `load()`, `store(v)`, `fetchAdd/fetchSub/fetchAnd/fetchOr/fetchXor/exchange` (return OLD), `let (ok, seen) = a.compareExchange(expected, desired);`.
- ThreadPool: `ThreadPool.new(n)`, `let r: int = pool.run(func(): int { ... });` (runs on caller), `pool.size()`, `pool.shutdown()`;
  run after shutdown -> `LifetimeError`; `ThreadPool.new(0)` -> RuntimeError.
- `synchronized class X implements Sendable { var q: list[Msg] = []; pub modifier func ...}`: var fields any type; every method that READS a var must be `modifier`. Mailbox/queue pattern works (list of enums with struct payloads).
- `class X implements Sendable { pub let a: Atomic[int] = Atomic.new(0); pub let m: Mutex[int] = Mutex.new(0); }` works; `let` fields of any Sendable type OK.
- `@unsafe("sendable: reason") class B implements Sendable { pub var n: int = 0; }` accepted; writes need `safe { }`.
- `unique class` rejected in scripted mode. `SharedBuffer.create` needs 3 args; avoid shared memory / core.atomic buffers.
- async: `async func f(): Task[int]`, `await` at top level OK. Calls run eagerly. `async gen func g(n: int): AsyncIterable[int] { yield ...; }` + `for await (v in g(3))` inside async func.
  `await group { spawn job(1); spawn job(2); }` with VOID jobs works. **BUG: `x = spawn job()` assignment in await group fails in self-hosted run** ("cannot assign 'Task[int]' to 'int'"); works under `bootstrap-run`.
  Workaround: collect tasks in `list[Task[int]]` then `await` each, or void spawns writing into a synchronized collector, or bootstrap-run.
- `await spawnBlocking(func() => expr)` / `spawnBlocking(func(): int { ... })` works. `atomic { }` block works (no await inside).
- Workers: `spawnWorker(path)` works if the script writes the worker file first with `from io.fs import (writeText);`. Messages: use strings (`msg as int` fails).
- Errors: `ValueError`, `RuntimeError`, `LifetimeError`, `IndexError`, `TimeoutError`, `AssertionError`; custom `class FooError : Exception {}`. NO `StateError`. `e.message`.
- Lists: `push`, `length()`, `slice(a,b)`, `map/filter`, `reduce(init, f)`, `join(",")`, `sort(cmp)` (needs comparator; no `sorted`). Dict: `get(k) ?? d`, `keys()`, `containsKey`, `length()`. `for ((k,v) in d)` broken -> iterate keys.
- string: no `padStart`. `str(x)`, `i"{$ x $}"`. Option: `match o { Some(v) => ..., None => ... }`, `o ?? default`, `isSome()`, `unwrap()`.
- `.lphc` with `@mode(host.native)` + `func main(): void` runs under `loup run` (no top-level statements). `.loup` `@mode(host.dual)` + `async func main(): void` runs.
- Test files: `from debug.assert import (expect, expectEq, expectThrows);` — ALL take a trailing context/message string:
  `expect(cond, "msg")`, `expectEq(actual, expected, "ctx")`, `expectThrows(func(): void { ... }, "ctx")` (closure must be `fn(): void`).
- No `Instant` in prelude.
- RESERVED WORDS (cannot name vars/funcs/params): attempt, consume, del, defer, global, portal, new, type, gen, macro, reads, edits,
  takes, shares, safe, where, suspend, dynamic, do, final, sealed, onstack, typeof, unique, volatile, atomic, synchronized, requires,
  lifetime, borrow, noescape, namespace, nonlocal, extern, unreachable, from, in, is, not, and, or, bnot, match, with, yield, Self.
- A method named like a field (`lines()` + field `lines`) -> type error. Name them differently.
- `list == list` compares identity (false for equal contents); compare `i"{$ a $}" == i"{$ b $}"`.
- No `.codePoint()`/`charCodeAt`/`ord`: use `from system.text import (toBytes);` then `toBytes(s)[i]` (int) and `.length()`; bytes not iterable with for.
- **EAGER EXCEPTIONS**: in self-hosted 1.25, an async body runs at the CALL, so its exception is thrown at the call, not at a later
  `await`. Pattern: keep `try { let t = f(); await t; }` together, or a guarded wrapper task that catches inside and returns a value.
  `spawnBlocking(...)` likewise throws at the call. Threads differ: `Thread.spawnWith` exception is deferred to `join()` (good).
- **ASYNC GEN IS EAGER under self-hosted run** (all yields produced before the first for-await body; break doesn't stop it).
  Bootstrap is lazy. Use `@@@CHECK bootstrap-run` for any row that claims/prints laziness or early stop.
- Fn values: `dict[string, fn(string): Task[string]]` of named async funcs works; `await h(x)`. Async lambdas NOT supported.
  Interfaces with `async func run(...): Task[string];` work. Class with `var` field + `modifier` method needs `safe { obj.m(); }` at call site.
- Checker requires `@@@LOUP_TOPIC <phrase>` after `@@@ROW`. Helper: scratch/addtopic.py file.txt topics.tsv (prefix8<TAB>topic).

## More facts (from b0002-b0006)

- `i"..."` does not process backslash escapes; use `let Q = "\"";` and concatenate for quotes.
- BUG: calling `int(...)` directly inside a `Thread.spawnWith` closure -> "value is not callable"; call it from a named helper.
- Structs cannot have class-typed fields or recursive `list[Node]` (E_STRUCT_CLASS_FIELD). List literals must be homogeneous.
- Function value in a field: copy out first (`let h = r.handler; await h(x)`); `r.handler(x)` is treated as a method call.
- `match` arm cannot be a bare assignment; wrap in braces.
- Parameters are `reads` by default; mutate via `edits p: T` and call `f(edits: x)` (E_READS_MUTATION otherwise).
- `spawn` inside a `for` loop within `await group {}` works (dynamic children). `spawn if (...)` does not compile.
- Test functions may be `async func test_*()`; `expectThrows` takes only sync `fn(): void`; use try/catch + expect for async.
- `throw X(...) from e` works; `e.cause` is Option. Don't print `e.cause` directly (stack trace with paths).
- BUG: exception thrown inside an async gen is not caught by try around `for await` under bootstrap-run. Yield an error enum variant instead.
- Worker scripts: use `str(msg)` (not `msg as string`) on the self-hosted runner.
- `@concurrent async func` accepted; doesn't enforce Sendable on class args. `Mutex[int]` OK as parameter type.
- Machine load can make the checker's 30s timeout fail; scratch `prerun.py` runs a batch's programs with a long timeout first.

## More facts (from b0007-b0012)

- More reserved words: local, shared, template (also `from` as a struct field).
- synchronized modifier calling a modifier on ANOTHER synchronized class -> E_LOCK_ORDER_MISSING; add `@lockOrder(n)` to both classes (callee higher rank).
- Worker exception: receive() returns None; join() throws WorkerPanicError. send after first receive -> WorkerTerminatedError. Module-level lets not visible inside workerMain.
- BUG: a function-local with the same name as a struct field (`let len = d.len;`) captured by a thread closure evaluates to the string "len".
- BUG: generic `synchronized class Pipe[T]` loses synchronized behaviour (needs safe {}). Avoid generic synchronized classes.
- BUG (unclear): spawnBlocking/thread code after a spawnWorker section in one async main -> IndexError; put worker section last.
- withLock releases on throw, but a `set` before the throw sticks. `int("13X")` -> uncaught interpreter error; validate digits first.
- Nested i-strings inside i-strings don't parse.

## RULES ADDED MID-RUN (brief update)

- NEVER mention toolchain state: no "1.25", "self-hosted", "eager", "planned", "not yet", "today's toolchain", "loup run takes turns",
  "int-only Mutex" etc. Teach the spec; just avoid broken constructs. Checker rejects TOOLCHAIN_TALK patterns (incl. code comments).
  Scratch scan: `python3 scratch/dump.py bNNNN` lists suspicious sentences (reads .txt).
- Run every experiment through `python3 -I datasets/loup-coder/tools/loupslot.py run|bootstrap-run|test <path>`; no own parallel runners; no subagents.
- Don't claim laziness/interleaving/parallel speedups that the output contradicts; describe the spec semantics without printing traces that show eager order.
- b0001-b0016 were scrubbed of toolchain talk (2026-11-18); b0013-b0018 written under the new rule.

## More facts (from b0013-b0018)

- `del x` calls `finalize()` immediately (also per alias); make finalize idempotent (Atomic.exchange(1) == 0).
- RwLock has `isLocked()`; write lock while holding read guard (same thread) -> LifetimeError. Double release / get after release -> LifetimeError.
- Assigning a module `var` from a closure needs `global x;`.
- `Option[MutexGuard[int]]`, `list[Mutex[int]]`, `dict[string, Atomic[int]]` work; `fn` values in synchronized classes; `pub modifier async func` in synchronized class.
- `new(...)` constructor syntax, `weak var p: T?`, `finalize`/`del` work in scripts.
- BUG: closure-captured locals named `at`/`len` evaluate to the string name. Rename such locals.
- `unsafe("...") { }` regions inside a modifier drop the lock (used by fork).

- Bound method values (`obj.method` passed as fn) -> "value is not callable"; wrap in a named func.
- `gen`, `unique` cannot name bindings/params. `string.compareTo` exists (use in sort comparators). `string.indexOf`, `slice(a,b)` ok.
- Avoid printing per-worker counts in thread demos (eager spawn makes worker 0 do all the work).

## Rust topic -> Loup mapping

| Rust topic | Loup counterpart |
|---|---|
| Async runtimes (Tokio) | Loup's built-in async: `async func`/`Task[T]`/`await`, `await group` (structured concurrency §2-1.2), `async gen`/`for await` (§2-1.4), `atomic {}` (§2-1.7), `spawnBlocking` (§2-1.9.3), event loop is part of the runtime (no external runtime crate); executor config `runtime.configure` §2-1.9.1 is planned; 1.25 runs async bodies eagerly. |
| Channels (mpsc) | No `sync.Channel` yet (§2-2.8 planned). Message passing via: synchronized-class mailbox (Sendable), worker `WorkerChannel` send/reply (§2-1.10), async generators as streams, `spawnWith` join fan-in. |
| Mutex and Arc | `Mutex[T]` (int-only in 1.25) §2-1.8.2, `synchronized class` (per-instance lock), class instances are ARC references already (no Arc wrapper; §3-2.4), Sendable classes share safely. |
| RwLock and atomic types | `RwLock[T]`, `Atomic[T]` (int), compareExchange, fetch ops §2-1.8.2; core.atomic Ordering (§2-2.4). |
| Send and Sync traits | `Sendable` interface §2-1.8.1 (one marker for both); E_NON_SENDABLE_CAPTURE, E_SENDABLE_UNPROTECTED_VAR, E_BLOCKING_CAPTURE; `synchronized` classes; `Shareable` §2-2.2; `@unsafe("sendable: ...")`. |
| Threads (std::thread) | `Thread.spawn`/`spawnWith`/`join`/`detach`/`sleep`, `ThreadPool` §2-1.8.3/4. |

## Domains / frames used (avoid repeating)

b0001 (async): price-quote aggregator, greenhouse humidity misting, invoice export, photo perceptual hash, log shipper 5xx,
storefront product page, game loot chest, weather package retries, drone boot, pump watchdog, SaaS job runner, exchange rates
code review, backup upload retry policy, PDF report pages, CSV row counts, allocator block reservation, webhook dispatcher,
chat in-flight metrics, firmware CRC chunks, hashing package compare, geocoding compare, build-log tail CLI, sign-up validators,
download quota atomic vs mutex, audio converter errors, weather buoy frames, word-frequency CLI, upload thumbnail/scan ELI5,
mirror probe CLI, CAN packet validation.
Openings used: "I'm writing", "Our greenhouse controller", "In production our", "Our photo-gallery backend", "A log-shipping agent",
"Each request to", "In a multiplayer", "I maintain a", "A drone's companion", "Write an imperative-style", "We need a",
"Code review request.", "Our shared package", "My async report", "Inside an async", "I'm debugging a", "A pull request",
"For a busy", "Implement an async", "I'm building a", "For a geocoding", "I'm designing a", "When a sign-up", "My download-manager CLI",
"While debugging a", "On a weather", "A CLI word-frequency", "Explain like I'm", "Coming from languages", "Teach me how".

b0002-b0006: done by fork (domains: ticketing, metrics, firmware, payment gateway, genome lab, kiln, rate limiter, LoRa gateway,
COBS serial, stepper motor, KYC, render farm, vending machine, Monte Carlo pi, UART CRC, GraphQL batching, irrigation, telescope,
payroll, satellite downlink, DMA pool, serial-port mailbox, thermostat, stock ticker, ... see fork report). "show an example of" used 4x.

b0007-b0012: done by fork (mailbox variants: bounded, ring, keep-latest, drop-oldest, dedupe, priority; workers; atomics seq; domains:
price scraping, PDF indexing, receipt printers, HSM, ATM journal, beehive, avalanche beacon, tram doors, infusion pump, espresso,
wind turbine, ECG, hearing aid, radiosonde, findtodo/syncdir/bulk-rename/exif-dump CLIs, ray tracer, Mars rover, hospital pager...).

b0013-b0018: done by fork (Mutex/ARC/synchronized; domains listed in its report: quota package, kernel fd table, VM page table,
CNC spindle, ICU ventilators, DNS cache, hotel booking, oscilloscope, JIT code cache, muon detector, RTOS event flags, seqlock...).

b0019 (RwLock/atomic): search index gen, battery gauge, concert seats, dupfind, tenant plan, parking garage, packet counter, transcoder stop flag, wc CLI, API gateway striping, DB-driver id allocator, TLS cert, auction bids, kernel PageRef, podcast downloads, ABA pool, cold chain, LLM token budget, event schema, plugin loader, word-length histogram, rate tier reload, import job cancel, label printer, chat session ids, soil moisture frames, imgconv cursor, URL router snapshots, vibration channels, set-top settings rev.

b0020: logging double buffer, crawler first-error latch, feature-flag rwlock vs mutex, telemetry quiescence, webhook partitions, upload stats, booking maintenance, warehouse ledger, metrics Counter interface, elevator floors, load-balancer round robin, anemometer wrap, backup verify CLI, LoRa slots, photo-frame decode gate, Lamport clock, debug counters, replica acks, mount table, GPU slots, kernel sched stats, tracing spans, allocator retries, chat lifecycle, OTA phases, ADC SPSC ring, report service await guard, drone geofence, stats parallelSum, VAT batch.
b0021: report shards last-finisher, API sampling, fitness band profiles, smart meter saturating, csvcheck max-errors, dual-core load, imgresize progress, repo linter checks, metrics Mutex->Atomic, genome windows spawnBlocking, sonar echo flag, export leader election, bulkmail guard leak, thumbnail async workers, product ETag JSON, grep max-count, async trace ring, upload limit, ride-hailing pitfalls, dirstat ordering, sensor hub flags, weighing scale rwlock pitfalls, invoice OCR, session guards, feature store, packet Statistics ARC, tank torn read, robot vacuum slot, glossary sharing, cfgwatch guard types.
- `\t`/`\n` escapes inside i"..." are NOT processed; build such lines with + and plain strings.

b0022: RetryStats review, sharded inventory, mirror-sync CLI, gift cards await race, maintenance window, upload sessions finalize, photo-dedupe CSV, log index monotonic, schema migration claims, init runlevels, cubesat HK hex, load-cell envelope, gateway health, build graph countdown, router clock cache, air-quality ring, energy quotes JSON, FX single-flight, e-ink segments, checkout admission, search epoch cache, storage lock ranks, websocket gauge underflow, sitegen timings, pricing versions, chest-strap frames, dataset-fetch stages, socket byte counter, map-tile spin-wait, sensor matrix.
- finalize() does NOT run at scope exit in scripts; only `del x` triggers it. Don't claim automatic finalisation timing.
- Mixed-type list literals rejected: use structs or parallel lists.

b0023: BLE argmin packed, latency mean packed, exif-strip captured int, discount/tax nested write, rec cache gen flip, event-id bitmap dedupe, fs indexer lock hold, tests: leader election, netprobe saturating, FeatureGate, packed word, request ids async, parallelSum diff, kernel log ring, striped CDN, ad bid floor reload, thermostat setpoint, hypervisor regdump, guard misuse; snippets: logger dirty mask, DMA buffer bitmap, photo-backup SIGINT, scoreboard optimistic, password audit any(), Prometheus exposition, SPI bus owner, menu render depth, pump heartbeats, router buffer leak, broker shutdown.

b0024: rolling restart floor, image cache stamps, maintenance flag, profile quorum, journal flush coalescing, csv2bin offsets, ConfigCell, JWT kid rotation, shipped-counter drift, storage daemon lock registry, inode allocator, order status table, once warnings; Sendable BP: e-bike ISR, server config let-sharing, hotel HttpRequest->struct, geocoding package types, CAN controller sync vs atomic, imgmeta cache on main, disk scheduler E_SENDABLE_UNPROTECTED_VAR, flight recorder snapshot, third-party tokenizer wrapper, ray tracer jobs, @unsafe review, log plugins, image job enum, wordfreq indices, card reconciliation, quadcopter mixing, parallelMapInts.
- synchronized class may hold a non-Sendable class in a var field; call its modifiers inside `safe {}`; class field must be `pub` to read from wrapper.
- Interface-typed captures (`let p: Plugin = ...`) accepted in thread closures.

b0025 (Sendable): SSH session auditor, invoice JSON lines, manifest-lint closures, video thumbnail E_BLOCKING_CAPTURE, fraud scoring concise, @concurrent orders, RequestStats 3 ways, pixel-stats Sendable vs Shareable, validation rule cache, shipping jobs compile-time vs lock, I2C Poll enum vs throw, DB connection wrapper vs owner thread, chat room 3 tools, motor gains struct vs class, logtail excl borrow, request context capture rules, webhook outcome enum payloads, kernel vector table, feature-config implicit rules, analytics CSV spawnBlocking, audio gain return buffer, cache warming ids, camera drop counter, active users refactor, print queue synchronized, log shipper ThreadHandle results, geofence @concurrent, middleware chain, retry callback closures, robotics Sendable/Shareable table.
- BUG?: assigning a field through an `excl borrow` struct param doesn't reach the caller (offset stayed 0). Avoid mutating through excl borrow.
- Struct fields are immutable unless declared `var` (e.g. `var rows: list[...]`).
- Passing a class to an async func that mutates it requires `edits` param + `f(edits: x)` (also for async).

b0026 (Sendable concepts/goals): report builder, disk scheduler owner thread, generic fanOut[T: Sendable], TaxTable v2 contract, test runner captures, NIC QueueStats copy, translation worker, audit exporter chunks, data logger cheat sheet, order notifier capture fields, session quote, dedupe-lines hashes, search backends, currency rate cache, ResponseBuilder->Response, ISBN concise, weather frames, ETL @concurrent group, calendar defensive copy, door-lock PIN, router stats sync->atomic, checksum-tree types, IPC enum, ParseError at join, vibration blocks, GPS fix ring, billing @unsafe race, block driver compile vs run, BBox validate-once, retry budget wrapper.
- Generic bound `func f[T: Sendable](...)` works. `Sendable` as a plain parameter type does NOT accept structs.
- Custom exception subclasses with extra fields cross `join()` intact (`super(message)` in constructor).
- BUG: `var mine = capturedStruct; mine.x = ...` inside a thread closure also changed the original struct (aliasing). Build fresh structs instead.

b0027: image transform offload, health probe closures, metrics exporters, price-sync SyncResult, encodeRecord API, packet header validation, bulk-thumbnail slices, warehouse stock, log-rotor extract fn, soil/leaf output buffer, access-log 2-stage, fleet/vehicle graph, metrics conformance check, serial port handles, CO2 frames, job spec enums, photo-import events, DMA channel, interest ledger ids, order subscribers, data-logger @unsafe->synchronized; pitfalls genome, payment, page cache, gateway decode errors, templates wrapper; rel: audio channels, process monitor, framebuffer borrows, sector encrypt round trip.
- A private helper method in a synchronized class that touches var fields must itself be `modifier` (then calling it from another modifier re-locks): use free functions for shared logic.

b0028: e-reader glyph table, chat presence, disk scrubber progress, todo-count CLI, job lib submit[T: Sendable], log dedupe per-thread, codec registry, battery atomic shrink, rocket telemetry bytes, soil burst sampling, thermostat config enum, firmware fletcher16, pressure calibration publish, template store, rain gauges, fetch-mirrors outcomes, map tiles async+blocking, payout exception context, websocket slot table, DAQ latest values, kernel page verify, metrics collector drain, HTTP head serialize, parallelFilterIndices, @concurrent classifier, generic parallelMap[T,U], IRQ routing, page-view batching, ScanReport struct result, LED pattern slot.

b0029: kernel module params Result, beehive rule book, diffstat, json-validate Result, event store spawnBlocking, journal seq, tests: pump counters, session store async, aggregation diff, resize snapshot, plugin registry, bulk-rename CollisionError; snippets: run queues stealing, trace context, robot peripherals, image-meta stages, tenant configs, balancing robot fusion, conveyor motor cmd, scratch budget, EEPROM facade, spellcheck, runOnPool[T], link checker, price lists diff, address normalisation Result, drone telemetry globals; threads BP: async PDF spawnBlocking, job lifecycle, csv-merge precheck.
- `Result[T, E]` with `Ok(v)`/`Err(e)` works and crosses join. Generic `async func runOnPool[T: Sendable](f: fn(): T): Task[T] { return await spawnBlocking(f); }` works.

- SPEC RULE (§2-1.8.3): an async task may NOT call Thread.spawn directly (compile error per spec, toolchain accepts it). From async use spawnBlocking or ThreadPool.run; or call a sync helper that spawns+joins. Fixed rows d8985bca, e1b64444, a7d2e861, 68749263, 07ddfe19 (2026-11-18). ThreadPool.run in async func works.
- `xs.map(func(c) => pool.run(...))` loses type (list[Any]); use a loop with typed `let r: string = pool.run(...)`.
b0030 (threads): buoy SD writer, search JSON chunks, ingestion pool hashing, runAll helper, dashboard fan-out, parcel sorter chunking, audio resample pool, trade recon pool reuse, risk hardwareConcurrency, OTA CRC chunks, backup-cli detach ping, firewall summaries; compare: travel quotes 3 ways, customer validation per-item/chunks/pool, fraud spawn vs spawnWith, metrics flusher join vs detach, schema throw vs Result, solar inverter loop vs map, thumbnail pool review, md2html threads vs worker, process table threads vs spawnBlocking, genome reference shared, native sum of squares (.lphc), gateway signatures, bright pixels 3 ways; concept: log-compress spawn vs spawnWith, geodesy join errors, insurance threads vs tasks, thumbnailer Thread.current, invoice burst pool.

b0031 (threads concepts): native moving average, pool lifecycle docs, session cleanup detach->join, weather tx sleep (lphc), checksum-lib facade, email template try placement, lookup handles dict, stemmer map idiom, compaction progress ids, join-once review, bus error hierarchy, CSV upload spawnBlocking, Encoder facade over pool, join as sync point, image probe pool return, chunk range validation, supervisor restarts, video frame indices, ranking pool sized by cores, game shards, static vs dynamic split, db-dump exit codes, parallel merge sort, thread cannot await; goals: JSON export pool bound, fsck join errors, generic Job[T], geo-tiling phases, batch API join order, embedded LifetimeError checks.
- Generic classes `class Job[T: Sendable] { let handle: ThreadHandle[T]; }` work. More reserved: template, shares.

b0032 (threads goals): KV thread-per-connection, status scatter-gather, moderation pool, log segment Compression owner, flight recorder seq, release-check parallel(), Executor interface, spectrum bins, payroll import pool, du per subtree, parallelFor, bounded poll vs join, mapReduce, receipt request ids, native bright pixels (lphc), deploy gate, processBatch API, Device pollers, config snapshot formats, BatchGeocoder pool, irrigation roles, startUpload handles, manifest retries, colour correction bands, indexer worker reports, log stage pipeline, WorkerGroup, contacts aggregate error, maxParallel waves, MergeJob safe API.
- Lambdas `func(x: T) => { block }` NOT supported; use `func(x: T): R { ... }`. `string.indexOf(s, start)` not supported (1 arg only).

b0033: trip planner fork-join types, billing close stages, 32KB block pool, telemetry CSV size cap, image pyramid join-all, profit zipWith, dependent chain, render thread budget, bench-report columns, maintenance lifecycle, img-optimize wrapper, sensor placeholder lines, pricing threshold, rate card/counter/cart review; pitfalls HVAC, plugin host errors, server threads, CSV stats debug, histogram validation; rel: search request captures, gateway by-value, geo-IP ARC, excl borrow buffer, compile vs run checks, encoder ticks, booking tasks vs threads, scheduler outliving helper, bulk-convert exceptions; examples soil summaries layout, link-audit abort.
- `sealed` reserved.

b0034 (thread examples): ETL extractors, photo contest spawnBlocking, invoice totals refactor, recommendation scorers pool, log error ranges, telemetry modem retry pool, CAN burst waves, hashAll maxThreads, bank statements layout, flash popcount, IMU axes, TSV schema export, parallelAny/All passwords, segmented sieve, firmware sections, unit files, notes Indexer, join-in-loop review, migration stop flag, LED exchange log, audio DSP chain, package checksums, binary frames, test-runner fail-fast, avatar Option, thermal frames waves, build driver compile+link, transcode LPT partitioning, shard k-way merge, HTTP status mapping.
- `int(...)` inside a sort comparator closure also hits 'value is not callable'; precompute ints into structs.

## Status (2026-11-18)

All 36 batches written and verified (1051 rows): run 983, test 54, bootstrap-run 14, none 0; 12 rows use .lphc (host.native main()).

Audits done 2026-11-18: toolchain-talk sweep = 0 rows; closure-captured-parameter vs top-level-name audit fixed 8 rows (params renamed *Ref); chars()+length() toy hashes replaced with byteAt (4 rows); no list == comparisons remain. All 36 verify.json ok.

## Toolchain bugs

1. Self-hosted `loup run`: `await group { x = spawn f(); }` -> "cannot assign 'Task[int]' to 'int'" (bootstrap OK).
2. Self-hosted `loup run`: `Thread.hardwareConcurrency()` returns 1 and threads run eagerly at spawn site (documented for Linux; also seen on macOS).
3. Async generators eager under self-hosted run (bootstrap lazy).
4. Async exceptions surface at the call, not the await (eager bodies).
5. `int(...)` called directly inside Thread.spawnWith closure -> 'value is not callable'.
6. Exception from async gen not catchable around for await under bootstrap-run.
7. `for ((k, v) in dict)` -> IndexError "string index 1 out of range".

## Embedded/firmware rework (2026-11-18)
- `sweep_embedded.py` listed 111 rows. Result: 92 rows use a `@mode(portable)` library (`@@@LIB_NAME` + `@@@LIB`) with
  a host.scripted/host.native harness or `*_test` file; 17 rows are `@@@HOST_SIDE` (embedded-Linux gateways/hubs/
  companion computers, build/OTA servers, a flashing station), with the instruction saying so. No freestanding rows.
  Two `---`-context rows were re-storied away from firmware (bb4074cc media-server allocator, 2e844a6f map-tile server).
- Pattern: device logic (validation, state machines, encoders, ring buffers, arithmetic) in the lib as structs/enums/pure
  functions returning `Option`/`Result`/fault enums; the harness keeps threads, atomics, locks, async, strings, lists.
- Portable-lib facts that worked: `pub const` / `pub let` constants; structs with `pub let` fields and value-returning
  methods; enums with payloads; `fn(int): int` function values for reading lists (`at(i)`); `unique class` with
  `buffer[int, N]` + `modifier` methods (harness calls them inside `safe { }`; var fields need initialisers, e.g.
  `var head: int = 0;`); a struct with `var` buffer fields and `var next = this; next.cells[i] = v; return next;`;
  `string.byteLength()` / `byteAt(i)`; tuple-free `Option` equality works in harness (`x == Some(E.A)`).
- Toolchain gaps hit (avoid, don't mention): string `==` in a portable module is rejected as an allocating string
  operation (use ints/enums); a `synchronized class` may not hold a `unique class` field (E_UNIQUE_FIELD_IN_COPYABLE) and a
  `unique class` cannot be declared in host.scripted (use a struct value in the synchronized class instead);
  `safe { expr }` is statement-only (assign inside it).
- Also fixed toolchain talk the sweep missed: b0011 002581d6 ("until `sync` channels ship"), b0006 36f67ec4 (same).
- Hash-fix rows (b0002 e1cb683c, b0005 6cd1e6a9, b0006 1a4f01c7, b0034 573e745c): explanations checked against the new
  output; none states a hash value, and the counts/outcomes they describe match.

## Audit (lc-unsafe, 2026-11-19): toolchain gaps found
- `list.enumerate()` (spec §1-6.8 `for ((i, x) in xs.enumerate())`) -> "type 'list[string]' has no method 'enumerate'". Keep index loops.
- Non-modifier read of a `var` field in a `synchronized class` -> E_MODIFIER_REQUIRED, but §3-2.4.13 allows it
  ("Non-modifier methods. Do not acquire the lock ... Callable from any context"). Repro:
  `synchronized class C implements Sendable { var n: int = 0; pub func get(): int { return this.n; } }`.
- Async generators run eagerly on the self-hosted `loup run`: a generator that yields the same mutable list each step
  (buffer reuse) shows only the last frame to the consumer. Rows whose point is generator laziness must be
  `bootstrap-run` (b0005 7b301578).
- `ScriptWorker[M].spawn(path)` / `from concurrent import (...)` (spec §2-1.10.2) -> "unresolved import 'concurrent'" /
  "undefined identifier ScriptWorker". The toolchain binds `spawnWorker(path)` instead. Rows keep spawnWorker but must
  not attribute that name to §2-1.10.2.
- Inside a worker script started with `spawnWorker`, `from system.json import (stringify)` resolves but the call fails
  at run time ("unsupported intrinsic or unknown function 'stringify'"); the host can use it. Worker rows build JSON by
  hand (b0009/142c5485).
- `attempt` is reserved (parse error "expression: 'else'" far from the use site); rename such locals.
- `Actor[M]` / `Actor.spawn` (spec §2-1.6) -> "undefined identifier `Actor`". Actor-style rows keep a synchronized
  inbox class (b0010/17a3516e); the topic no longer says "Actor[M] planned".
- Method modifier order: `pub modifier async func f(): Task[T]` parses and runs; `pub async modifier func` is a parse
  error (E1001 "expected identifier, found 'async'"). The spec does not state the order; rows use `modifier async`
  (b0032 dadf7bbf).
