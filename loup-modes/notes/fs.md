# fs agent notes (freestanding rows)

Scratch: /tmp/claude-0/s/641715959579/scratchpad/agents/fs/ (fsrun.sh <app.lpfree|pkgdir> [noboot] builds with the kit and boots).

## Verified syntax (kit x86_64, llvm backend, QEMU)
- `s.byteAt(i)` returns `int` -> `as uint8` before passing to a uint8 param. `for (c in s)` iterates bytes. `==` on strings works.
- Panics reaching the handler (PANIC, exit 3): `panic("m")`, `unreachable;`, `opt!`, `10 / z` (z==0), run-time buffer index, uint8 overflow `250+10`.
- `@overflowWrapping` on a func and `var h: wrapping uint32` both work (FNV-1a).
- `uint8.checkedAdd(250, 10)` -> None; `wrappingAdd` -> 4; `saturatingAdd` -> 255 (literals adapt, no u8 suffix needed).
- `size_of[T]()` needs a primitive / `@repr(C)` struct / enum / tuple; a plain or `@repr(transparent)` struct is E_SIZE_OF_UNSIZED. size_of[Hdr C {u8,u32,u16}]=12, packed=7, @repr(C) @align(64) align_of=64. size_of[enum]=8.
- `addressOf(globalVar)` works. `@section(".data.stats") var x` works.
- `try { v = attempt f(); } catch Err(e) { ... }` works.
- Block loops: `for (blk in b by 4) {...} tail (rest) {...}`, `for ((at, blk) in b by 4)`.

## Real diagnostics
- throw -> E_FREESTANDING_EXCEPTIONS; `catch (ValueError as e)` arm -> E_FREESTANDING_EXCEPTIONS (if the try has attempt but no Err arm: E_ATTEMPT_NO_HANDLER)
- module-level `count += 1;` -> E_TOPLEVEL_CONTROL_AOT
- `b[4]` on buffer[_,4] -> E_BUFFER_INDEX_RANGE
- list push -> E-CODEGEN-UNHANDLED-METHOD; list == list -> E_FREESTANDING_RUNTIME
- block loop: E_FOR_BLOCK_TAIL_REQUIRED / E_FOR_BLOCK_TAIL_UNREACHABLE
- recursive enum -> E_FREESTANDING_RECURSIVE_VALUE
- `volatile r: uint32` -> E_VOLATILE_NOT_BORROW
- overlay without unsafe -> E_OVERLAY_NOT_UNSAFE
- `@volatile` -> E0001 expected identifier

## Toolchain problems (repros)
1. String concatenation in freestanding builds and boots, the result is empty (no diagnostic): `let msg = "dev: " + name; putLine(msg);` prints an empty line. Spec says string building is refused.
2. `i"..."` interpolation: build fails only at link: `undefined reference to RenderContext / __render` (E-BUILD-FREESTANDING clang failed), no checker diagnostic.
3. `println("hi")` in freestanding: link error `undefined reference to println`.
4. `var d: dict[string, int] = {"a": 1}; putInt(d["a"]);` builds and prints 0 (no refusal).
5. `async func f(): int` builds without E_FREESTANDING_ASYNC.
6. `let v: Any = 3;` builds (no refusal).
7. E_FREESTANDING_CLASS_NO_ALLOC is RETIRED in §3-3.22 (classes are frame/static held) -> FS-MEM-02's error variation uses E_ALLOCATOR_SIG_V16 / E_DEALLOCATOR_SIG instead.

