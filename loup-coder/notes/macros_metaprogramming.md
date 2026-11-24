# macros_metaprogramming notes (loup-coder)

Scratch: /private/tmp/claude-501/-Users-myron-ccai-repos-components-loup/fe58d1a5-4279-4bce-b125-5924ca351eb7/scratchpad/macros_metaprogramming/
Run tests with PATH=<repo>/target/loup-units:$PATH (loup test needs loup-test on PATH).

## Verified syntax (self-hosted `loup run`)

- `macro name(a, b) { quote { ${a} + ${b} } }` — expression body = one expr, no `;`. Invoke `name!(x, y)`.
- Statement-list body: `quote { let t = ${a}; println(t); }` — invoke only as a statement `name!(..);`.
  In expression position it is E_MACRO_SPLICE_CATEGORY ("expands to statements ...").
- `if`/`match` as whole expression body must be parenthesised: `quote { (if (${a} > ${b}) { ${a} } else { ${b} }) }`.
- Multi-statement value: wrap in IIFE `quote { (func(): int { ...; return r; })() }`.
- Type splices: `let z: ${T} = ...`, `list[${T}]`; any type is a valid arg (`fn(int): int`, `int?`, `dict[string, list[int]]`).
- Statement splice `${stmt};`; name splices: `let ${n} = ..`, `for (${x} in ..)`, `func ${f}(..)`, `struct ${S} {..}`, `class ${C}`, `enum ${E}`.
  Field / parameter / member names CANNOT be spliced (syntax error "expected identifier, found token").
- Whole declaration splice: `macro declare(d) { quote { ${d}; } }` with `declare!(func nine(): int { return 9; });`.
- Splices inside i-strings work: `println(i"{$ ${label} $} = {$ result $}");`.
- Hygiene: quote bindings renamed `__m<N>_name`; using a caller local by free name → E_MACRO_TYPE_ERROR
  ("`secret` would refer to the caller's local ... pass it as an argument"). Module-level names (e.g. a `var routes` list,
  helper funcs) declared in the macro's home module ARE visible.
- Spliced arg evaluated once per splice (double evaluation pitfall: `square!(next())` calls next twice).
- Errors (exact texts): E_MACRO_ARITY "macro `add2` takes 2 arguments but 1 was supplied";
  E_MACRO_RECURSIVE "macro `forever` invokes itself — recursive macros are prohibited (§1-17)";
  E_MACRO_SPLICE_CATEGORY "argument 1 of `zero_as!` (`1 + 2`) is not a type, which its splice `${T}` requires";
  E_MACRO_TYPE_ERROR "in the expansion of `int_var!`: cannot assign 'string' to binding 'n' of type 'int'".
- Macros may call other macros (non-recursive), may be used inside const func, may call const funcs.
- Top-level statement macro can declare a func AND push to a module `var` list (registration pattern) — works.
- No repetition / variadic / multiple arms / default params (spec §1-17). Pass a list literal instead.
- `const func fib(n: int): int`, `const F = fib(10);`, `if const (DEBUG) {..} else {..}` work.
- Annotations: `@concurrent` on async func accepted. `@total` accepted. `@deprecated("..")` accepted silently
  by self-hosted (no warning); bootstrap prints "warning: Unknown annotation '@deprecated'".
  User-defined decorator `@logged func f` → bootstrap warns Unknown annotation, self-hosted silent; NO wrapping happens.
  `@tagged(...)`/`@polymorphic`/`@sealed` are reserved → E_ANNOTATION_TARGET on funcs.
- `@overflowWrapping`: self-hosted IGNORES it (NumericOverflowError) — bootstrap honors. `wrapping uint8` type: self-hosted
  "undefined type 'wrapping'". Avoid.
- Struct: auto named-arg ctor `P(x = 1, y = 2)`, structural `==`, prints `P(x: 1, y: 2)`; methods inside struct
  (`func plus(o: Money): Money`), `static func zero()`. Enums: no methods (use free funcs); `Rgb(1, 2, 3)` prints so.
- Class: `pub var n` + `pub modifier func bump()` and calls inside `safe { }`; `new(..) { this.x = x; }`.
- Interface default methods work: `interface D { func name(): string; func describe(): string { ... this.name() ... } }`,
  `class Dog implements D`.
- Generics `func largest[T: Comparable[T]](xs: list[T]): T`.
- lists: map/filter with typed lambdas, `sort(cmp)` needs comparator, `clone()`, `push`, ranges `0..3`.
- `async func f(): Task[T]`, top-level `await`, `await group { a = spawn f(); }` (targets `var`), `spawnBlocking(func() => ..)`,
  `Thread.spawnWith(func() => ..)` + `ThreadHandle[int]` + `join()`.
- `@mode(host.native)` .lphc with `func main(): void` runs under `loup run` (use `@@@EXT lphc`).
- loup test: `from debug.assert import (expect, expectEq, expectThrows)`; ALL take a trailing context string:
  `expect(cond, msg)`, `expectEq(actual, expected, ctx)`, `expectThrows(fn, ctx)`.
