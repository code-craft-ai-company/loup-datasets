# Agent `web` notes (web.scripted WS-*, web.compiled WC-*)

## Verified syntax cheat sheet (loup-bootstrap 1.36.2, `run`)
- float32 literals need the suffix: `1.5f32` (an unsuffixed float literal does not adapt; `cannot assign 'float' to binding of type 'float32'`). int literals adapt to int32.
- `wrapping uint32`: `var h: wrapping uint32 = 2166136261; h = h ^ (x as wrapping uint32); h = h * 16777619; return h as uint32;`
  `c as wrapping uint32` on a `char` is E_WRAPPING_TYPE_TEST; `c as int` on a char from `s.chars()` throws TypeError at run time.
- Block loop: `for (block in xs by 4) { ... } tail (rest) { ... }` works in web.compiled (list[float32]).
- `const func cube(n: int): int { ... }` + `const CUBE3: int = cube(SCALE);` works in web.compiled.
- `@strategy(simd)` goes on the line before `for concurrent (let i in 0..n) { ... }`.
- html fences escape user text on the host (`&lt;b&gt;`), contrary to the skill's "output is raw" note.
- Closure assigning module var needs `global x;` (E_GLOBAL_MISSING).
- `s.chars()` and iterating a string give one-character STRINGS, not `char`; `"a".toInt()` parses a number (0 for "a").
  Code point: `match char.fromString(c) { Some(ch) => ch.toInt(), None => 0 }`. Digit value: `"0123456789".indexOf(c)` (-1 absent).
  `c"0".toInt()` = 48. `as` to/from char is E_CHAR_CAST.
