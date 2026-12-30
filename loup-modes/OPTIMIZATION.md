# Loup constructs for faster code

This document surveys the Loup language constructs that make code faster. For each construct it gives the
spec section, the modes it exists in (§1-2.6 mode matrix), its implementation state **as measured here**,
*why* it is faster (what work it removes), and 4–6 real-world uses in programs of different kinds. Every
construct has an id `OP-<AREA>-nn`; verified dataset rows for it are in `rows/optimization/<area>.txt`
(`@@@ITEM OP-…`).

Ground rules for reading it:

- "Removes X" means the spec defines the construct so that X is not done. It is **not** a claim of a
  measured speed-up. Measured numbers appear only in the [Measurements](#measurements) section, each with
  its machine and command.
- The only toolchain available for this work was `loup-bootstrap` 1.36.2 (the Rust Stage0 compiler:
  its interpreter, `run`, and its native LLVM build on the C-library foundation). The self-hosted `loup`,
  `loup-llvm`, `loup-llbe` and the libOS foundation were **not** available, so the measurements below are
  Stage0 numbers. Where the spec quotes numbers for the self-hosted lane (block loops), they are quoted and
  attributed, not re-measured.
- Mode columns use the §1-2.6 abbreviations: h.s = host.scripted, h.d = host.dual, h.n = host.native,
  w.s / w.c = web.scripted / web.compiled, fs = freestanding, pt = portable.

**Two facts up front, because they are commonly assumed otherwise:**

1. **Block loops have no SIMD meaning in the language.** `specs/1-bootstrap-2-block-for-in/requirements.md`
   lists "any SIMD meaning" under *Not included*. What the spec *does* promise (R4) is that a lane with
   `buffer` storage allocates nothing per block and that a constant index into a block is not
   bounds-checked. That is exactly the shape an auto-vectoriser wants (fixed trip count, no checks, no
   calls), so a block loop is the way to *hand LLVM a vectorisable loop*; whether SIMD instructions come out
   is LLVM's decision at `-O2`. Explicit SIMD types (`native.simd`, `Vec`) are deferred
   (`specs/loup-deferred-language-features-annex-v0_1.md`).
2. **There is no pipe operator.** Loup has no `|>` (the parser rejects it, row `op-pipe-01-v2`). "Pipelines"
   in Loup are list method chains (`map` / `filter` / `reduce`), comprehensions, `gen func` / `async gen func`
   with `for await`, and — for speed — a single fused `for-in` (or block) loop. The async iterator
   combinators of §2-1.5 (`.map/.filter/.take/merge/zip` on `AsyncIterable`) are specified but **not
   implemented** on the toolchain measured (finding F10).

## Index

| Id | Construct | Spec | Rows |
|---|---|---|---|
| OP-LOOP-01 | Block loops `for (b in xs by N) { } tail (rest) { }` | §1-6.4; specs/1-bootstrap-2-block-for-in | 6 |
| OP-LOOP-02 | `for concurrent` and `@strategy` | §2-1.11 | 4 |
| OP-LOOP-03 | `@vectorize` | §1-8.8 | 3 |
| OP-LOOP-04 | `for-in` over elements, `enumerate()`, range form | §1-6.4 | 3 |
| OP-SEAM-01 | Seams: per-target implementations chosen at build time | §1-24; docs/loup-cross-platform-with-seams.md | 5 |
| OP-SEAM-02 | Seam arms that fall back to the default (`seam.f(...)`) | §1-24.3 | 3 |
| OP-CONST-01 | `const` and `const func`: compute at compile time | §1-6.2, §1-7.1 | 5 |
| OP-CONST-02 | `if const` and `[options]`: compile code out | §1-6.3, §1-13.3 | 4 |
| OP-OWN-01 | Ownership verbs: `reads` (default), `edits` | §3-2.4.9 | 4 |
| OP-OWN-02 | `borrow` and `excl borrow` | §3-2.4.1, §3-2.4.1.1 | 4 |
| OP-OWN-03 | `noescape fn` parameters | §3-2.4.1 | 3 |
| OP-OWN-04 | `unique` ownership and `takes` | §3-2.4.7, §3-2.4.9 | 4 |
| OP-MEM-01 | Structs (values) vs classes (ARC references) | §1-10.3, §3-2.4 | 3 |
| OP-MEM-02 | `buffer[T, N]` fixed-size storage | §3-3.17b | 4 |
| OP-MEM-03 | `onstack` | §3-3.17c | 2 |
| OP-MEM-04 | `@no_zero_locals`, `MaybeUninit[T]` | §3-3.16b, §3-3.17 | 2 |
| OP-MEM-05 | `@repr` and `@align` layout control | §3-3.10, §3-3.11 | 1 |
| OP-MEM-06 | `io.buffer` zero-copy views | stdlib §21.29 | 3 |
| OP-NUM-01 | `wrapping T` and checked/wrapping/saturating methods | §1-4.1.1, §3-3.19 | 5 |
| OP-ERR-01 | `Result` / `Option` vs exceptions on hot paths | §1-5.6, §1-5.7, §1-5.10, §1-18 | 5 |
| OP-ERR-02 | Error return traces build switch | §1-5.7 | 2 |
| OP-CONC-01 | `async` / `await group` / `TaskGroup` | §2-1.1–§2-1.3 | 4 |
| OP-CONC-02 | `spawnBlocking` | §2-1.9.3, §2-1.10.1 | 2 |
| OP-CONC-03 | OS threads, `Atomic`, `Mutex`, `Sendable` | §2-1.8 | 3 |
| OP-CONC-04 | `ScriptWorker` (`spawnWorker`) | §2-1.10.2 | 1 |
| OP-CONC-05 | Shared memory: `SharedBuffer`, `SharedArena`, `core.atomic` | §2-2 | 0 (not runnable, F8) |
| OP-CONC-06 | `synchronized` classes vs `atomic {}` | §3-2.4.13, §2-1.7 | 4 |
| OP-PIPE-01 | Pipelines: method chains vs fused loops (no `|>`) | §1-11, §2-1.5 | 3 |
| OP-PIPE-02 | Comprehensions | §1-5.2 | 2 |
| OP-PIPE-03 | Generators and async generators | §1-7.5, §2-1.4 | 3 |
| OP-BUILD-01 | Release profile, LTO, PGO | §3-2.2, §3-2.3, §3-2.8 | 1 |
| OP-BUILD-02 | Delivery: compiled modules, `prefer compiled`, native imports from scripts | §1-13.7, §1-2.4.3, §3-2.5 | 2 |

Total: 100 verified rows (`check_rows.py`: 0 problems on every file).

---

## 1. Loops

### OP-LOOP-01 — Block loops

`for (block in data by N) { … } tail (rest) { … }` hands the body `N` elements at a time as a `buffer[T, N]`
(optionally with the block's start index: `for ((at, block) in data by N)`); the `tail` clause receives the
0..N-1 leftover elements and is mandatory unless `N` divides the length provably
(`E_FOR_BLOCK_TAIL_REQUIRED`). The block is read-only (`E_BORROW_WRITE` on a write).

- **Spec:** §1-6.4 (block form); `specs/1-bootstrap-2-block-for-in/` R1–R4; design blk.7 (reads proved in
  range, emitted as plain loads) and blk.8 (a block handed on whole is filled with one word copy).
- **Modes:** all (it is a loop form); `buffer` storage on lanes that have it.
- **State, measured:** works on the interpreter and Stage0 native for `list[int]` and `bytes`. On Stage0's
  LLVM lane blk.7/blk.8 do **not** exist: each block read still calls a guarded index helper, and the
  measured block loop was *slower* than a plain `for-in` for an `int` XOR fold, faster for a two-accumulator
  byte checksum (M1, M2). The spec's own measurements (self-hosted `loup-llvm`, libOS build, Xeon 2.10 GHz,
  2026-12-29, ns/element, XOR of 100,000 ints): `by 8` constant index 1.23 → **0.30**; `by 64` counted index
  1.49 → 0.49; `by 8` handed to a function 1.23 → **0.23**; `by 64` handed 1.45 → 0.68; plain index loop
  0.52 → 0.50. So on the intended lane, a constant-index block loop beats the plain index loop.
- **Why faster (by spec):** R4 removes the per-block allocation and the bounds check on every constant
  index; the trip count of the inner work is a compile-time `N`; independent accumulators per lane of the
  block break the loop-carried dependency chain. All three are preconditions for LLVM's loop and SLP
  vectorisers. Not SIMD by definition (see the top of this document).

| Program type | Use |
|---|---|
| Networking | Internet checksum (RFC 1071) over packets `by 2`/`by 8`, odd byte in `tail` (row v1) |
| Codecs | Base64 / hex encoding `by 3` input bytes → 4 output chars, padding in `tail` (row v4) |
| Signal processing | ADC sample frames `by 8` with start index `at` for timestamps; gain/RMS per frame (rows v5, v6) |
| Scientific | Energy / dot products with 4–8 independent accumulators per block (row v2) |
| Text / logs | Count newlines or a delimiter byte in 8-byte blocks; Adler/Fletcher checksums |
| Storage engines | Page-sized blocks of a log file: per-block CRC, compression window |

### OP-LOOP-02 — `for concurrent`

`for concurrent (let i in 0..n) { … }` declares iterations independent; `@strategy(sequential | simd |
threadPool | accelerator)` picks how they run. Restrictions are checked: no writes to captured `var`s
(`E_FOR_CONCURRENT_SHARED_MUT`), no `break`/`continue` (`E_FOR_CONCURRENT_BREAK_CONTINUE`).

- **Spec:** §2-1.11. **Modes:** declared in all hosted modes; `simd` ✗ in scripted modes (§1-2.6).
- **State, measured:** runs (sequentially) on the interpreter with the default and `sequential` strategies.
  **No native backend lowers it** (Stage0 native: `E-BUILD-NATIVE`, as the spec's status says). With
  `@strategy(simd)` / `@strategy(threadPool)` in a script, the build is *not* refused as §2-1.11 requires and
  every iteration then fails at run time (F1); `threadPool(threads: 2)` is refused by the parser (F2).
- **Why faster (by spec):** the independence the restrictions enforce is what lets a backend split the range
  across threads or SIMD lanes without locks or a dependence analysis.

| Program type | Use |
|---|---|
| Image processing | Per-pixel colour conversion / brightness over a frame (row v3) |
| Scientific | Grid point updates (unit conversion over a sensor grid, row v1), Monte-Carlo trials |
| Finance | Independent per-instrument risk / pricing evaluations |
| Machine learning | Elementwise activation or normalisation over a tensor's rows |
| Games | Per-entity integration where each entity writes only its own slot |

### OP-LOOP-03 — `@vectorize`

`@vectorize` on a `for`/`while` loop asks the native backend to vectorise it and report if it cannot.

- **Spec:** §1-8.8. **Modes:** h.n and fs only; elsewhere `E_VECTORIZE_WRONG_MODE` (row v2).
- **State, measured:** accepted on loops in `host.native`; the program runs. Whether Stage0 changes code
  generation for it was not verified (no IR inspection was done).
- **Why faster:** it is a request to the vectoriser plus an intent marker; the loop shape (no calls, no
  checks, fixed stride) still decides.

| Program type | Use |
|---|---|
| Linear algebra | Dot product / AXPY kernels (row v1) |
| Audio | Mixing two buffers with a gain (row v3) |
| Image | Alpha blending of two rows |
| Databases | Column scans: sum / min / max over a numeric column |

### OP-LOOP-04 — Iterate elements, not indexes

`for (x in xs)`, `for ((i, x) in xs.enumerate())` instead of `for (i in 0..xs.len()) { xs[i] }`.

- **Spec:** §1-6.4 (the spec defines `W_INDEX_LOOP` for the index form; Stage0 `run` printed no such
  warning, F13). **Modes:** all.
- **State, measured:** on Stage0 native the plain `for-in` XOR fold was 3.2× faster than the index loop (M1).
- **Why faster:** an element loop needs no bounds check per access and no length reload; the iterator owns
  the bound.

| Program type | Use |
|---|---|
| E-commerce | Pricing a cart's line items (row v1) |
| Compilers | Token streams with positions via `enumerate()` (row v3) |
| Data pipelines | Aggregating CSV rows |
| Games | Updating every entity in a list |

---

## 2. Seams (per-target code with no run-time dispatch)

### OP-SEAM-01 — Seams

A `seam` declares a contract (functions, members), a portable **default** implementation, and `when (…)`
arms for particular targets (`target.arch`, `target.os`, `target.pointer_width`, …), either inline or as
an `import` of a module per arm. Exactly one implementation is selected **at build time**.

- **Spec:** §1-24; `docs/loup-cross-platform-with-seams.md`. **Modes:** all.
- **State, measured:** default + inline arms + import arms work in `.lpscr`, `.lphc`, `.loup`. Diagnostics
  `E_SEAM_SIGNATURE`, `E_SEAM_MEMBER_MISSING`, `E_SEAM_NO_DEFAULT` verified. A seam call cost the same as a
  direct call in a 10M-call loop on Stage0 native (M9: 10.620 ms both); the doc reports the same instruction
  count for the math library through `loup-llbe`, which inlines the forwarding.
- **Why faster:** no interface, vtable or `if (os == …)` test at run time; the unused arms are not compiled
  into the image; an arm can use a target-specific algorithm (wider words, intrinsics in a native module).

| Program type | Use |
|---|---|
| Hashing / hash tables | 64-bit vs 32-bit mixer by `pointer_width` (row v1) |
| Game engines | Bitboard popcount / lowest-set-bit with an x86-64 arm (row v2) |
| Storage / networking | CRC with a per-arch module that processes two bytes a pass (row v4) |
| Operating systems | Per-OS file / clock / page-size services (the libOS runtime itself is a seam) |
| Embedded | Per-board GPIO / UART register access, default for the simulator |
| Crypto | Constant-time primitives with an arch-tuned arm and a portable default |

### OP-SEAM-02 — Arms that fall back to the default

Inside an arm, `seam.f(...)` calls the default implementation, so an arm can optimise only the common case.

- **Spec:** §1-24.3. **Modes:** all. **State:** works (rows v1, v3).
- **Why faster:** a fast path for the common case without re-implementing the rare one.

| Program type | Use |
|---|---|
| JSON parsers | Skip ASCII spaces fast, fall back for other whitespace (row v1) |
| Math libraries | Integer square root: hardware path for small inputs, default otherwise (row v3) |
| Text | UTF-8 validation: ASCII fast path, default decoder for multi-byte |
| Compression | Arch-specific match finder, default for buffers that are too short |

---

## 3. Compile-time evaluation

### OP-CONST-01 — `const` and `const func`

`const` bindings are evaluated by the compiler; `const func` may be called in them, with fuel and allocation
budgets. Tables computed at compile time become data in the image.

- **Spec:** §1-6.2, §1-7.1. **Modes:** all.
- **State, measured:** works; the evaluator supports `while`, `if`, bit operations and literal lists of
  const-func calls. It does **not** support `for (k in 0..n)` ranges, `list.push`, list concatenation or a
  comprehension in a const initialiser (F14). `E_CONST_NOT_EVALUABLE`, `E_CONST_CALLS_NON_CONST` verified.
- **Why faster:** removes the start-up or per-call computation of tables and derived constants; constant
  bounds let the compiler fold masks and unroll.

| Program type | Use |
|---|---|
| Checksums | CRC-32 nibble table (row v1) |
| Hash tables | Power-of-two bucket count and mask (row v2) |
| Finance | Powers of ten for fixed-point money formatting (row v5) |
| Graphics | Gamma / sRGB lookup tables (row v4 shows the non-const trap) |
| Parsers | Character-class tables |

### OP-CONST-02 — `if const` and `[options]`

`if const (cond)` selects a branch at compile time (both are type-checked, only one is compiled);
`[options]` in the package manifest declares build options read by `if const` and set with
`--option name=value`.

- **Spec:** §1-6.3, §1-13.3. **Modes:** all. **State:** works (rows v1–v3; v4 shows `E_CONST_NOT_EVALUABLE`
  for a run-time condition).
- **Why faster:** the untaken branch, its test and its code are gone from the image.

| Program type | Use |
|---|---|
| Binary formats | Byte-order handling chosen by `target.endian` (row v1) |
| Services | Expensive invariant checks compiled out in the `fast` option (row v2) |
| Games | Debug overlays / profiling counters per build profile (row v3) |
| Embedded | Feature flags for boards without an FPU or a UART |

---

## 4. Ownership: no copies, no reference counts

### OP-OWN-01 — `reads` (default) and `edits`

A parameter with no verb is `reads`: a read-only borrow, passed without a copy and, on native lanes, without
retain/release. `edits` is an exclusive mutable borrow that must be acknowledged at the call
(`f(edits: x)`, `E_VERB_REQUIRED`).

- **Spec:** §3-2.4.9. **Modes:** all. **State, measured:** works; `E_READS_MUTATION`, `E_VERB_REQUIRED`
  verified. Copy-and-return list append vs `edits` (20,000 pushes): **94.354 ms vs 0.111 ms** (M7).
- **Why faster:** lists, dicts and structs are values; `edits` removes the copy that the copy-and-return
  style pays on every call (O(n²) total for a growing list).

| Program type | Use |
|---|---|
| Trading systems | Appending orders to a book (row v1) |
| Log processing | Normalising records in place (row v2 shows why `reads` refuses it) |
| Games | Integrating entity structs in place (row v3) |
| Inventory | Restocking a dictionary (row v4) |
| Compilers | Mutating an AST node list during a rewrite pass |

### OP-OWN-02 — `borrow` and `excl borrow`

A written `borrow` makes the zero-count borrow a checked promise (`E_BORROW_ESCAPE` if it leaves the call);
`excl borrow` lends a struct writable and exclusive (`E_EXCL_BORROW_ALIAS`, `E_EXCL_BORROW_NOT_STRUCT`).

- **Spec:** §3-2.4.1, §3-2.4.1.1. **Modes:** all. **State:** works with these deviations: a call-site
  `excl borrow p` and `borrow let` are parse errors (F5); a `bool` result of a `borrow` call keeps the
  borrow "held" while bound, so a following `excl borrow` call is refused (F16).
- **Why faster:** no retain/release at entry/exit; no struct copy for `excl borrow`.

| Program type | Use |
|---|---|
| Web servers | `wantsJson(borrow req)` style request inspectors (row v1) |
| Session caches | Shows the escape rule and the `shares` fix (row v2) |
| Compilers / config parsers | A cursor struct advanced by helpers (row v3) |
| Banking | Why classes use `edits`, not `excl borrow` (row v4) |
| Databases | Read-only row comparators in sort routines |

### OP-OWN-03 — `noescape fn`

A closure parameter typed `noescape fn(T): R` may only be called during the call.

- **Spec:** §3-2.4.1. **Modes:** all. **State, measured:** works; storing it is a type error (row v2).
  `fn` vs `noescape fn` callback, 1M calls on Stage0 native: 2.454 vs 2.412 ms — **no measurable difference**
  (M6); the closure-retain elision is a spec permission the Stage0 lane does not show.
- **Why faster (by spec):** the closure need not be retained, and one whose captures are values can live
  on the stack.

| Program type | Use |
|---|---|
| Scientific | Numerical integration over a lambda (row v1) |
| Compilers | AST visitors (row v3) |
| Collections | `forEach`, sort comparators, predicates |
| UI | Layout passes that call a measure function per node |

### OP-OWN-04 — `unique` and `takes`

`unique let` / `unique class` values have one owner; assignment and `takes` move instead of counting;
uses after a move are compile errors (`E_USE_AFTER_MOVE`, `E_USE_AFTER_TAKE`).

- **Spec:** §3-2.4.7, §3-2.4.9, §1-8.11. **Modes:** `unique class` h.n and fs. **State:** works; the spec
  notes `takes` is handled as a borrow on non-freestanding lanes.
- **Why faster:** no reference count at all for unique values; transfers are zero-cost.

| Program type | Use |
|---|---|
| Video pipelines | Frames handed from decoder to encoder (row v1) |
| Reporting | Handing a row list to a renderer (row v2) |
| Databases | Page-file handles closed exactly once (row v3) |
| GPU code | Staging buffers (row v4) |
| Networking | Socket / connection objects with one owner |

---

## 5. Memory layout and allocation

### OP-MEM-01 — Structs vs classes

Structs are values (no identity, no count, copied on assignment, may not hold class fields:
`E_STRUCT_CLASS_FIELD`); classes are ARC references.

- **Spec:** §1-10.3, §3-2.4. **Modes:** all. **State, measured:** on Stage0 native, summing a field over
  1M elements: `list[struct]` for-in 9.006 ms, `list[class]` for-in 5.529 ms, `list[struct]` index loop
  4.194 ms (M3). The struct `for-in` copies each element into the loop binding on this lane; the claim "structs
  are always faster" is **not** supported by this measurement.
- **Why faster (by spec):** no per-object allocation and no count traffic; copies are field copies.

| Program type | Use |
|---|---|
| Particle systems | `Vec2` / `Particle` structs (row v1) |
| Games | Sprites referring to textures by id (row v2) |
| Logistics | Shipments as values, depot as a shared class (row v3) |
| Finance | Money / price values |
| Geometry | Points, rectangles, colours |

### OP-MEM-02 — `buffer[T, N]`

Fixed-size storage with `N` a compile-time constant; constant indexes out of range are compile errors
(`E_BUFFER_INDEX_RANGE`).

- **Spec:** §3-3.17b. **Modes:** all. **State, measured:** works (hosted and fs-boot). Scratch `list` of
  16 vs `buffer[int, 16]` per call, 1M calls: **55.4 ms vs 15.8 ms** on Stage0 native (M8).
- **Why faster:** no heap allocation or release per use; fixed size known to the compiler.

| Program type | Use |
|---|---|
| Crypto / hashing | SHA-style message schedule scratch (row v1) |
| Monitoring | Latency histograms (row v2), sliding windows (row v4) |
| Device drivers | UART receive ring in static storage (row v3) |
| DSP | Filter taps / delay lines |

### OP-MEM-03 — `onstack`

Guarantees a freestanding buffer local is in the call's stack frame (re-entrant, per-CPU safe).

- **Spec:** §3-3.17c. **Modes:** fs only (`E_ONSTACK_NOT_FREESTANDING` elsewhere, row v2). **State:** works
  (fs-boot row v1).
- **Why faster:** stack storage needs no allocator and is freed by returning; avoids locks a shared static
  buffer would need.

| Program type | Use |
|---|---|
| Kernels | B-tree / page-table descent paths (row v1) |
| Interrupt handlers | Scratch decode buffers |
| Network stacks | Per-packet header scratch |
| Schedulers | Temporary run-queue snapshots |

### OP-MEM-04 — `@no_zero_locals`, `MaybeUninit`

`@no_zero_locals` on a freestanding function omits the prologue zeroing of locals; `MaybeUninit[T]` is
explicitly uninitialised storage.

- **Spec:** §3-3.16b, §3-3.17. **Modes:** `@no_zero_locals` fs; `MaybeUninit` all but pt.
  **State:** `@no_zero_locals` works (fs-boot row v1). `MaybeUninit[int]` is **not** usable on Stage0
  (F4), so it has no rows.
- **Why faster:** removes stores that are overwritten anyway.

| Program type | Use |
|---|---|
| Kernels | Spinlock backoff / lock-acquire paths (row v1) |
| Drivers | Module-level tables zeroed once vs per-call buffers (row v2) |
| Allocators | Free-list node headers written before read |
| Crypto | Large scratch arrays fully written by the first round |

### OP-MEM-05 — `@repr` and `@align`

`@repr(C)` fixes field order and padding; `@align(n)` sets alignment; `size_of[T]()` checks layout at compile
time.

- **Spec:** §3-3.10, §3-3.11. **Modes:** fs (+ a wasm subset). **State:** works (fs-boot row v1: the same
  fields take 24 vs 16 bytes depending on order).
- **Why faster:** predictable, padding-free layouts fit more records per cache line; `@align(64)` keeps hot
  per-CPU data on its own line (no false sharing).

| Program type | Use |
|---|---|
| Firmware | DMA descriptor tables (row v1) |
| Kernels | Per-CPU structures aligned to cache lines |
| Networking | Wire-format headers |
| FFI | Structs shared with C libraries |

### OP-MEM-06 — `io.buffer` zero-copy views

`Buffer` is one host-filled allocation; `BufferView` slices copy nothing; packed reads (`uint32LE(i)`, …)
read in place.

- **Spec:** stdlib §21.29. **Modes:** interpreters and the libOS lane only. **State:** works on Stage0 `run`.
- **Why faster:** no string or `bytes` allocation per field.

| Program type | Use |
|---|---|
| HTTP servers | Request-line parsing (row v1) |
| Importers | Fixed-width binary records (row v2) |
| Upload handlers | Truncation-safe slicing (row v3) |
| Databases | Page headers read in place |

---

## 6. Numbers and errors

### OP-NUM-01 — `wrapping T` and overflow methods

Plain integer arithmetic is checked (`NumericOverflowError`); `wrapping T` wraps; `checked<Op>`,
`wrapping<Op>`, `saturating<Op>` give each policy per operation.

- **Spec:** §1-4.1.1, §3-3.19. **Modes:** all. **State, measured:** works (rows v1–v5, incl. fs-boot).
  FNV-1a 32-bit over 1 MB on Stage0 native: masked `int` 1.311 ms vs `wrapping uint32` 1.739 ms (M4) — on
  this lane wrapping was **slower** than masking a 64-bit int, so state the reason as correctness and intent.
- **Why faster (by spec):** no overflow test or exception path for arithmetic that is meant to wrap; in
  freestanding code no trap path.

| Program type | Use |
|---|---|
| Caches | FNV-1a cache keys (row v1) |
| Compilers | Symbol hashing (row v2 shows the overflow it avoids) |
| Image filters | Saturating brighten (row v3) |
| Invoicing | Checked money arithmetic without exceptions (row v4) |
| Games / demos | xorshift PRNG in freestanding (row v5) |

### OP-ERR-01 — `Result` / `Option` vs exceptions

- **Spec:** §1-5.6, §1-5.7 (`?`), §1-5.10 (`attempt`), §1-18. **Modes:** all (exceptions not in fs).
- **State, measured (Stage0 native, M5):** 1M fields with 10 % bad: try/catch **22.5 ms** vs `Result` + match
  **45.5 ms** — on this lane each `Ok`/`Err` is an allocation, so `Result` was slower here even with failures
  common. `Option[int]` return 23.2 ms vs `int` sentinel 0.70 ms per 1M calls. `dict.get(k) ?? d` 42.1 ms vs
  `containsKey` + index 19.6 ms (M11). Honest conclusion: choose by meaning (expected failure → value);
  for the hottest loops on this lane a sentinel or a two-step lookup avoids the allocation.

| Program type | Use |
|---|---|
| Data import | Malformed sensor readings as `Err` (row v1) |
| Config loaders | `?` chains (row v2) |
| Web caches | `get` + `match` single lookup (row v3) |
| Batch jobs | What an uncaught `ValueError` does (row v4) |
| Compilers | `attempt` in constant folding (row v5) |

### OP-ERR-02 — Error return traces

A build switch (`--error-traces` / `--no-error-traces`; on with `--debug`) that records each `?`
propagation into a fixed slot chain; off in release builds, where reading it is `E_ERROR_TRACES_DISABLED`.

- **Spec:** §1-5.7. **Modes:** all. **State, measured:** a 6-`Result` chain, 1M calls, all succeeding:
  215.7 ms no traces vs 221.9 ms traces (~3 %) on Stage0 native release (M10).
- **Why faster:** a release build carries none of the machinery.

| Program type | Use |
|---|---|
| Firmware updaters | Traces only in debug builds (row v1) |
| Payment pipelines | Context via `map_err` instead of traces (row v2) |
| Kernels | Provenance of `Result` errors in freestanding debug builds |
| Services | Turn traces on for a canary build only |

---

## 7. Concurrency

### OP-CONC-01 — `async`, `await group`, `TaskGroup`

- **Spec:** §2-1.1–§2-1.3. **Modes:** hosted (not fs). **State:** works (`await group` needs an async
  function, row v4; `TaskGroup.collect` works; `TaskGroup()` construction is not callable).
- **Why faster:** I/O waits overlap: the time is the slowest child's, not the sum.

| Program type | Use |
|---|---|
| Dashboards | Fetch quotes concurrently (row v1) |
| Media | Thumbnails via `TaskGroup.collect` / `collectBounded` (row v2) |
| E-commerce | Fan-out checks with fail-fast cancellation (row v3) |
| Crawlers | Bounded concurrent page fetches |

### OP-CONC-02 — `spawnBlocking`

- **Spec:** §2-1.9.3, §2-1.10.1. **Modes:** hosted. **State:** works (rows v1, v2).
- **Why faster:** CPU-bound work leaves the async executor's workers free.

| Program type | Use |
|---|---|
| Log shippers | Compression off the executor (row v1) |
| Build tools | Hashing sources (row v2) |
| Image services | Decoding / resizing |
| Databases | Blocking file syscalls from async code |

### OP-CONC-03 — Threads, `Atomic`, `Mutex`, `Sendable`

- **Spec:** §2-1.8. **Modes:** h.d, h.n per §1-2.6; the same API also runs in h.s, w.s and w.c (§2-1.8.5, F7; the Wasm runtime is built for threads, and which modes the reference lists is loup#4916).
- **Wasm, measured:** two CPU-bound `Thread.spawnWith` bodies in a Wasm build took 12.7 s against 12.9 s run one after the other: the bodies did not overlap on the measured build, so use threads there for structure, and measure before counting on a speed-up.
- **State, measured:** works. Sum of squares, 400M terms, Stage0 native release: 1 thread 307.5 ms vs
  4 threads 188.6 ms (**1.63×** on 4 vCPU, M12). `E_NON_SENDABLE_CAPTURE` verified.
- **Why faster:** uses more cores; disjoint ranges need no locks.

| Program type | Use |
|---|---|
| Scientific | Range-split reductions (row v1) |
| Web servers | Lock-free request counters (row v2) |
| Data pipelines | Per-thread stats merged after join (row v3) |
| Games | Physics on a worker thread |

### OP-CONC-04 — `ScriptWorker`

- **Spec:** §2-1.10.2. **Modes:** scripted. **State:** works (row v1; `receive` returns `Option`).
- **Why faster:** a second isolated instance runs beside the script; messages are copied.

| Program type | Use |
|---|---|
| Static-site generators | Markdown rendering in a worker (row v1) |
| Editors | Syntax highlighting off the UI loop |
| Data tools | CSV parsing while the main script reports progress |
| Test runners | Isolated test files in workers |

### OP-CONC-05 — Shared memory

`SharedBuffer[T]`, `SharedArray[T]`, `SharedArena`, `core.atomic`.

- **Spec:** §2-2. **State:** `SharedBuffer[int].create(4)` is refused ("expects 3 argument(s)", F8); no rows.
- **Why faster (by spec):** workers share data without copying messages.

| Program type | Use |
|---|---|
| Audio | Ring buffers between a worker and the audio thread |
| Simulations | Shared grids updated by workers with atomics |
| Browsers / Wasm | `SharedArrayBuffer`-backed work queues |
| Analytics | Columnar data scanned by several workers |

### OP-CONC-06 — `synchronized` vs `atomic {}`

`synchronized` classes lock around `modifier` methods (reads too: `E_MODIFIER_REQUIRED`); `atomic {}` is a
cooperative, lock-free scope for single-threaded schedulers.

- **Spec:** §3-2.4.13, §2-1.7. **Modes:** `atomic {}` ✗ in h.n and fs (`E_ATOMIC_NOT_WASM`).
  **State:** both work (rows v1–v4).
- **Why faster:** `atomic {}` takes no lock; `synchronized` keeps critical sections to one method.

| Program type | Use |
|---|---|
| Metrics registries | `synchronized` + `Sendable` (row v1) |
| Chat servers | `atomic {}` counters in async scripts (row v2) |
| Game servers | What to use in native code (row v3) |
| Connection pools | Locked reads (row v4) |

---

## 8. Pipelines

### OP-PIPE-01 — Chains vs fused loops (no `|>`)

- **Spec:** list methods §1-11; async combinators §2-1.5 (not implemented, F10). **State, measured:** on the
  interpreter (300k elements) a `map/filter/reduce` chain took ~106 ms vs ~50 ms for one fused loop and
  ~223 ms for a comprehension (M13). `map/filter/reduce` is not lowered by Stage0 native (F6).
- **Why faster:** a fused loop builds no intermediate lists and walks the data once.

| Program type | Use |
|---|---|
| Analytics | Revenue chain vs fused loop (row v1) |
| Monitoring | min/max/mean in one pass (row v3) |
| ETL | Filter + transform + load in one pass |
| Search | Score + threshold + top-k in one loop |

### OP-PIPE-02 — Comprehensions

- **Spec:** §1-5.2. **State, measured:** Stage0 native, comprehension 1.553 ms vs push loop 2.890 ms (M11).
- **Why faster:** one expression, no separately mutated list.

| Program type | Use |
|---|---|
| Text processing | Word-length index (row v1) |
| Geospatial | Grid cells within a radius (row v2) |
| Config | Dict of defaults from a key list |
| Reporting | Column projections |

### OP-PIPE-03 — Generators

- **Spec:** §1-7.5, §2-1.4. **State:** `gen func` (returning `Iterable[T]`) and `async gen func` +
  `for await` work.
- **Why faster:** lazy: a consumer that stops early never runs the rest.

| Program type | Use |
|---|---|
| Log scanners | First error, stop (row v1) |
| API clients | Paginated reads (row v2) |
| Test data | Sequences without materialising them (row v3) |
| Tree walkers | Recursive traversal without a result list |

---

## 9. Build and delivery

### OP-BUILD-01 — Release, LTO, PGO

- **Spec:** §3-2.2 (LLVM backend: `clang -O2` with ThinLTO), §3-2.3 (`--lto thin|full`, C-library foundation
  only; the libOS route and the self-hosted hosted route refuse `--lto` by name), §3-2.8 (PGO via
  `LOUP_NATIVE_PGO_GEN` / `LOUP_NATIVE_PGO_USE`; the toolchain dropped PGO for its own units in batch 41 and
  restored it for `loup` in 1.36.1).
- **State, measured:** release vs debug on Stage0 native: 1.6×–15× depending on the kernel (M10: `Result`
  chain 215.7 vs 342.8 ms; `Option` path 23.2 vs 38.7 ms; struct index 4.194 vs 14.5 ms).

| Program type | Use |
|---|---|
| CLI tools | `--release` builds (row v1) |
| Compilers | PGO with fresh profiles (the spec reports 15–18 % for the toolchain's own units) |
| Services | ThinLTO across modules |
| Games | Release for shipping, debug with traces for development |

### OP-BUILD-02 — Delivery

`prefer compiled` imports (compiled if available, scripted otherwise, `__execmode__` tells which);
`host.native` modules imported from scripts.

- **Spec:** §1-13.7, §1-2.4.3, §3-2.5. **State:** works; under Stage0 `run` the module runs as a script
  (`__execmode__` = `host.scripted`). The self-hosted `loup run` compiles it via `loup-llvm` + clang (spec).

| Program type | Use |
|---|---|
| Deployment scripts | Checksum module `prefer compiled` (row v1) |
| Image tools | Native scaling kernel under a script (row v2) |
| Data science | Script notebooks over native numeric modules |
| Plugins | Scripted plugin hosts with compiled hot paths |

---

## Measurements

**Machine:** Intel Xeon @ 2.30 GHz, 4 vCPU, Linux 6.18. **Compiler:** `loup-bootstrap` 1.36.2 (Stage0).
**Native build:** `loup-bootstrap build --target native --release` (Stage0 LLVM backend, C-library foundation,
`clang -m64 -O2 -flto=thin`); M10 also `--debug`, `--error-traces`, `--no-error-traces`. **Timing:** the
binary takes a case name and a repetition count; per-rep time = (t(R) − t(0)) / R, best of 5
(`tools/timeit.py BINARY REPS case…` in the scratch directory). Interpreter numbers (`loup-bootstrap run`) are
noisy and given to ~10 %.

| # | What | Result |
|---|---|---|
| M1 | XOR fold over `list[int]` 1M: plain `for-in` / index loop / block `by 8` | 0.420 / 1.339 / 2.167 ms |
| M2 | Adler-style checksum over `bytes` 1M: plain / block `by 8` | 2.560 / 1.896 ms (interp: ~720 / ~390 ms) |
| M3 | Field sum 1M: `list[struct]` for-in / `list[class]` for-in / struct index loop | 9.006 / 5.529 / 4.194 ms |
| M4 | FNV-1a 32-bit 1 MB: masked `int` / `wrapping uint32` | 1.311 / 1.739 ms |
| M5 | 1M fields, 10 % bad: try/catch / `Result` match; `Option[int]` / sentinel per 1M calls | 22.5 / 45.5 ms; 23.2 / 0.70 ms |
| M6 | Callback 1M calls: `fn` / `noescape fn` | 2.454 / 2.412 ms |
| M7 | 20,000 appends: copy-and-return / `edits` | 94.354 / 0.111 ms |
| M8 | Scratch per call ×1M: `list` of 16 / `buffer[int, 16]` | 55.4 / 15.8 ms |
| M9 | 10M calls: seam / interface | 10.620 / 10.620 ms |
| M10 | 6-`Result` chain ×1M: no traces / traces / debug | 215.7 / 221.9 / 342.8 ms |
| M11 | Comprehension / push loop; `get ??` / `containsKey`+index; string `+` / list join (20k) | 1.553 / 2.890; 42.1 / 19.6; 0.027 / 0.075 ms |
| M12 | Sum of squares 400M: 1 thread / 4 threads | 307.5 / 188.6 ms |
| M13 | Interpreter, 300k: chain / fused loop / comprehension | ~106 / ~50 / ~223 ms |

Quoted, not re-measured (self-hosted `loup-llvm`, libOS, Xeon 2.10 GHz, 2026-12-29;
`specs/1-bootstrap-2-block-for-in/design.md`): block loop ns/element table under OP-LOOP-01.

## Findings: spec vs toolchain (Stage0 1.36.2)

Repros are in the agent's scratch directory (`p/`); each is a few lines.

| # | Finding |
|---|---|
| F1 | `for concurrent` with `@strategy(simd)` / `@strategy(threadPool)` in host.scripted is not refused (spec: `E_FOR_CONCURRENT_STRATEGY_NOT_AVAILABLE`); each iteration then fails: `ExceptionGroup`, inner `TypeError: no method 'fetchAdd' on a value of type 'None'` (captures are `None` on pool threads) |
| F2 | `@strategy(threadPool(threads: 2))` (§2-1.11 syntax) refused: "requires a callable identifier or dotted path" |
| F3 | `for concurrent` not lowered natively (`E-BUILD-NATIVE`), as the spec's status says |
| F4 | `MaybeUninit[int]` in host.native: "expects 0 type argument(s)" |
| F5 | `borrow let` and call-site `excl borrow p` are parse errors |
| F6 | `list.map/filter/reduce` not lowered by Stage0 native |
| F7 | `Thread.spawnWith` runs in host.scripted though §1-2.6 marks threads ✗ there |
| F8 | `SharedBuffer[int].create(4)`: "expects 3 argument(s)" |
| F9 | §1-6.4's block implementation-status text lags tasks.md blk.7/blk.8; Stage0 native block loops are slower than plain loops for simple folds |
| F10 | Async iterator combinators (`.filter/.map/.take` on `AsyncIterable`) not implemented |
| F11 | Freestanding block loop over a `buffer` with `bounds = "trap"`: internal error `E_BOUNDS_VERDICT_MISSING` (works without the key) |
| F12 | `atomic {}` in h.n → `E_ATOMIC_NOT_WASM`; `onstack` in h.n → `E_ONSTACK_NOT_FREESTANDING` (both by spec) |
| F13 | No `W_INDEX_LOOP` warning printed by `run` |
| F14 | Const evaluator: no `for` over a range, `list.push`, list `+` or comprehension |
| F15 | `reinterpret` needs `@unsafe` (`E_REINTERPRET_NOT_UNSAFE`) |
| F16 | `let ok = f(c)` with `f(borrow c: Cursor): bool` keeps the borrow held while `ok` is bound, so a later `g(c)` with `excl borrow` is `E_EXCL_BORROW_ALIAS` although a `bool` cannot alias the struct (p/k1.lphc) |
| F17 | `build.error_traces` is an undefined identifier under `run` (§1-5.7 names it) |
