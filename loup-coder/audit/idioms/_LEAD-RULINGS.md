# Lead rulings (override the per-category files)

## R1. Option/Result methods are snake_case: `is_some` `is_none` `is_ok` `is_err` `unwrap_or` `unwrap_err`

Evidence (checked by the lead, 2026-11-19):
- The trusted Stage0 `loup-bootstrap` REJECTS the camelCase forms at type-check
  (`type 'Option[int]' has no method 'isSome'`, same for `unwrapOr`); the self-hosted `loup` accepts both.
  snake_case is the only spelling valid on both toolchains.
- The repo's own Loup programs (tests/programs, source/packages): `.unwrap_or(` 81, `.is_some(` 17,
  `.is_ok(` 1, against `.unwrapOr(` 2 and no `isSome`/`isOk`.
- The spec is split: §3-2.4 (Result payload access) writes `unwrap_err()` / `unwrap_or(d)`; §1-5.6 and
  §1-10.3 write `unwrapErr()` / `unwrapOr(…)`. `isOk()` in §1-8.3.2 is a method of a USER-declared sealed
  class in an example, not the built-in `Result`.

Do not mention the split in any row. The bigger rule stands: prefer `match` / `??` / `?` over
test-then-`unwrap()`.

## R2. `list` / `dict` / `set` `==` is referential identity BY DESIGN (§1-5.1). It is not a toolchain bug.

The lead's earlier bug list was wrong on this point. §1-5.1: "`[1,2] == [1,2]` is `false` … This is deliberate …
Compare contents explicitly (element-wise, or via a helper)". Rows compare collections element-wise (or put
them in a struct or tuple, whose `==` compares held collections by their elements, same section), and MAY
teach the identity rule, citing §1-5.1, where it matters to the question. A row must never rely on `==`
between two collections to compare contents.

## R3. Two `safe` rules the toolchain does not enforce: find them by reading (from the functions_methods audit)

- No `await` inside a `safe {}` block (`E_SAFE_BLOCK_AWAIT`, §3-2.4.12). Start the task inside the block and
  await it after: `var t: Task[T]; safe { t = obj.modifierAsync(); } await t;`, or put the body in a
  `safe async func`.
- No `safe {}` around calls on a `unique class` receiver, or inside a function whose `edits` parameter
  already makes the body a safe context (§3-2.4.11, §3-2.4.12).
The checker passes rows that break either rule, so a green batch proves nothing here.

## R4. "Calling C" rows carry the real call

A row whose source topic or instruction is about calling a C function has the real `extern native`
declaration AND real Loup binding code that calls it (type-checked, not executed: an extern call cannot run
under `loup run`), with a pure-Loup fake behind an interface or `fn` seam for the run, and one sentence in
the explanation saying the fake stands in for the C library. No commented-out calls standing in for code.

## R5. No `??` or `?.` on a `Result` (§1-5.6: "`?.` and `??` do not interact with `Result[T,E]`")

The toolchain accepts `parseInt(s) ?? 0`, the spec does not. `parseInt`, `parseIntBase`, `parseFloat`
(`system.text`) and `system.json`'s `parse` return `Result[…, string]`. (Corrected: the `data.*` parsers
(toml, csv, ini, yaml, xml, query) return the value itself and throw on bad input, so `??` after an
`as?` or `.get` on their result is on an `Option` and is fine.) Write
`parseInt(s).unwrap_or(0)`, a `match`, or `?` in a function that returns `Result`. `??` stays for `Option`
(`d.get(k) ?? default`, `x as? T ?? fallback`). Check variables too: a binding that holds a `Result` must not
meet `??` later.

## R6. Layout follows the spec's examples

- One struct / class / enum member per line; loop, `if`, function and constructor bodies on their own lines;
  a blank line between declarations; 4-space indent; `{$ x $}` with spaces.
- No code line over 120 characters. Wrap a list / dict literal or a call's arguments one element per line;
  wrap a method chain one call per line; continue a long condition on an indented line. An i-string that is
  too long cannot be wrapped: bind the interpolated expressions to named locals first, or build the text
  from two i-strings. Lines inside a `"""` string are data and stay as they are.
- A layout edit must leave the recorded stdout unchanged (timings and stack-frame line numbers aside).
`python3 -I tools/reformat_rows.py list <category>` lists rows with crammed one-line bodies; it does not
find long lines.
