# Idiom rulings: unsafe_ffi

1. **`e.message`, not `e.message()`.** `message: string` is one of the three base PROPERTIES every
   exception inherits from `BaseException` (core §1-18.1, "Built-in availability": "The three base
   properties `message: string`, `cause: Option[Any]`, and `stackTrace`"). All 135 `e.message()` calls were
   rewritten to `e.message`.
2. **No `func main()` wrapper in a `host.scripted` file.** The mode feature matrix (core §1-2.6, row
   "`main()` entry-point convention") marks `main()` as ✓ only for `host.dual` and `host.native`; a
   scripted file runs its top-level statements. The 514 wrapped scripts were unwrapped (body moved to top
   level, trailing `main();` removed). `func main(): void` stays in `.lphc` / `host.native` files, where it
   is the entry point.
3. **Freestanding files keep `func main()` only as the interpreter's compile check.** Core §1-2.6 marks
   `main()` ✗ for `freestanding` (the image entry is `@entry`, compilation §3-3.5) and the freestanding
   library subset (§3-3.20) has no console output; the interpreter runs a freestanding entry "as the
   compile check of freestanding code" (compilation §3-3.17b, *Hosted lanes*), which is how the
   repository's own `tests/programs/*.lpfree` print. So: a row whose scenario is a hosted program (no board,
   no firmware) and whose point is layout (`@repr`, `size_of`), `extern native` or `unsafe` is written as
   `@mode(host.native)` (`@repr` is valid there, §3-3.10; `extern native` too, core §1-2.6); a row about a
   board keeps `@mode(freestanding)`, and its explanation must not claim the device itself prints.
   `@repr` in `host.scripted` / `host.dual` is itself a compile-time error (`E_REPR_NOT_NATIVE`, §3-3.10), so
   every `@repr` row is `host.native` or `freestanding`.
4. **`is_some()` / `is_ok()` (snake_case), per the lead's ruling R1 (`_LEAD-RULINGS.md`), which overrides this
   file's earlier camelCase ruling: the trusted Stage0 rejects `isSome`/`unwrapOr`. The few rows converted to
   camelCase earlier were converted back. Prefer `match` / `??` over test-then-`unwrap()`; `unwrap()` stays
   where the row is about it.
5. **`const` feature switches use `if const`** (core §1-6.3), not a runtime `if` on a `const`, when the row
   claims the disabled branch costs nothing.
6. **No one-shot `async func run(): Task[void]` wrapper whose only caller is the next line** (agrees with
   standard_library_collections #11): top-level `await` runs in a scripted file. Kept where the wrapper scopes
   two demos with the same local names, or where the body uses `for await` (see notes/unsafe_ffi.md).
7. **`global x;` only inside a closure that assigns a module `var`** (core §1-7.3; agrees with functions_methods,
   control_flow_logic, cargo_tooling); removed from module-level functions.
8. **External text to int: `system.text.parseInt` (a `Result`)**, not `.toInt()` plus a guess at failure
   (agrees with standard_library_collections #10).
9. **Lock cells.** §2-1.8.2's implemented surface binds `Mutex` / `RwLock` with `int` values. Rows choose
   examples where the guarded state IS an integer (a counter, a bitmask, a version), and never explain
   "lock cells hold integers" as the reason for a design.
10. **`??` is for `Option` only** (core §1-5.x: "`?.` and `??` do not interact with `Result[T,E]`", line "use
    `match` or `?`"). A default for a `Result` is `.unwrap_or(d)` (lead ruling R1 spelling) or a `match`.
11. **An `extern native` declaration is written as code, not as a comment.** A row whose subject is a binding is
    `@mode(host.native)` (with `func main()` or `async func main(): Task[void]`), declares the extern for real so
    it type-checks, and calls a clearly labelled stand-in where the C library is not linked (interpreters do not
    execute `extern native`, §2-3.4). Comments are kept only for "rejected in review" counterexamples.