## Item status
- (problem 8) Block loop under `[freestanding] bounds = "trap"`: every `for (b in buf by N)` fails the build with an internal error E_BOUNDS_VERDICT_MISSING ("a buffer subscript reached lowering with no guard verdict under bounds = trap (row BNDG-1)"). Repro: kit + `var f: buffer[uint8, 8]; var s = 0; for (w in f by 4) { s += w[0] as int; }`. FS-SYN-02 rows therefore ship their own manifest without `bounds = "trap"` (kit files otherwise).
- (problem 9) Buffer copies alias: `var p: buffer[int, 3]; var q = p; q[0] = 5; putInt(p[0]);` prints 5 (also `var q: buffer[int,3] = p;`, and `var c = b` of a buffer parameter writes the caller's buffer). Structs copy correctly (`var t = s; t.v = 9;` leaves s.v). Rows avoid buffer copies.
- Struct with a buffer field: construct with `var r: Ring;` (zero-filled); `Ring()` is "missing required field 'data'".
- `edits` call-site: `scale(edits: b)`; missing -> E_VERB_REQUIRED.
- Non-exhaustive match: `error[E0001]: Non-exhaustive match: missing variants Idle`.
- `s.startsWith("AT")` -> E-CODEGEN-UNHANDLED-METHOD (string methods other than byteLength/byteAt/len are refused at build).
- fn values work: `func sink(f: fn(int): void, ...)`, pass a module function name.
- `struct Ecu { var lastFault: uint8? = None; }` works; `"abc".len()` = 3.
- (problem 10) `buffer[S, N]` where S is a `@repr(C)` struct: element reads at index >= 1 return garbage (a later `as int` then traps). Repro: `@repr(C) struct Q { var qraw: uint64; } var tq: buffer[Q, 4]; tq[0] = Q(qraw = 5); tq[3] = Q(qraw = 7); for (i in 0..4) { putInt(tq[i].qraw as int); }` prints `5 PANIC` (same without `bounds = "trap"`); the same struct without `@repr(C)` prints `5 0 0 7`. Also with `@align(64)`. Rows keep @repr(C) structs out of buffers.
- (problem 11) Two structs with a same-named field where one is @repr(C) and a field read goes through an untyped value: E-BUILD-NATIVE "field `raw` read through a value whose type is not known here" (spec-acknowledged compiler's rule, avoid same field names).
- Panic handler `(msg, file, line, source: int)` gets: panic("m") src 0 msg "custom message"; unreachable src 6; `None!` src 6 msg "reached an `unreachable` expression" (spec says UnwrapNone = 3: minor deviation); 5/0 src 7 "integer division or modulo by zero"; buffer index src 1 "buffer index out of range"; uint8 overflow src 2 "arithmetic overflow: result does not fit uint8". file is "app.lpfree", line correct. `source: PanicSource` -> undefined type.
- Manifest panic policy: custom w/o handler -> E_PANIC_HANDLER_MISSING; "explode" -> E-BUILD-MANIFEST; halt/abort/absent build w/o handler; void handler -> E_PANIC_HANDLER_SIG; asm-only loop -> E_NORETURN_FALLTHROUGH.
- `?` in fn returning Option -> E_PROPAGATE_WRONG_RETURN. try/attempt/catch Err/finally works.
- Interrupts in the kit WORK: app builds an IDT (buffer[uint64,512]), setGate with addressOf(handler), `lidt [rax]`, `asm { "int 0x80" }`; handler `@interrupt(arch: "x86_64", has_error_code: false) func h(frame: borrow InterruptFrame): void` with `atomicFetchAddU64(addressOf(ticks), 1, 5)` on a `static var`. Any panic site in the ISR (buffer index, + on ints) -> E_INTERRUPT_SAFE_VIOLATION because the kit's handler isn't @interruptSafe. `with (g = InterruptGuard.disable()) {}` and irqSaveDisable/irqRestore build and run.
- ISR rejects: calls non-@interruptSafe fn -> E_INTERRUPT_SAFE_VIOLATION; direct `static var` use -> E_INTERRUPT_SAFE_VIOLATION.
- Naked: body w/ Loup stmt -> E_NAKED_NON_ASM; @naked w/o @unsafe -> E0001 "E_NAKED_NOT_UNSAFE". `@naked @unsafe(..) func f(): uint64 { asm {"rdtsc" "shl rdx, 32" "or rax, rdx" "ret"} }` returns rax. Loup globals are mangled in asm (`[rip + lastTsc]` undefined), functions are not (`jmp driverEntry`).
- asm out constraints `out: v = "={al}"`, cpuid `"={ebx}"`; `in al, dx` on 0x3FD reads 96; cpuid vendor in QEMU = AuthenticAMD. `unsafe("r") asm { "cli" }` form works.
- `[freestanding] asm = "unsafe-only"` + `asm_modules = ["main", "io"]`: E_ASM_UNSAFE_ONLY for an unacknowledged block in app.
- (problem 12) `Volatile[T].modify(f)` and `.addr()` do not exist: "type 'Volatile[uint32]' has no method 'modify'" (spec §3-3.9 lists them). FS-HW-01 rows use read()/write().
- mmioPtr takes an `int` address (expected 'int', found 'uint64').
- (problem 13) `volatile borrow` of a `@repr(packed)` struct reads/writes the wrong bytes (status bit never seen, write lost); the same 2x uint8 struct as `@repr(C)` works. Repro: t18 in scratch (packed Uart{data,status} at 0x98000, naked trampoline `mov rdi, 0x98000; jmp driverEntry`).
- (problem 14) `let cfg = Volatile.view[T].at(a); cfg.read()` is typed Any (`cannot assign 'Any' to binding of type T`); the chained `Volatile.view[T].at(a).read()` with a typed binding works.
- E_VOLATILE_CONTRACT_ERASED when passing a plain local to a volatile borrow param.
- (problem 15) A second `@entry` in another module (app.lpfree, kit main has `_start`) builds without E_ENTRY_DUPLICATE.
- QEMU: never `sti` without masking the legacy PIC (`out 0x21/0xA1, 0xFF`) — no IDT for IRQs.

## Items done
FS-SYN-01, FS-SYN-02, FS-TYP-01..06, FS-ERR-01..03, FS-HW-01..05, FS-MEM-01..03, FS-OWN-01, FS-CON-01, FS-MOD-01..04, FS-OPT-01 (rows/freestanding/{syn,typ,err,hw,mem,own,con,mod,opt}.txt). FS-DBG-01: no rows (fs-boot/fs-check build without --debug, so portal statements cannot be exercised by the checker).
- PartialInit[T].begin()/.set(.field, v)/.complete() works (E_PARTIAL_INIT_INCOMPLETE names unset fields). reinterpret needs @unsafe binding (E_REINTERPRET_NOT_UNSAFE), size/align mismatch errors; `reinterpret[Hdr(@repr(C) @align(8) 4xu16), uint64]` works.
- (problem 16) MaybeUninit[T] (spec §3-3.17 API uninit/zeroed/rawPtr/assumeInit) is not available: "type 'MaybeUninit' expects 0 type argument(s)"; the prelude has an Any-based class instead. FS-MEM-01 rows skip MaybeUninit.
- no_float = true IS enforced now: float -> E_FREESTANDING_FLOAT (book ch02 says ignored; outdated).
- @allocator/@deallocator pair works as plain functions; E_ALLOCATOR_SIG_V16 (returns uint), E_DEALLOCATOR_SIG (ptr only). del -> E_USE_AFTER_DEL; unique move -> E_USE_AFTER_MOVE; takes -> E_USE_AFTER_TAKE.
- (problem 17) `del` of a `unique class` does not run its `finalize()` in freestanding (with or without `implements Finalizable`, pub or not); spec §1-6.11 says a unique binding's del finalizes at once.
- onstack var on scalar -> E_ONSTACK_NOT_AGGREGATE; `[freestanding] stack_size = 512` -> E0001 "must be a multiple of the page size (4096)".
- (problem 18) `stack_check = "enforce"` / "report" analysis stops at kernelMain (frame 0) and does not charge appMain/its callees in the imported module: an 8 KiB onstack buffer under stack_size = 4096 builds with "within stack_size (0% used)".
- native.atomic import: `from native.atomic import (hwFence, hwFenceRelease, compilerFence, MemoryOrder);` works; CAS returns 1 on success; synchronized class + @lockOrder + attachLock(addressOf(word) as uint64) works (lock word 1 inside modifier). E_LOCK_ORDER_VIOLATION on descending nesting.
- E-BUILD-FREESTANDING without [linker] script; no @entry/_start -> E-BUILD-NO-ENTRY.
- const func: `for (k in 0..n)` inside a const func -> E_CONST_NOT_EVALUABLE (problem 19; spec says loops unrestricted); while loops work. `const X = f()` of a non-const func -> E_CONST_NOT_EVALUABLE. if const keys: freestanding.no_float (bool), freestanding.stack_size == "65536" (string!), freestanding.overflow == "checked", target.os == "none", target.pointer_width == "64"; freestanding.bounds -> E_OPTION_UNKNOWN. Seams with default + `when (target.arch == "x86_64")` inline arm work in fs.
- Portable: src/crc.loup `@mode(portable)` imported by app works; portable importing io.lpfree -> E_PORTABLE_IMPORT.
- Stripped: dynamic class -> E_FREESTANDING_DYNAMIC; `import system.text` -> E_FREESTANDING_IMPORT_MANAGED; (problem 20) `let b: bigint = ...` builds (spec: E_FREESTANDING_RUNTIME).
- core.atomic in freestanding -> E_FREESTANDING_IMPORT_MANAGED (it is SharedBuffer-based); use the address intrinsics + native.atomic barriers. atomicFetchAddU32 etc. work.
- synchronized class: `pub var` field -> warning E_PUB_VAR_ON_SYNCHRONIZED; non-modifier method reading a var field -> E_MODIFIER_REQUIRED.
- no-verb param mutation -> E_READS_MUTATION; `excl borrow` param may be mutated, called without a label.
- module-level call statement or loop -> E_TOPLEVEL_CONTROL_AOT; assigning a const -> E0001 "cannot assign to immutable binding".
- (problem 21) module-level `let PORTS = [..]; PORTS[0] = 1;` builds (no immutability error).
- if const: untaken branch is type-checked, so a float in the else of `if const (freestanding.no_float)` is E_FREESTANDING_FLOAT (consistent with §1-6.3).
- Portable module: module-level var -> E_PORTABLE_FEATURE; buffer field struct + edits + `if const (target.os == "none")` inside portable works from fs.
- @section(".data.persist") var / @section(".rodata.version") let end up in .data / .rodata of the kit image (kit ld merges .data.*).
- Throwing a non-Error class gives E_THROW_NON_ERROR as well as E_FREESTANDING_EXCEPTIONS.

## Corrections after the issues were filed (2026-12-29)
- Problem 9 (buffer copies alias) is by the reference: a freestanding buffer bound from a buffer value is a view (§3-3.17b). Not a bug.
- Problem 10 is narrower: stored elements read back right; elements never stored are not zero (loup#4884).
- Problem 18 (stack report) did not reproduce: the repro's buffer was optimised away; a live 8 KiB buffer is charged.
- `None!` reporting source 6 matches the §3-3.6 table. `PanicSource` is in the spec's own open list.
- Filed: loup#4878, #4880, #4882, #4884, #4886, #4888, #4890, #4892, #4894, #4896, #4898.