- Template fences ```(text):(none) ... ``` with `{% for (f in xs) %}..{% end %}`, `.render({})` work in self-hosted.
- JSON: `system.json` `stringify(dict/list)`, `parse(s): Result[Any, string]`. stringify(struct) FAILS.

## Not available (don't use)
- `implements Serializable` / auto-derivation (Vol 4 §4-1.4): "undefined type 'Serializable'". `@interchange` pack/unpack: only diagnostics.
- `core.reflect`, `typeof`, `runtime.compile`: planned only. Use `is`, `as?`, `match` type patterns on Any.
- Interpolation filters (`| upper`, `| join`) FAIL under self-hosted `loup run` ("undefined identifier `upper`") but work in
  bootstrap-run. Avoid or use bootstrap-run.
- struct as dict key / set element: KeyError (lookup by identity). Avoid.
- `set()` constructor undefined; `var s: set[T] = {};`.

## More verified facts (batch 1)
- Output format needs `@@@LOUP_TOPIC <noun phrase>` after `@@@ROW`. Use FULL source_ids from the batch json.
- `await group { x = spawn f(); }` with assignment FAILS in self-hosted ("cannot assign 'Task[int]' to 'int'") although the
  book shows it. Use: `let t1 = f(); let t2 = g(); let a = await t1; let b = await t2;` or a `list[Task[int]]` then await each.
- Escapes inside i-strings (`\"`, `\t`, `\n`) are NOT processed by self-hosted (printed literally); plain strings are fine.
  Use single quotes inside i-strings or build with `+`.
- Reserved words can't be field/param names: `reads`, `from`, `func`, `edits`, `takes`... (E1001 "is a reserved word").
- `layers[i](x)` parses `[i]` as type args → "undefined type 'i'". Bind `let f = layers[i]; f(x)`.
- `@repr(C)` struct + `as uint8/uint16` casts work in .lphc under `loup run`.
- Closures capture and mutate a `var dict` (memo cache) fine. Module-level `var` mutated from functions fine.
- try/catch: `catch (ValueError as e)`, `throw ValueError("..")`, `e.message`. Rethrow `throw e;` OK.
- Thread.spawnWith closure capturing loop var / slice OK; `ThreadHandle[list[string]]` OK.

## Toolchain bugs found
5. `await group` result assignment broken in self-hosted (book Listing 13-4 fails).
6. Self-hosted i-strings don't process backslash escapes.
1. Self-hosted `loup run` ignores `@overflowWrapping` (bootstrap honors it); `wrapping T` type undefined in self-hosted.
2. Interpolation filters undefined in self-hosted `loup run` (bootstrap OK).
3. Struct values as dict keys / set members: lookup fails (KeyError) on both runners.
4. `@deprecated` emits no warning (self-hosted) / "Unknown annotation" (bootstrap), despite §1-8.8.

## Topic mapping (Rust → Loup)
| Rust topic | Loup counterpart |
|---|---|
| Declarative macros (macro_rules!) | `macro` + `quote {}` + `${p}` splices (§1-17); one fixed positional signature, no repetition/arms; hygiene |
| Function-like macros | `name!(args)` expression-body macros (vs functions / generics / closures); token-tree args, category checks |
| Procedural macros | No compile-time code that manipulates token streams. Closest: declaration-generating macros (name splices for func/struct/class/enum), `const func` compile-time computation, template fences generating source text at run time |
| Attribute macros | Annotations (§1-8.8): language-defined ones with compiler semantics (`@mode`, `@total`, `@concurrent`, ...). User decorators (§1-7.6) are specified but not applied by the toolchain; wrapping done today via higher-order functions or declaration macros (`route!(path, name, handler)`) |
| Derive macros | What Loup derives automatically: struct named ctor, structural `==`, rendering in println/i-strings/repr; interface default methods as derive-like mixins; macros emitting structs/helpers. `implements Serializable` auto-derivation is specified (§4-1.4) but not yet in the toolchain |

## Domains / frames used (keep varied)
(per batch, appended)

### b0001 (done): Attribute macros best_practices/compare/explain_concept. Domains: storefront gateway, log shipper,
nightly batch runner, exchange rates, packet inspection, invoices, disk scheduler, device driver regs, sensor, pricing tax,
weather buoy frames, telemetry box, chat server, billing env, config library, CLI subcommands, thumbnail middleware,
REST routes, chess engine, rate limiter, checksum threads, matrix reducer, login debug, network appliance @repr,
shipment validation, event sourcing projections, payment webhooks, inventory strict mode, geometry lib, data pipeline.

