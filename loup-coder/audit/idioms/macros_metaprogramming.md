# Idiom rulings: macros_metaprogramming

- `var q: S;` (no initialiser) for a struct local, including one with owned `buffer[T, N]` fields: this IS the spec form.
  A struct-typed `var` without an initializer is default-initialized, each field taking its declared default or zero value
  (§1-6.2 "Exception — struct-typed locals", §1-10.1.1; owned buffer fields are zeroed storage of their own, §3-3.17b).
  Keep it where the struct has buffer fields or all-default fields; use a named-argument construction when fields need values.
- String building: a 3+ part `"a" + x + "b"` chain is rewritten to an i-string `i"a{$ x $}b"` (§1-15) when the pieces are
  plain values and no literal needs a backslash escape; a two-part `prefix + value` stays. Inside a `quote`, `+` over splices
  is acceptable (an i-string with `{$ ${p} $}` also works).
- User decorators (§1-7.6): a decorator is a function `func(target, ...args): target-type`; rows apply it explicitly by
  binding the returned value. Rows never put an unknown `@name` on a declaration, and never claim decorators are absent.
- Annotations: only names in the §1-8.8 table carry compiler semantics; decorators target functions, classes and methods
  (§1-7.6), so field-level validation annotations are not a Loup feature.
- Per-build code selection: `const` + `if const` in a single file; in a package, `[options]` + `if const (options.x == ...)`
  + `--option` (§1-13.3). Rows that only show the const form should say where the switch lives in a package.
- `for ((i, x) in xs.enumerate())` (§1-4.x example at core line ~4935) is the spec form for index+element loops, but
  `list.enumerate()` does not run on the toolchain (logged as a gap in notes/macros_metaprogramming.md), so index loops stay.
- Default lookups: `d.get(k) ?? default` (core §1-4 "An Option is not a number" paragraph shows `d.get(k) ?? 0`) replaces
  `if (d.contains(k)) { d[k] } else { default }`.
- Character codes: `s.byteAt(i)` over an index loop, never `char.fromString(ch).unwrap().toInt()` over `chars()`.
- Initialising a fixed-length list: `[0 for _ in 0..n]` instead of a push loop.

## A macro only where a function will not do (§1-17, §1-12)
A row's macro must do something a function cannot: bind a caller-named variable (name splice), return or
throw from the caller, splice a type or a declaration, keep an argument unevaluated (lazy default, debug-only
statement under `if const`), or produce a constant initializer. Where a generic function says the same thing
(`joinAll[T]`), the row uses the function; an instruction that asks for such a macro is rewritten to ask
whether a macro is the right tool.

## Async calls that can fail
Async failures are reported at the `await` (wrap the await, or return `Result`); rows do not wrap the call
that creates the task in its own try/catch or explain that a call "can fail eagerly".

## Byte scans (agrees with standard_library_collections #12)
Hashes, checksums and byte encodings loop `for (i in 0..s.byteLength())` with `s.byteAt(i)` (§1-4.1.5), and a
length prefix is `s.byteLength()`; never `chars()` + `char.fromString(...).toInt()`.

## Option / Result accessor spelling (lead ruling R1, audit/idioms/_LEAD-RULINGS.md)
snake_case: `is_some`, `is_none`, `is_ok`, `is_err`, `unwrap_or`, `unwrap_err`. This category uses only
`unwrap_or` (13 rows) and has no camelCase spelling. Prefer `match` / `??` / `?` over test-then-`unwrap()`.

## Collection equality is identity (§1-5.1 equality rules; agrees with standard_library_collections #9)
`==` on a `list`/`dict`/`set` compares identity (`[1,2] == [1,2]` is `false`), so rows never compare
collections with `==`; they compare element-wise (a helper or a loop) or compare structs/tuples, whose `==`
compares collection fields by elements. Explanations must not promise a one-expression list comparison.

## Type and declaration bodies hold no splice positions (§1-17, compiler's rule (name splices))
"The body of a `class`, `struct`, `enum` or `interface` holds no splice position." A macro may splice the
declared NAME of a type, but not field types, variants or members inside it, even though the toolchain accepts
`pub value: ${T};`. Rows that need a varying field type use a generic type (`struct Envelope[T]`, §1-12).

## R5 (lead): no `??` / `?.` on a `Result` (§1-5.6)
Checked 2026-11-19: every `??` in the category (code and prose, 49 sites) has an `Option` on its left: a `dict.get`, an `Option`-returning macro (b0005 `checked_get!`, b0023 `or_zero!` over `Task[Option[int]]`) or `StackFrame.function: Option[string]` (§1-18 Appendix C). The two `parseInt` sites (b0022 rows at lines 197 and 709) apply `??` to the `get` inside the call and `.unwrap_or` to the `Result`, which is the ruled form. No `?.` anywhere. No Result-holding binding meets `??`. 0 violations.
