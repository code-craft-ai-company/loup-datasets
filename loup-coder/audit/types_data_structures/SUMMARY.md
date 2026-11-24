# types_data_structures audit summary (auditor lc-ownership, 2026-11-19)

54 batches, 1,601 rows (b0054 has 11). Every batch has a log (`bNNNN.md`) and passes `check_batch.py`.

| | rows |
|---|---|
| ok | 1,011 |
| fixed | 590 |
| flag | 0 |

Fixed rows by check (a row can fail more than one): instruction 92, explanation 220, code 449.

Not counted as fixes: the category-wide Option/Result spelling pass. Rows were first normalised to camelCase, then
moved to snake_case (`is_some`, `is_none`, `is_ok`, `is_err`, `unwrap_or`, `unwrap_err`, `map_err`, `and_then`) to
follow lead ruling R1. That was 165 call sites and backticked mentions in 39 batches. One row's own helper function
named `mapErr` (b0014 bc05c17e) was left as written.

## Recurring problems, most frequent first

The counts are approximate. They come from keyword matches over the log lines, and one log line can match more than
one category.

1. **Crammed code (~217).** Two or more statements on one line, one-line `match` / `if`-chains / spawn-join chains
   inside `println`, and nested one-line loops. These were split, and long chains got named locals or small helper
   functions.
2. **Cost and performance claims with no spec basis (~106).** These were "zero-cost", "zero-overhead", "cheap",
   "costs nothing", "as fast as", "specialized" and "performant" in instructions and explanations. They were rewritten
   as structural statements ("holds just the `int`", "no casts needed"). Two kinds of claim were kept because the spec
   backs them: aliases do not exist at run time (§1-4.6), and freestanding code is monomorphized (§3-3). Claims that
   managed lanes have "no run-time type tests" or "specialized code" for generics were corrected. Generic code receives
   its type arguments at run time there (§1-12).
3. **Unused bindings, imports and dead code (~47).** Examples: `catch (X as e)` with `e` unused, imported aliases or
   types never used, and aliases declared but never used (b0051 be32d4df: `Middleware`).
4. **Test-then-`unwrap` (~46).** This includes `filter(isSome).map(unwrap)` and `isNone() or ...` followed by three
   `unwrap()`s. These became `match`, `??`, or a loop with `match`.
5. **`str(s.toInt()) == s` validation and unchecked `toInt()` (~43).** These were replaced by `system.text.parseInt` /
   `parseFloat` with `match` or `.map_err(...)?`. Two real bugs came out of this:
   - b0039 d743ebde rejected the valid postcode "0155".
   - b0042 a3757830 / b0052 42e1f2bc turned "abc" into 0.
6. **Collection contents compared by `repr` text or `==` (~36).** These now compare element-wise, following §1-5.1
   and lead ruling R2. Tests use small `expectInts` / `expectLines` / `expectList` helpers.
7. **Explanation disagreeing with the code or the recorded output (~36).** Examples:
   - The explanation named `withTiming` and the code has `withLabel`.
   - "A list and a dictionary for fast membership", when the code only had a list.
   - "A pipeline of parse, enrich, score", when the code had no enrich stage.
   - A "top N" helper that returned the smallest values.
   - Bytes said to be "appended to one flat list" while the code rebuilt the list on every call.
8. **Single-quoted pseudo-JSON (~20).** Replaced with double-quoted JSON through a `q` / `quoted()` helper.
9. **`safe {}` misuse (~11).**
   - `safe` blocks inside functions whose `edits` parameter already makes them a safe context (§3-2.4.12, R3). This
     includes three rows in b0005/b0006 that were fixed in a second pass.
   - Missing or extra `safe` around class `modifier` calls.
10. **`givenX` parameter renames (~10).** The parameter got its real name back, and the top-level binding was
    renamed instead.
11. **`-1` / `""` sentinels instead of `Option` (~7).**
12. **An async function calling `Thread.spawn*` (6).** This is forbidden by runtime §2-1.8.3. These rows now use
    `spawnBlocking` (§2-1.9.3) and `await`.