## Parallel work plan
Forks: A b0002-b0008, B b0009-b0015, C b0016-b0022, D b0023-b0030. Each fork appends its own "### bNNNN" lines here
(append only, with `>>`-style edits; never rewrite other sections). Scratch subdir per fork: scratch/<fork letter>/.
Helper: scratch/fix.py bNNNN topics.json (fixes 8-char-prefix ids, inserts LOUP_TOPIC) — better: write full ids + topics directly.
- [fork A] const evaluator (self-hosted) rejects PARENTHESISED expressions inside a `const func` body
  (`return (a - b) * 2;` → E_CONST_NOT_EVALUABLE). Bind sub-expressions with `let` instead. `/`, `//`, `%` OK.
- [fork A] A class instance passed as a plain parameter is a `reads` borrow: calling a `modifier` method on it is
  E_READS_MUTATION. Use module-level state or `edits`.
- [fork A] Under heavy machine load (all forks running) trivial `loup run` takes ~40s → checker TIMEOUTs; just rerun.
- [fork A] `@overflowWrapping` in .lphc works with `@@@CHECK bootstrap-run` (self-hosted ignores it).

### Fork B facts (b0009-b0015)
- Closures that ASSIGN a module var need `global name;` as first statement (E_GLOBAL_MISSING); named funcs don't.
- Params are read-only borrows: `xs.push()` on a param is E_READS_MUTATION (needs `edits`). Mutate locals/module vars instead.
- `expectEq(listA, listB, ctx)` FAILS for equal lists ("expected [..], got [..]") — compare `.join(",")` or lengths. (bug)
- Struct copy bug: inside a function/closure `var r = globalStruct; r.x = 7;` mutates the global (aliasing) on both runners.
- Struct fields mutable only if declared `var x: int`; default values `note: string = "none"` work; list.contains(struct) structural.
- `const` cannot hold a list built by const func (E_CONST_NOT_EVALUABLE); use module `let`.
- `catch (${T} as e)` type splice in catch works; `await` inside a spliced ARGUMENT is fine (in async caller).
- `atomic { ${stmt}; }` in quote OK; `bnot` is bitwise NOT; `& | ^ << >>` work.
- Under heavy machine load the checker's 30 s timeout fails trivial programs; prerun scratch B/prerun.py, re-check later.
### b0009: deploy script, profile API JSON, data logger lphc, image-resize CLI, PWM, order intake, seat booking, podcast
pipeline, file hasher, units lib, webhooks, Monte Carlo, permissions CLI, easing lib, inventory export, crawler, SMTP retry,
audio ring lphc, compression consts, serial XOR, irrigation pins, config parse, tax, RSS feed, vibration RMS, greenhouse,
conn pool, I2C status, tile renderer, metrics lines.
### b0010: ETL stages, k-mers, bytecode VM, log scan debug, survey JSON, link checker, DB tx finally, gradebook CSV,
HTTP status rules, word counts merge, battery monitor, ADC hygiene, token bucket, exit codes, CLI table, money lib, prefix
sum, histogram, LED matrix, progress bar safe, packet parser lphc, log compaction Sendable, particles, bootloader status,
cart atomic, matrix row swap, game components, session tokens, numerics assert_close, editor bounded undo.
### b0011: news API envelope, stats lib, backup CLI flags, CORS headers, feature flags get_or, moving average, slab allocator,
rollout flags, varint, syscall errno, build targets, log-level choice, UART bitfields, disk usage, RLE bitmap, smart meter TLV,
signup form, supplier quotes, geolocation Option, onboarding workflow, mat-vec threads, digest sharding, CRC table, DMA
alignment, tests: thermostat, bit flags, adler threads, release steps; CRC-8 lphc, billing per-unit.
- [fork A] Closures that REASSIGN a captured local need `nonlocal x;` (one name per statement) at the top of the closure
  body (E_GLOBAL_MISSING); mutating a captured dict/list element does not. Module vars: `global x;`?? (msg says so).
- [fork A] bitwise NOT is `bnot x` (not `~`). `&`, `|`, `<<`, `>>` fine. Char code: `char.fromString(ch).unwrap().toInt()`.
- [fork A] `del` is reserved too. `max` as a parameter name breaks comparisons inside closures (compareTo incomparable) — avoid.
- [fork A] const evaluator can't run method calls (`list.push`) → build const tables as literals of const-func calls.
- [fork A] dict `==` is not structural (false for equal dicts). Printing an `Err` Result throws RenderError; match first.
- [fork A] Machine load: the checker times out (30s) on every program when ~10 categories run at once. Pre-verify with
  scratch/A/pre.py (600s timeout) and rerun the checker when load is lower.