- `int32.checkedAdd(a, b)` -> Option[int32]; `as uint16` throws NumericOverflowError "conversion overflow: 70000 does not fit uint16".
- Wasm check: the checker's `wasm` mode runs `build --target cli -o build`, which writes a FILE named build, so it can never find
  build/*.wasm (and a pre-made build/ dir gives E-BUILD-OUTPUT "Is a directory"). Verified Wasm rows by hand with
  scratch/wasmrow.py (build without -o, needs a .lppkg; launcher --run-bare). WC-MOD-03 rows are `run` rows whose launcher output was checked this way.
- `await` works at the top level of a web.scripted entry (tasks run eagerly; a throw in an async body surfaces at the call). `await group` at top level: "'await group' requires an async context"; inside an async func: spawn targets fail to type (toolchain problem 4). Use `let t: Task[int] = f(); ... await t` instead.
- `box` is a reserved name (E_BOX_RESERVED_NAME). A dict literal needs one value type; build `dict[string, Any]` key by key for JSON.
- On the host, web.dom / web.storage / web.js type-check fine and fail at run time with `no builtin named _dom_get_by_id` etc. (useful to type-check browser rows).
- web.scripted: readText / runtime.fs / io.fs / io.proc / net.tcp imports all compile and run on the host (E_CAPABILITY_NOT_WEB unimplemented anywhere in the tree).
- html fences: E_HTML_UNQUOTED_ATTR, E_SCRIPT_STYLE_INTERPOLATION, E_HTML_ESCAPE_FILTER, RenderError for `javascript:` href all work on the host.
- asm: web.scripted -> E_ASM_NOT_COMPILED; web.compiled without @unsafe -> E_ASM_NOT_UNSAFE; with @unsafe, run -> "TypeError: unsupported instruction: InlineAsm"; Wasm build -> E-BUILD-CODEGEN (no inline asm on the Wasm backend).
- `@jsexport` sync + await -> "Synchronous @jsexport function must not contain 'await'" (E0001); `extern js` in host.native -> E_EXTERN_JS_NOT_NATIVE; in web.compiled a call to an extern js func -> "type of 'f' is not yet known".
- Retired `@mode(scripted)` -> E_MODE_UNKNOWN with a note (the web book's ch1/ch2 still say it silently runs as host.scripted; outdated).
- web.scripted `if (__name__ == "__main__")` guard: compiles, body never runs (spec: E_MAIN_GUARD_NOT_APPLICABLE, not reported).

## Item status findings
- WS-TPL-01: runs fully on the host (escaping, for/if/else, css fences, all four diagnostics, RenderError) -> effectively done, not partial.
- WS-ERR-02: E_CAPABILITY_NOT_WEB unimplemented; readText/runtime.fs/exec compile and run in .lpweb on the host. No reject row possible;
  rows teach the rule and show the web alternatives (pure functions over text, fetch, storage).
- WS-MOD-02: web.scripted importing host.native / host.scripted / host.dual user modules is not rejected (spec: web modes import only web/dual).
- WS-MOD-01: `@mode(scripted)` is E_MODE_UNKNOWN (book says it silently runs); `__main__` guard is silently dead code.
- WS-CON-01: async/await works (eager); `await group`/`spawn` broken (problem 4); fetch callback verified in the browser runtime (if built).
- WC-MOD-03: Wasm builds and runs under loup-launcher for programs without i-strings / wrapping-uint32 xor; checker wasm mode broken.
- WC-OPT-01: block loops and const func work (const evaluator gaps: problem 2); `@strategy(simd)` not diagnosed in web.scripted (problem 1).
- WC-HW-01 (S): only diagnostics (E_ASM_NOT_COMPILED, E_ASM_NOT_UNSAFE) -> 3 reject rows. With @unsafe: run fails "unsupported instruction: InlineAsm"; Wasm build E-BUILD-CODEGEN.
- WC-UI-01 (S): only diagnostics (sync @jsexport with await; E_EXTERN_JS_NOT_NATIVE) -> 2 reject rows; plain @jsexport runs as an ordinary function on the host.

## Toolchain problems (minimal repros)
1. `@strategy(simd)` in web.scripted is not rejected (spec §2-1.11: E_FOR_CONCURRENT_STRATEGY_NOT_AVAILABLE); `simd` is taken as an
   unknown user strategy and run in parallel: writing a module `var` list fails at run time:
   `@mode(web.scripted)` / `var out: list[int] = [0, 0, 0, 0];` / `@strategy(simd)` / `for concurrent (let i in 0..4) { out[i] = i * 3; }`
   -> `Uncaught ExceptionGroup: 4 exceptions occurred in concurrent iteration` (exit 1). Same loop without the annotation works.
2. const evaluator: a `const func` with a `for (i in 0..n)` loop, an `if` EXPRESSION, or `list.push` is E_CONST_NOT_EVALUABLE
   (spec §1-7.1: loops, branches, collections unrestricted). `while` loops and `if` statements work.
   Repro: `const func sumTo(n: int): int { var acc = 0; for (i in 0..n) { acc = acc + i; } return acc; }` / `const S: int = sumTo(10);`
3. Wasm (loup-launcher --run-bare): `wrapping uint32` xor traps: `method_dispatch: int.op_xor expected HostValue::Int arg, got Uint32(97)`
   (rows/web.compiled/typ.txt wc-typ-01-v1 built for cli: first two keys print, third traps). `i"..."` still traps (`call_dynamic: no exported function RenderContext`).
4. `await group { x = spawn f(); }` (web book Listing 15-4, both web modes): `cannot assign 'Task[string]' to 'string'` on every spawn line. Regression vs the book.
5. E_CAPABILITY_NOT_WEB is not implemented (no occurrence in source/); host capabilities run in .lpweb files under loup run.
6. Checker `wasm` mode cannot pass (see cheat sheet).
7. Browser runtime: `callJs("noSuchFunction", x)` silently returns "" (no error) when the name is neither registered nor on globalThis.
   A JS exception thrown inside a registered function is not a Loup exception: Loup try/catch cannot see it; it rejects runPageScripts
   (pageerror "refused x") and the rest of the script never runs. Repro: registerJsFunction("boom", t => { throw new Error("refused " + t); })
   + `try { println(callJs("boom", "x")); } catch (Exception as e) { ... }`.
8. packaging/web/build-rt.sh step 1 (loup-llvm-elf) needs about 6.5 GB; OOM-killed once with ~6 GB available. Succeeded with 10 GB free
   (34 MB loup-rt.wasm, ~22 min).

## Done

## Browser verification method
Built loup-rt.wasm with packaging/web/build-rt.sh into scratch; each `none` UI row was run as a real page in Chrome for Testing
(playwright driven from node, scratch/pw/page.mjs + uirows.py): a local HTTP server serves index.html + the .lpweb + loup-web.js
(copied from source/testsites) + loup-rt.wasm; clicks/typing/reloads scripted; #out text and DOM probes recorded into the explanation.
`subscribe` on a ui.web signal calls the callback straight away with the current value; `set` notifies only on change.

## Done
- web.compiled: mod.txt 17 (WC-MOD-01 6, -02 6, -03 5), syn.txt 5, typ.txt 11 (TYP-01 6, TYP-02 5), err.txt 6, opt.txt 7,
  hw.txt 3 (S, reject), ui.txt 2 (S, reject).
- web.scripted: mod.txt 10, syn.txt 5, typ.txt 5, err.txt 9 (ERR-01 5, ERR-02 4), tpl.txt 7, con.txt 5, ui.txt 20 (UI-01..04 x5).
- All files: checker 0 problems.

## Threads in the web modes (added 2026-12-30)
- The Wasm runtime is built for threads (maintainer, 2026-12-30). `Thread`, `ThreadPool`, `Atomic`, `Mutex` and `Sendable` compile and run in web.scripted and web.compiled on both interpreters and in a Wasm build: WS-CON-02 and WC-CON-01, 10 rows.
- Measured on this checkout's Wasm build: the bodies run at the spawn site (12.7 s for two threads against 12.9 s sequential; an Atomic handshake was seen after 0 spins). The rows teach fan-out-then-join only.
- loup#4915: in a Wasm build a `spawnWith` body's throw escapes at the spawn, not at `join()`. wc-con-01-v5 is therefore a `run` row.
- loup#4916: §1-2.6 says ✗ for threads in w.s, w.c and h.s; §2-1.8.5 says they are bound single-threaded. The spec needs a ruling.