13. **Single cases.** Printed hard-coded conclusions, `global` in module-level functions, a comprehension variable
    shadowing a captured name, and an `unesc` that decoded `C:\p` wrongly (b0054 e0283c5a).

## Idiom rulings (`audit/idioms/types_data_structures.md`)

- Option/Result methods use snake_case (R1), and `match` / `??` / `?` are preferred over test-then-`unwrap`.
- Collection `==` is identity (§1-5.1, R2), so contents are compared element-wise.
- Index loops are kept, because `enumerate()` does not run. `e.message` is a property.
- `safe {}` only where §3-2.4.12 requires it, and never inside an `edits`-parameter function or around `await` (R3).
- `remove(0)` as a FIFO is acceptable.
- `global` only inside closures. No `main()` wrapper in scripted files. `Option` instead of sentinels. No `givenX`
  renames.
- Async code uses `spawnBlocking` rather than `Thread.spawn` (§2-1.8.3).
- `is` is a valid variant test. No or-patterns.
- Function-typed fields are called directly.
- Numbers are parsed with `parseInt` / `parseFloat`. JSON uses double quotes.
- Copy-then-modify of a collection is `var out = src; ...`, not a key-by-key rebuild.
- Cost claims are kept only where the spec gives them.

## Toolchain gaps found or confirmed (details and repros in `notes/types_data_structures.md`)

1. **`list.enumerate()` is missing (core §1-6.8).**
2. **A class that implements only `Iterator[T]`** cannot be used in a `for` loop.
3. **Union-of-structs type-pattern `match` is broken (§1-9.5).**
4. **Hex and octal literal `match` patterns** never match.
5. **Enum values as `dict` keys** create duplicate keys.
6. **Whole floats render without `.0`** (§1-16.4).
7. **A generic struct with a `list[T]` field** cannot be constructed inside a generic function.
8. **i-strings do not process escapes.**
9. **Phantom type arguments are not distinguished by the checker.**
10. **Function-field direct calls** fail when the value comes from a list, a dict / `Option`, or a module-level
    binding.
11. **A value bound from a `?` expression skips the checked `as` narrowing.** `parseInt("300")...?` followed by
    `as uint8` gave `Ok(300)`. Avoided in b0042 a3757830.
12. **`with` on a struct read out of a collection mutates the stored element.** This applies to an element read by
    index, a `let` bound from one, or a loop variable. A scan found one visible case, b0047 4359b8f0, which keeps the
    constructor form. lc-types had logged related cases.
13. **`?` in a function whose return type is a generic `Result` alias** gives `E_PROPAGATE_WRONG_RETURN`. Avoided
    in b0048 5076acdf / c05d741e with `match`, `map` and `and_then`. lc-types had logged it too.
14. **An imported `pub type` alias is "undefined type" in the importing module's signatures** (§1-4.6, "an alias
    across modules"). Rows spell the target type: b0048 95f2e48c / c52a9fc4 / fb8b7031, b0049 1e3eb764.
15. **Spec rules the toolchain does not enforce (rows were fixed by reading).**
    - An async function may not call `Thread.spawn`.
    - No `await` inside `safe {}`.
    - No `safe {}` inside an `edits` function.

The blank-output rows that had been queued for a recheck (b0041 f82371d9, b0049 2c20c002, b0052 5c4b4d79) were
checked. Their blank lines are intended header/body separators.

## Count sweep (2026-11-19)

I checked every count stated before a noun in instructions and explanations (240 hits in 186 rows) against the code and the recorded stdout. Three were wrong, all fixed: b0006 7805225f (instruction), b0013 22af1ca3 and b0019 27ff663f (explanations). The batches were re-checked green, and each affected log has a "count sweep" section.

## R5 sweep (2026-11-19)

No row applies `??` or `?.` to a `Result` in code. The `parseInt(d.get(k) ?? "")` matches (b0021 3a60cd01, b0036 1fd69b98, b0052 42e1f2bc) put `??` on the `Option` from `dict.get`, inside the argument. One explanation said `??` and `?.` work on `Result` (b0007 75f6cf27); it is fixed.