### b0002 (fork A): block-device emulator, ticket booking, ELF headers, podcast feeds, archive CLI, 64KB budget, backup lock,
recipe CSV, varint decoder, log grep, log compression, inventory reconciliation, drone tasks, date library, PWM, photo
resizing, UART baud, bookmark CLI, metrics library, deleteUser review, ticket API, pharmacy dosage, search ranker, gamma table,
CRC firmware, order fulfilment, greenhouse, parking billing, RFID reader, video streaming API.
### b0003 (fork A): SMS breaker, shipping manifest, interval library, audio ring buffer, ad bidding, smart meter, A/B experiments,
banking audit JSON, static-site CLI, duplicate-photo finder, GPIO bits, ETL context, link checker, fd table, CAN logger, socket rc,
genomics wrapper, hospital roles, word frequency, schema migration, markdown plugins, checksum library, file-sync dry run,
analytics counters, vibration stats, router INI template, IPC frames, tax macro hygiene, S-expression enum, fleet CSV.
- [fork A] `attempt` is a reserved word (can't name a param/binding). `await` inside an i-string interpolation: avoid (bind first). Calling an async func runs it eagerly: a throw happens at the CALL, so put the call itself inside try.
- [fork A] list `==` (and expectEq on lists) compares identity, not contents → compare `xs.join(",")`. `gen` is reserved. `d.get(k) ?? default` works on dicts.
- [fork A] also reserved: `unique`, `consume`, `spawn` (as function name it misparses).
- [fork A] A list param that the callee mutates must be declared `edits xs: list[int]` and passed `f(edits: buf)`
  (E_READS_MUTATION otherwise). IIFE `(func() { ... })()` without a return type yields `Any` — always annotate
  `func(): ${T}` (pass T as a macro arg when generic). `continue`/`return` inside a quote act on the caller's loop/function.
  `const ${NAME} = ...` name splice works. `atomic { ${stmt}; }` in a macro works. e.stackTrace frames point at invocation line.
### b0004 (fork A): package-manager aliases, build-phase timing, weather async retries, router histogram, image-converter flags,
stock poller pitfalls, price aggregator, webhook registry pitfalls, geo-tile wrappers, workflow-engine pitfalls, profiling Sendable,
firmware FlashLease (lphc unique/takes), hygiene buf, reverse-proxy @total, signup @concurrent, job-queue safe{}, disk-cache
snapshots, sensor-hub uint8 overflow (lphc), ledger @must_resolve (lphc), polygon areas, session dump hygiene, currency par_map,
tile compressor logs, geocoding cache, thumbnail tasks, print spool with/Closeable, CSV import waves, transcoding workers,
vending FSM, payment contract wrapper.
### b0005 (fork A): page-frame arenas, OAuth async trace, native event queue, DHCP TLV, teaching-OS syscalls, packet filter chain,
IPv4 @total, bulk user import, game entity handles, log CLI buffering, API gateway signatures, weather CSV shards, linear algebra
tracing, newsletter windows, bus devices type splice, metrics JSON threads, RAID scrub, leaderboard interface, particle axpy,
HTTP client RetryPolicy, message-bus sequences, texture refcounts; tests: scheduler, trace transparency, release pipeline,
retry, bitfield, mmap rc, csv_fn; pub macro units-of-measure.
### b0006 (fork A): ADC halves, feature flags get, DMA descriptors (lphc), duration parser, ray tracer onThread, HTTP parser
debug_only, set-top-box sinks, primes, stale pricing, election tallies, LRU sessions, doc ingestion pipeline, order summaries,
DNS join_all, request ids, game frame arena, photo-tag hooks, invoice guarded, bookshop map-reduce, time-series extremes,
route params, dashboard fan-out, hash capacity mask, log archive Pool, leaderboard merge sort, TTL rate store, subtitles 2-stage,
geocoding errors, money pub macros, telemetry async macros.
### b0007 (fork A): geometry scaled!, fleet monitor folds, feed importer continue, API error enum status, UART reg consts,
gateway hit counters, event JSON, image filter pipe2/3, invoice within!, LCD init sequence, TCP header in_range, WAL u32 writer,
fuel gauge sat_add, DSP lane4, chat framing, mortgage show!, MCU critical sections; compare rows: checksum CLI par_map,
admin API key, compression chunk, notes CLI commands, age validation, handler generation vs template, thermostat debug;
explain: bit!/field_mask!, render farm, static headers, upload retries hygiene, billing stack trace, log anonymizer threads.
### b0008 (fork A): packet zeroed!, token-tree split_sum!, PO require!, LED DSL, switch enums, downloader pct!, precedence
double!, typed_buffer!, signup ensure!, soil-moisture frames, ByteSpan/LineSpan, backup human_size!, deploy step!, Monte Carlo,
boot_stage! decl splice, monitoring metric!, cluster blocking!, log parallel_each!, decoder with_scratch!, git inspect!,
webhook json_or_400!, rate limits const, page-table zero-cost, ticket atomically!, address validator!, calibration hygiene,
directory depth threads, weather-station pins, heart-rate put_u8!, expense TSV.
- More reserved words hit: `attempt`, `requires`, `pub` (as identifiers). `{...}` dict literal directly as a match-arm
  value parses as a block — call a helper returning the dict. A bare `{ ... }` block is not a valid statement ARGUMENT.
- `const X = macro!(..)` where the expansion is an `if` expression → E_CONST_NOT_EVALUABLE; emit a `const func` call instead.
- `global x;` must be the first statement of the closure body (also inside IIFE closures in quotes).
- Avoid the opening "Show an example of" (heavily used category-wide) and "How do you <verb>" repeats.
### b0012: weather widget refresh, deploy settings, push batches, Q8.8 audio lphc, leaderboard swap, image histogram+edges,
blog memo_fn, parallel sum ranges, address formatting, transcoding pool const, decoder alloc tracking, HTTP exception map,
settings migrations, rocket launch phases, travel booking timeline, cache-aside fast_path, file converter typed catch,
header limits, spawn_collect, plugin API versions, firmware hexdump, CSV column check; derive: heart-rate structs,
derive_order comparators, charge dedup, Coord review, package listing interface, CAN messages, prefs toDict, payment confirm.
### b0013: CI job states, robot-arm enum, thermostat config compare, geometry summary 3 ways, percentile struct vs class threads,
audit-log Serializable/toDict/repr, LogConfig defaults, event enum vs interface, order status RenderError, Comparable generics,
calibration class vs struct, @repr DMA lphc; explain: shard summaries, git-like help text, billing derive_sum, account
publicView (@skip/@alias), elevator door enum, routing table lphc, UserId newtype, config snapshot threads, calibration
defaults, Option/Result rendering, dose_record macro, sensor peak generic, HttpResponse default, two_state enum macro,
warehouse plan snapshot, expression parser AST print, export formats csv/kv, DNS resolver debug.
### b0014: checkout rules, GPS fixes, parking bay Option, todo CLI prio, theme colors, text Span, flash pages repr, pricing
refactor equivalence, A/B variants, notification channels, inventory adjustments, Fraction, search query defaults, KYC findings,
server stats struct vs tuple, leaderboard JSON, Email wrapper, driver selfTest, power modes, telemetry dict->struct, price ticks,
CSV ImportError, UART regs lphc, sample_type macro, sensor registry macro, gateway errors retry, HR validate, Modbus regs, Page[T],
session LRU.
### b0015: tile metadata defaults, dotfile manager, API key logging, middleware trace, boot stages lphc, syscall enum codes,
file dedup key, video presets, sync options struct, port forwards, TCP states, Bounded[T], particle pool, OrderV1/V2, drone
fusion, sensor pitfalls (struct dict key), stringify pitfall, float/None pitfalls, cart snapshot JSON, FileId/SocketId,
download progress values, plugin Context immutability, Option profile, graph debug, CSV schema bounds, Polygon immutability,
.env writer, image resize Result, button debounce lphc, exchange-rate cache.
- Negative integer literal patterns in match arms (e.g. -999 =>) are a parse error (E1011); use if-chains.
- [fork A] Opening-share check: 'Show an example of' hit 21 uses (limit 13 at ~330 rows); reworded b0004/b0005 openings. Avoid 'Show an example', 'Write a snippet for', 'How do you design' as openings from now on.
### Fork D facts (b0023-b0030)
- `Mutex(0)` unknown in self-hosted interpreter ("unsupported intrinsic or unknown function 'Mutex'") — use per-thread tallies + join.
- Dict literal as a quote expression body (`quote { {"k": v} }`) is a parse error; delegate to a builder function.
- `await` spliced into an IIFE-based macro lands in a non-async lambda → E_AWAIT_NOT_ASYNC; await first, then pass the value.
- Closure capturing destructured 4-tuple loop vars then comparing them → "compareTo on incomparable values"; use a struct.
- `async func test_*(): Task[void]` works under loup test (awaited by the runner).
### b0023: VOD Content-Range threads, Modbus bit_set async, search limit tests, CSV export async tests, Q8 charger tests,
soil probe readOr tests, WebSocket budget tests, map tile_key refactor tests, with_elapsed fake clock, audio ring tests,
5xx count_if threads, imgpack step chain, travel quotes async tests, packed dates, print server chunks, pricing pct refactor,
greenhouse I2C retry, crawler tagged await, rename CLI exit codes, geocoding JSON, ARM decoder fields, units check!, FAT dbg!,
stock fan_out, UART divisors const, fulfilment peek trace, backup CLI flag!, payroll to_result, log scoring threads, swap hygiene.
- [fork C] Nested if-EXPRESSION inside an else block (`let x = if (a) { 0 } else { if (b) { 1 } else { v } };`) yields
  none / prints nothing in self-hosted (bug). Use statement ifs with early returns. `local` is reserved too.
- [fork C] `async func test_*(): Task[void]` works under `loup test` (awaited, failures reported). Generic structs
  `struct Pair[A, B]` work (inferred ctor). Payload enums compare structurally; `list.contains(enumValue)` works.
- [fork C] Parallel runs of `loup run` sometimes fail with IoError on '.loup-pkg-scan...' temp file (race) — just rerun.
### b0016 (fork C): ticket seat ids async, image-optimizer opts defaults, PO stringify review, budget CSV interface, support ticket
Comparable, ledger Money, rollout enum, vendor offers dedupe, gateway route key, market-data @repr lphc, storage checksum mixin
threads, CRM id_type! macro, load-tester Stats threads, notification Notice interface, quoting config threads, upload validators,
PWM snapshot lphc, greenhouse Phase FSM, git Commit nested print, geometry farthest threads, envelope! macro, booking UpstreamError,
prefs toDict/fromDict, webhook Subscription Option, fulfilment withStatus, label printer const, endpoint Result parse, triage
Patient sort, uptime probes JSON, GPS fix packing lphc.
### b0017 (fork C): DAQ stuck sensor threads, login dedupe set key, Length class->struct, tests: migration report, upload
validators, SemVer, histogram threads, async geocode, CacheConfig defaults, CLI Command enum; vibration ring lphc, Fd newtype
Result, HTTP wire text, access review Permission enum, upload state debug async, notes CLI Cmd, firmware step table, profile
nested JSON, Range[T], telemetry line protocol, codec settings, calibration! threads, release Action plan, order dict->struct,
log Span tokens, ping Rtt threads, Tagged[T], Percent clamp, payroll CSV threads, disk-usage parallel lists.
- [fork D] BUG: self-hosted `loup run` of a .lphc whose module scope contains a DECLARATION macro invocation
  (`mk!(seven);`) exits 0 without running main() (no output). Bootstrap runs it. Use @@@CHECK bootstrap-run for such lphc rows,
  or use only expression macros inside main in lphc.
- [fork D] two `{% for %}` loops in ONE template fence → E_REDECLARED `__iter`; one loop per fence (split into functions).
- [fork D] struct cannot hold an `Any` field (E_STRUCT_CLASS_FIELD) — use a class.
- [fork D] `await spawnBlocking(func() => f(x))` inside an async func declared by a macro → E_AWAIT_IN_BLOCKING; use Thread.spawnWith+join.
- [fork D] more reserved words: `sealed`, `consume` (as binding/function names).
### b0024: logfmt, sort debug, kib/mib consts, percentile idx, depot argmin, proxy error pages, template struct codegen, parity
const table, intake validators, ranged newtypes, batch encoders, genomics par_map, syscall consts, session shards, dotfile dumpers,
pump FSM, thumbnail waves, pool configs, ticket wrappers, endpoint wrapper codegen, feature flag E_REDECLARED, queue class vs generic;
compare: PWM const, log parse 3 ways, driver err table, scraper threads, metering Tagged[T], audit decorator, capacity, scaffold CLI.
### b0025: ETL stages compare, signup validators, image CLI table, sensor bands, metric counters, GPIO pin_op, uptime template,
syscall_entry decl splice, flash checksum hygiene, indexing stackTrace, shop async fetchers, current limiter E_MACRO_TYPE_ERROR, sine
const table, log search enum, sensor readers, board LED if const, bank transfers threads, handlers vs runtime.compile, request-id pub
macro, reducer cost, notifier async, deploy_step diagnostics, motor faults recursion, todo splice tour, env locks free names, SVG
Exportable, option validators types, pagination phases, offload refactor, telemetry packers lphc.
### b0026: CDN lanes, weather tasks, currency fallback, telemetry wire_fn, CAN decoders, forum endpoints, audit records vs dicts,
both! fork-join, tenant quotas, units converter traces, permission flags, gamma consts, file hashing, PageViews class, ring ops edits,
retrying wrappers, DMA dumps lphc, route ids match, report jobs, header parsers equivalence, SSG plugins, manifests template, log
chunk consts, package CLI aliases, claim rules, smart lock debug, circuit breakers, C binding generator, TTL config consts, mixer lphc.
### b0027: REST resources, column aggregates, payment providers pub macro, media ingest steps, fan_out_fn, e-bike profiling, async
adapters, thermistor table, inbox handlers, month predicates, header validators precompute, inode accessors, chat feature manifest,
drone boot, particle threads, payment endpoint errors, backup threaded wrappers, webhook consumer, SSG subcommands, GraphQL middleware,
settings JSON export, coupon validators, notification drainers; pitfalls: CLI 4 pitfalls, archive code bloat, compaction threads,
rotation errors, async email await, pin-map expectations; relationship: ADC clamp edits.
### b0018 (fork C): search fan-out Outcome enum, cache key override, thumbnail tiles threads, kiosk Option lookup, par2! review,
min3!, async step! labels, money! pub macro, kib!/blocks!, both! liveness/dominators, parMap generic vs macro, dbg! wc, retry!
deploy, approx_eq! physics, bail_if! booking, with_scratch! blur, adc12!/to_mv! lphc, bit!/has! perms, reg_write! motor,
debug_item! feed reader, ok_json!/not_found!, try_or! inventory, arg_int! resize CLI, clamp_log! review, at!/put! tile map,
GPIO set_pin!; compare: checked_div 3 ways, header! vs fence vs fn, pipe3! vs pipe vs compose, show! vs fn vs println.
### b0019 (fork C): baud divisor 3 ways, popcnt8 lphc, require! vs Result vs throw, bswap decl/inline/hand, dupfind hashing
(spawnBlocking eager!), driver family macro vs interface; explain: discounted! stackTrace, token-tree audit!, sq!/dist2!/within!,
checksum! arity, per_shard! lambdas, decode_status! Result, cell! all categories, swap_if_greater! hygiene, typed_list! type
splices, log_cmd!/exit_code!, field! hexdump, percent_of -> fn, cache_or_fetch! await arg, double! precedence, critical!
atomic parking, sq in const func, flag!/option! name splices, status_text! decls, tlv! soil sensor, spread! splice-count threads,
trace! free names, zz_enc!/zz_dec!, handle! catch-type splice, jstr!/jfield! vs stringify.
### b0020 (fork C): check_rc! backup daemon, limit! consts, access! log, collect! await arg, expect_bits! SPI lphc, feature!
consts, unroll4!; goals: chunk_bounds! threads, or_return! avatar, debug_assert! matching engine, fan_in! report, stage!
packet pipeline, metric! counters, mem_trace! RLE, safe_html! comments, hexline! request bytes, put_le16/32! flight log, rule!
deploy config, kv! status threads, probe! hygiene pricing, log_code! pump ring, checkpoint! signup, chain3! slug, column!
categories, ensure! dates stackTrace, mime! match, in_range! soil lphc, check_arg! imgtool, read_or! control loop, log_at! levels.
- [fork C] `spawnBlocking(closure)` runs the closure eagerly at the call: an exception escapes at the spawnBlocking CALL, not at await.
- [fork C] `e.stackTrace[0].function` / `.line` work (point to the macro invocation's function/line).
- [fork D] `defer { }` inside a function declared by a macro quote → self-hosted "unsupported instruction pushdefer (defer out of
  scope)"; use try/finally.
- [fork D] `for (i in 0..n)` inside a const func → E_CONST_NOT_EVALUABLE; use a while loop.
- [fork D] `takes` parameter needs `f(takes: x)` at the call site (E_VERB_REQUIRED).
### b0028: meter sessions finally, upload debug hygiene, UDP accessors IndexError, tenant caches, Frame takes lphc (bootstrap-run),
image variants async, aligned buffers; ledger guards, leaderboard compact, form registry, shipping LabelError, invoice row cost,
robot summaries, upload limits const, air-quality retry, onboarding steps, dependency budgets, binary index header, JSON endpoints,
block shift consts, sampling wrappers, keyword counters, human sizes, search normalisation, vibration stats, weather async refactor,
event versions, feature toggles, TSV escaping, background wrapper tests.
- [fork D] `x = if (c) { a } else { b };` inside a const func → E_CONST_NOT_EVALUABLE; use an if statement.
### b0029: register bitfield tests, release flow tests, phone wrapper tests, IBAN table tests, CLI exit-code tests, seismograph
filter tests, image plugin tests, CRC-4 const tests; CRM typed IDs, radio field_of refactor, stats accumulators, RPC frame checks,
strain gauges threads, bookstore map-reduce, proc status format, config schema, pricing fast paths, health checks, storage async
clients, elevator trace ring, vending events, analytics batcher, cleanup dry-run, profile redaction, order lines threads, scoped
resources finally, flight recorder lphc put16/put32, metro zones, polygon wrappers, news prefetcher.
### b0030: hotel booking async validators, factorial/pow2 lookup tables threads.
### b0021 (fork C): get_or! wearable, with_conn! try/finally, compare! if const fast path, fletcher_step! lphc, timed! routes,
reject_if_large!, need! webhook payloads, attempt_step! onboarding, here! via ValueError("").stackTrace, show_value! hygiene
review, dump! preview, pool_take!/pool_give!, sat_inc!, for_each_window!, field_get!/field_set! lphc, awaitAll[T] (no await in
quote); pitfalls: FIFO double read, pub helper for pub macro, gated side effects, continue_if!/return_if!, on_worker! threads,
block args, field-name splice/recursion; relationship: Sendable capture, bounds checks, safe{} modifier, edits verb, background!,
hygiene temporaries, mix_pass! buffers.
### b0022 (fork C): lookup_or! Option chain, live_session!, span! nested trace, add_task!, lerp!, setting!/int_setting!,
fill_if_empty! price sources, spawn_range!, check! PASS/FAIL, worker! scan CLI, with_context! import, par_reduce!, start_both!,
km!/meters!, as_result!, invariant! ledger, flag_alias!, run_all!, query_int!, swap!, count_where!, on_event!, with_tags!,
unless!, pool!, rethrow_as_payment!, repeat_n!, emit! CSV, safe_spawn!, migration!.
- [fork C] try { } finally { } works; catching TimeoutError works; `async func awaitAll[T](ts: list[Task[T]])` generic async OK.
- [fork C] Capturing a class instance in Thread.spawnWith → E_NON_SENDABLE_CAPTURE; modifier call in a macro outside safe{}
  → E_MACRO_TYPE_ERROR wrapping E_SAFE_CONTEXT_REQUIRED. An IIFE closure in a quote that assigns a module var needs `global x;`.

## Cleanup pass (2026-11-18, lead request)
- Rows must not talk about toolchain state ("current toolchain", "self-hosted", "not yet implemented", "planned" ...).
  Workarounds are presented as design choices; user decorators are described per §1-7.6 (function returning a replacement)
  and applied explicitly; no program uses an unknown `@name` annotation. 61 flagged rows rewritten; sweep = 0 rows.
- Known-bugs audit done on all 30 batches: closure-captured params vs top-level names (one row fixed, b0005 961fc38b),
  list `==` (no program compares whole lists), `chars()` (all uses treat elements as 1-char strings).

## Embedded rework (portable lib + harness), in progress
- Helper: scratch/fixes/rowedit.py `port(b, prefix, libname, lib, code, explanation=, instruction=, ext=, check=, topic=)`; scripts e1..eN.py.
- Portable facts: `pub macro` exports work; macro-declared `pub func`/`pub const`/`pub struct` work; `const func`+`if const` OK;
  `var x: S;` default-inits struct with `buffer[T, N]` fields; `unique class` + `modifier` + `safe {}` + `edits` OK;
  `@repr` NOT portable (E_PORTABLE_FEATURE); string `==` NOT portable; `@overflowWrapping` lib works under bootstrap-run.
- Bugs: `defer` inside a macro expansion → "pushdefer (defer out of scope)"; `match (a, b) { (E.X, F.Y) => ...}` tuple-of-enum
  patterns mis-match (first arm always taken) — use nested matches.
- DONE all 30 batches (97 rows): 92 portable lib + harness, 3 freestanding `check none` (b0006 119db9d7, b0014 737c5475 — @repr/MMIO), 1 HOST_SIDE (b0015 2a39df84 gateway JSON upload). Was: b0001-b0019. Const-evaluator paren bug also hits macro-expanded `blocks!(..)` in a portable const (use a func).

- More portable facts: `buffer[Enum, N]` field needs a default (use int codes); `var x = S();` fails for struct with buffer fields (use `var x: S;`); `reads` field name reserved; `pub let NAME = Struct(...)` module constants OK; `pub interface` with default method + `pub unique class implements` OK (no interface-typed values); `atomic {}`/async not portable (keep in harness).

## Audit pass (2026-11-19, auditor lc-tooling)
- Toolchain gap: `xs.enumerate()` (core §1-4 for-loop example `for ((index, item) in items.enumerate())`) -> "type 'list[string]' has no method 'enumerate'". Repro: `for ((i, x) in ["a"].enumerate()) { println(i); }`. Index loops kept.

### Toolchain gap: a `const func` that builds a list (found in b0011 d21f60d5)
Spec §1-6.2 (const-expressions; "Ordinary computation — locals, loops, branches, recursion, collections — is
unrestricted" in a `const func`) allows `const CRC_TABLE = buildTable();` with `const func buildTable():
list[int]` that pushes into a local list. The toolchain refuses it: `E_CONST_NOT_EVALUABLE` ("evaluating it
reached this expression, which the const evaluator does not support"). Rows keep a module-level `let` built
at load time and do not mention the gap.

### Toolchain gap: an unannotated comprehension binding re-bound loses its element type (b0021 a75c1aff)
Spec §1-5.2: `[e for x in r]` has type `list[T]`. Repro: `let xs = [(i * 37) % 100 for i in 0..11]; let ys = xs;
println(ys[0:2]);` fails with "type 'Any' cannot be sliced" (the same happens when a macro binds the argument to
a local). Annotating the first binding (`let xs: list[int] = [...]`) works; rows annotate such bindings.

### Toolchain bug: a block-bodied match arm whose tail is an `if` expression yields an empty value (b0022 00758637)
Repro: `return match o { Some(e) => { let n = 3; if (n > 1) { "yes" } else { "no" } }, None => "x" };` prints
an empty string for `Some`. A tail that is a plain name (`user`) or arithmetic works, and an arm written
directly as `Some(e) => if (...) { ... } else { ... },` works. Rows use the direct-arm form.

### Toolchain gap: splices inside a struct body are accepted (spec forbids them)
§1-17 compiler's rule (name splices): "the body of a `class`, `struct`, `enum` or `interface` holds no splice
position". The toolchain nevertheless expands `macro m(S, T) { quote { struct ${S} { pub v: ${T}; } } }` and
runs it. Rows no longer rely on it (b0008 8b5b4189, b0009 e60eee8d, b0016 a18cafee fixed); a generic struct is
the spec form for a varying field type.

### Toolchain gap: nested parenthesised operator expressions in a `const func` (b0029 eaa1439a)
Repro: `const func f(n: int): int { return ((n << 1) & 15) ^ 3; } const A = f(9);` gives E_CONST_NOT_EVALUABLE.
The same computation with each step bound by `let` evaluates. Spec §1-6.2 puts no such limit on a const func
body. Rows keep let-bound steps and do not mention the limit.
