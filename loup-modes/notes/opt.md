# Agent `opt` notes (OPTIMIZATION.md + rows/optimization/)

Scratch: /tmp/claude-0/s/641715959579/scratchpad/agents/opt/ (bench/, bench2/, bench3/ native projects; p/ probes;
tools/timeit.py, tools/timerun.py).

Toolchain here: only `loup-bootstrap` 1.36.2 (Stage0) — no self-hosted `loup`, no loup-llvm/libOS. Native builds =
Stage0 LLVM backend, libc foundation, `clang -O2 -flto=thin`. Machine: Intel Xeon @ 2.30GHz, 4 vCPU.

## Verified syntax / behaviour (Stage0 run)
- Block loop: `for ((at, b) in xs by 8) { ... } tail (rest) { ... }` works on list[int] and bytes (`rest` bytes / list).
  `tail` missing -> E_FOR_BLOCK_TAIL_REQUIRED (message: "up to 1 elements can be left over ...").
- `const func` evaluator: while loops, if, bit ops OK. NOT supported: `for (k in 0..8)` range loop inside const func
  ("reached this expression, which the const evaluator does not support"), `list.push` ("call through a value"),
  `list + list`, comprehension in a const initializer. A const LIST LITERAL of const-func calls works:
  `const T: list[int] = [entry(0), entry(1), ...]`.
- `if const (target.arch == "x86_64")` works.
- `wrapping uint64` / `wrapping uint32`; `uint8.wrappingAdd`, `int32.checkedAdd` (Option), `uint8.saturatingAdd` work.
  `overflowingAdd` does not exist (spec has only checked/wrapping/saturating: OK).
- `noescape fn(int): int` parameter works.
- `excl borrow p: P` param: call as `bump(p)` (call-site `excl borrow p` is a parse error); the write reaches the
  caller (skill's note that it does not is stale).
- `borrow b: Big` param, call `peek(big)` or `peek(borrow big)` both OK.
- `borrow let v = xs;` -> parse error "expected expression" (Stage0). Spec §1-6.2 has it.
- `onstack` in host.native -> E_ONSTACK_NOT_FREESTANDING (by design).
- `buffer[int, 16]` local in host.native/scripted works.
- `@vectorize` before for/while in host.native OK; in host.scripted E_VECTORIZE_WRONG_MODE.
- `for concurrent (let i in 0..n)` with list element writes runs sequentially on interpreter; 2-binding form works;
  captured var write -> E_FOR_CONCURRENT_SHARED_MUT.
- `await group { let a = spawn f(1); ... r = (await a) + ...; }` inside an async func; `TaskGroup.collect(list, asyncFn)` works.
- `spawnBlocking(func(): int {...})` + await works.
- `Thread.spawnWith(func() => ...)` + `.join()` works in host.native (and even host.scripted under run).
- `Atomic.new(0)`, fetchAdd, load work.
- `synchronized class`: every method reading a var field must be `modifier`.
- async gen + `for await` in async func OK; async combinators `.filter/.map/.take` on AsyncIterable: NOT implemented
  ("type 'AsyncIterable[int]' has no method 'filter'").
- `prefer compiled` import clause parses; Stage0 run runs it as script.
- seams in .lpscr: default + `when (target.arch == "x86_64") { ... seam.popcount(x) ... }` works.
- `io.buffer` runs on interpreters (spec: interpreters + libOS lane only).
- bytes: no `bytes + bytes`, no `string.encode()`; `system.text.toBytes(s)` (not native on Stage0);
  `bytesFromInts(list[int])` works everywhere.

## Problems found (repros in scratch p/)
1. `for concurrent` with `@strategy(simd)` or `@strategy(threadPool)` in host.scripted: not refused at compile time
   (spec: E_FOR_CONCURRENT_STRATEGY_NOT_AVAILABLE); at run time every iteration fails ->
   `Uncaught ExceptionGroup: 3 exceptions occurred in concurrent iteration`. Inner error (threadPool):
   `TypeError: no method 'fetchAdd' on a value of type 'None'` — captures are None on pool threads. (p/e3.lpscr,
   p/e3h.lpscr, p/e3f.lpscr)
2. `@strategy(threadPool(threads: 2))` (spec §2-1.11 syntax) -> E_FOR_CONCURRENT_STRATEGY_NOT_AVAILABLE "requires a
   callable identifier or dotted path" (p/e3e.lphc).
3. `for concurrent` not lowered by Stage0 native (E-BUILD-NATIVE) — as the spec's status says.
4. `MaybeUninit[int]` in host.native: "type 'MaybeUninit' expects 0 type argument(s)", no `uninit` (p/f3.lphc).
5. `borrow let` parse error (p/c3.lphc line 38).
6. `list.map/filter/reduce` not lowered by Stage0 native (E-BUILD-NATIVE "call method `map` on a managed receiver").
7. Thread.spawnWith runs in host.scripted although §1-2.6 says Thread/ThreadPool is ✗ in h.s (p/f1.lpscr).
8. `SharedBuffer[int].create(4)` -> "function 'create' expects 3 argument(s)" (spec: arena optional) (p/d3.lpscr).
9. Spec §1-6.4 block-form implementation status still says "reading it in place, or with one bulk copy, is left to a
   later step" while specs/1-bootstrap-2-block-for-in/tasks.md ticks blk.7/blk.8 (loup-llvm). Stage0's LLVM lane
   does not have blk.7/8: measured block loop slower than plain for-in there.

## Measurements (see OPTIMIZATION.md "Measurements")
Recorded in OPTIMIZATION.md.

10. Async iterator combinators `.filter/.map/.take` not implemented.
11. Freestanding block loop over buffer with kit bounds="trap" -> ICE E_BOUNDS_VERDICT_MISSING.
12. (by spec) atomic{} in h.n E_ATOMIC_NOT_WASM; onstack in h.n E_ONSTACK_NOT_FREESTANDING.
13. No W_INDEX_LOOP warning from run.
14. Const evaluator limits (above).
15. reinterpret needs @unsafe.
16. bool result of a `borrow` call keeps the borrow held while bound -> E_EXCL_BORROW_ALIAS on next excl borrow call (p/k1.lphc).
17. `build.error_traces` undefined under run.
Other: `attempt` is reserved-ish (cannot name a var `attempt`); `from` reserved; ScriptWorker receive() returns Option;
Sendable required for classes captured by Thread.spawnWith; `await group` needs async func.

## Status
- [x] OPTIMIZATION.md (full survey, measurements M1-M13, findings F1-F17)
- [x] rows: 100 rows in 10 files, all 0 problems. OP-CONC-05 has no rows (SharedBuffer not runnable).
