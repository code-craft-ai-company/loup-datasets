# Agent xpl — cross-platform seams (§8 `*-XPL-*`)

Scratch: /tmp/claude-0/s/641715959579/scratchpad/agents/xpl/ (nb.sh <dir> <entry> [build args]: writes a native
manifest, builds, runs the binary; rb.py <rowfile> <rowid> [build args]: stages a row and calls nb.sh).

## Verified (loup-bootstrap 1.36.2)
- Seams work in host.scripted top level; `target.*` keys are only usable in const contexts (`println(target.os)` is
  E0100 undefined identifier `target`).
- A member called from inside a `default` body binds to the selected body (default csvLine calling newline() gets the
  arm's newline).
- First true arm wins; arms do not merge (member missing from the selected arm -> default, not a later arm).
- Diagnostics seen: E_SEAM_SIGNATURE, E_SEAM_NOT_MEMBER, E_SEAM_OUTSIDE_ARM (in default block), E_SEAM_NO_DEFAULT,
  E_SEAM_MEMBER_MISSING (one diag listing all), E_CONST_NOT_EVALUABLE (run-time arm condition), E_SEAM_ARM_EMPTY.
- `float.round()` method does not exist: use `from core.math import (round);`.
- `loup run x.lpscr --flag` treats `--flag` as its own option; use `--` or plain args (rows use plain args).
- host.dual seam module with an import arm to a host.native `.lphc` module holding asm: runs (default) under loup run
  and the native build uses the asm (objdump shows crc32).
- `build.lane_compiled` arm in host.dual: loup run binds default, native build binds arm (verified binaries for
  hd-xpl-01-v1..v5, identical output).
- `loup build --target native --os windows|macos` on this Linux host selects the windows/macos arm (verified by
  running the binary) but the result is a Linux x86-64 ELF (see problems).
- `--arch aarch64` native: front end runs (seam selection), link fails (no aarch64 sysroot) — usable to see
  E_SEAM_MEMBER_MISSING but not to run.

- Web: in a browser page (loup-rt.wasm, verified with Chrome via web agent's pw harness) `target.os` reads
  "browser", but `target.arch` reads "x86_64" and `target.pointer_width` "64" (the build's arch), so the item's
  suggested `target.arch == "wasm32"` never matches: WS rows use `target.os != "browser"` / `== "browser"`.
  Browser runs verified: ws-xpl-01-v1 (#results filled by default body), v2 (localStorage survives reload: 3 then 6
  items), v4 ("running on: browser"), v5.
- Wasm `--target cli` build (checker `wasm` mode works now): build.delivery "cli", target.os "linux",
  target.arch "x86_64", build.lane_compiled false. `loup run`: build.delivery is not cli/browser. WC rows key the
  Wasm arm on `build.delivery == "cli" or build.delivery == "browser"`.
- web.compiled cannot import core.math (E_COMPILED_IMPORT_SCRIPTED): write helpers.
- Freestanding: seams with asm arms, options.board ([options] in manifest, `--option board=rev-b` verified to boot
  the other arm), freestanding.stack_size == "65536" all work; aarch64 package (value_cases/aarch64 ld + boot)
  builds and llvm-objdump shows the PL011 arm / wfi / msr / mrs cntvct. `={x0}` out constraint OK on aarch64 fs.
- `if const`/arm with float under no_float=true is E_FREESTANDING_FLOAT even when unselected (consistent w/ §1-24.4).
- Portable: seams work in @mode(portable); `target.os == "none"` arm selected by a kit kernel importer;
  an unselected arm's `list` is E_PORTABLE_FEATURE on the host.
- Unselected import-arm modules were each built by forcing selection (--os windows/macos or swapped condition) to
  make sure their bodies compile.
- Hosted aarch64 asm arms (hn-xpl-01 v1/v5) could not be built (no aarch64 sysroot: clang fails on libc headers);
  instruction text verified with `clang --target=aarch64-linux-gnu -c -x assembler`.

## Toolchain problems (repros)
1. `loup-bootstrap build --target native --os windows` (and `--os macos`) on Linux x86-64 writes an x86-64 Linux ELF
   (`file xp`: ELF 64-bit LSB pie executable) whose `target.os` arms are those of Windows; no PE / Mach-O, no error.
   Repro: hd2 in scratch (main.loup + sysinfo.loup seam with `when (target.os == "windows") import sys_win;`), build
   with `--os windows`, run ./xp -> prints the Windows strings on Linux.

2. (minor) Interpreter executing an asm arm selected without build.lane_compiled fails only at run time:
   `Uncaught TypeError: unsupported instruction: InlineAsm` (exit 1) — used as hn-xpl-01-v3 (reject on that text).
3. `loup-bootstrap build --target native --arch aarch64` on this host fails in clang on the C runtime
   (`bits/libc-header-start.h` not found): no aarch64 sysroot; environment, not language.

## Status (ALL DONE, all files 0 problems, no LOUP_SH so no WARN lines)
- host.scripted/xpl.txt: HS-XPL-01 5, HS-XPL-02 7, HS-XPL-03 5 (run 11, reject 6)
- host.dual/xpl.txt: HD-XPL-01 5, HD-XPL-02 5 (run 8, reject 2); HD-XPL-01 binaries built, same output as run
- host.native/xpl.txt: HN-XPL-01..03 5 each (run 12, reject 3); HN-XPL-01 binaries built, same output
- web.scripted/xpl.txt: WS-XPL-01 5 (run 4, reject 1)
- web.compiled/xpl.txt: WC-XPL-01 5 (wasm 3, run 1, reject 1)
- freestanding/xpl.txt: FS-XPL-01 5, FS-XPL-02 5 (fs-boot 6, fs-check 2, fs-reject 2)
- portable/xpl.txt: PT-XPL-01 5 (run 2, fs-boot 2, reject 1)
