# Agent hn — host.native rows (notes)

Scratch: /tmp/claude-0/s/641715959579/scratchpad/agents/hn/ ; native build helper: nbuild.sh <file.lphc> (copies to nb/src/main.lphc, `loup-bootstrap build --target native --backend llvm -o app`, runs ./app).

## Verified syntax / behaviour (Stage0 run 1.36.2 unless noted)
- block loop `for (b in data by N) {..} tail (rest) {..}`, `for ((at, b) in xs by 2)`; runs under run AND native build.
- `var buf: buffer[uint8, 8];` local works (no .length() method); `onstack` in host.native = E_ONSTACK_NOT_FREESTANDING.
- `@vectorize` before for/while/C-for runs in .lphc (run + native); in .lpscr: E_VECTORIZE_WRONG_MODE; in host.dual: E_NATIVE_ONLY_IN_DUAL.
- asm: run -> `Uncaught TypeError: unsupported instruction: InlineAsm` (exit 1); native build of rdtsc works. Missing @unsafe -> E_ASM_NOT_UNSAFE; host.dual -> E_ASM_NOT_COMPILED.
- extern native: run -> unsupported instruction CallExternNative; native works (getpid, strlen, malloc/free). In .lpscr: E_EXTERN_NATIVE_WASM.
- Volatile[uint32].at(addr) read/write: native OK over malloc memory; under run `no method 'read' on a value of type 'Volatile'`.
  `volatile` w/o borrow: E_VOLATILE_NOT_BORROW; plain arg to volatile param: E_VOLATILE_CONTRACT_ERASED; host.dual: E_VOLATILE_WRONG_MODE.
- for concurrent: runs under run (incl @strategy(simd)/(threadPool), two-var header); native build REFUSES (E-BUILD-NATIVE "no native backend lowers it yet").
  E_FOR_CONCURRENT_SHARED_MUT (captured var write), E_FOR_CONCURRENT_BREAK_CONTINUE ok. `out[i % 3]` NOT rejected (no index-disjointness check).
  A throw in one iteration: other iterations run, catch (ValueError) catches it.
- unique class, reads/takes/modifier methods, noescape fn, lifetimes, excl borrow (writes reach caller on Stage0 run), buffer locals: run + native OK.
- E_USE_AFTER_MOVE, E_UNIQUE_CLASS_CONSUME, E_BUFFER_INDEX_RANGE, E_STRUCT_CLASS_FIELD, E_MAIN_SIGNATURE, E_TOPLEVEL_CONTROL_AOT, E_MODE_UNKNOWN verified.
- const func: while loops, recursion OK; `for (i in 0..n)` inside const func -> E_CONST_NOT_EVALUABLE; list built by push/+ not evaluable; list literal of const calls OK.
- ARC: strong cycle -> finalize never runs; weak back-pointer -> both finalize (run and native).
- Threads (HN-CON-01, marked S): Thread.spawn / spawnWith / Atomic.new / Mutex.new + withLock RUN under run and native.
- native.atomic compilerFence/hwFence(MemoryOrder.SeqCst): native only (InlineAsm under run).

## Toolchain problems (repros in scratch d/)
- noescape stored into list field: gives plain type mismatch "expected 'fn(int): void', found 'noescape fn(int): void'" not E_NOESCAPE_ESCAPE (d/noesc.lphc).
- returning a non-borrow local from a `borrow[~a]` result is accepted (d/lt.lphc prints "a!").
- `for (i in 0..n)` in const func not evaluable (spec: loops unrestricted).
- for concurrent `c[i % m]` accepted (spec: E_FOR_CONCURRENT_INDEX_NONDISJOINT) (d/fcmod.lphc).

## Status
(items done listed below)
- DONE: mod.txt (HN-MOD-01, HN-MOD-02), syn.txt (HN-SYN-01), typ.txt (HN-TYP-01, -02). All check clean.
- ARGS: `--flag` args get eaten by `loup run` (unknown flag); use `-n` style.
- reject rows: entry must have a valid @mode; to show E_MODE_UNKNOWN put the bad directive in an imported module.
- string->bytes: system.text.toBytes is not lowered natively (E-BUILD-NATIVE loup#1119); use byteAt/byteLength.
- DONE: own.txt (HN-OWN-01..05), err.txt (HN-ERR-01..03). Clean.
- `attempt` on an un-annotated `x.map_err(...)` result: E_ATTEMPT_NOT_RESULT "found '<error>'" (repro d/at.lphc before fix); annotate `let r: Result[int, string] = ...` first.
- weak var in NATIVE build is not zeroed when target freed (d/wk.lphc: run prints "device gone", native prints stale "polling thermo-1").
- native buffer index out of range at run time: no IndexError (d/buf.lphc: run raises IndexError, native prints nothing).
- panic: finally/defer do not run (run + native).
- reserved words hit: `shared`, `attempt`.
- DONE: hw.txt (HN-HW-01..03; 6 `none` rows, all rebuilt natively from the row text via buildnone.py), con.txt (HN-CON-01 [S item, runs!], HN-CON-02).
- HN-CON-01 (St. S) RUNS under run: Thread.spawn/spawnWith/join (exception rethrown at join), Mutex.new+withLock, RwLock, Atomic.new fetchAdd/load/compareExchange, ThreadPool.new/run/shutdown, Sendable class; E_NON_SENDABLE_CAPTURE, E_SENDABLE_UNPROTECTED_VAR, E_SHARED_FIELD_NOT_SHAREABLE verified. Native: Atomic/Mutex locals build+run; as class fields `call method fetchAdd on a managed receiver` E-BUILD-NATIVE (con/t1.lphc).
- DONE: opt.txt (HN-OPT-01..04). All 8 files rerun: 111 rows, 0 problems (69 run, 36 reject, 6 none).
- Spec vs behaviour: §2-1.11 rule 5 says a throwing iteration surfaces as ConcurrentIterationError (cause); interpreter rethrows the original (spec status note admits it). Row con-02-v5 catches `Exception` so it holds either way.
- §1-7.1 says loops and collections are unrestricted in const func; `for (i in 0..n)` and list building there give E_CONST_NOT_EVALUABLE (d/cf.lphc). Rows use while loops.
- HN-OPT-04: no PGO flag in `build --help` (only --profile release|debug, --release, --lto thin|full); PGO not covered.
- HN-CON-01: SharedMutex[T] / core.atomic import not tested; built-in Mutex/Atomic/RwLock/ThreadPool used.
- STATUS: complete; report handed back.

## Corrections after the issues were filed (2026-12-29)
- The native `weak` problem is a `match` expression over a `weak` field keeping the object alive (a leak, never finalized), not a stale freed object being used (loup#4872).
- Filed: loup#4872, #4874, #4875; `map`/`filter`/`reduce` natively is loup#3525; `padStart`/`toBytes` on Stage0 native is by the reference (§3-2.3).
