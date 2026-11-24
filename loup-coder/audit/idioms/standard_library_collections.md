# Idiom rulings: standard_library_collections (auditor lc-functions)

1. Index loops vs `enumerate`. The normative list-method table (core §1-4.1 "Intrinsic methods on `list[T]`",
   ruling LIST-1: "Any other name is a type error") has no `enumerate`; the `items.enumerate()` in the §1-6.8
   destructuring example is not backed by it, and `xs.enumerate()` is `type 'list[string]' has no method
   'enumerate'` on the toolchain. Ruling: `for (i in 0..xs.length())` + `xs[i]` stays where the index is used;
   where only the element is used, write `for (x in xs)`.
2. Option/Result method spelling: **snake_case, per lead ruling R1** (`_LEAD-RULINGS.md`): `is_some`, `is_none`,
   `is_ok`, `is_err`, `unwrap_or`, `unwrap_err` (Stage0 rejects the camelCase forms; §3-2.4 writes `unwrap_or(d)` /
   `unwrap_err()`). Converted category-wide (280+ occurrences, code and prose). List/PQ `isEmpty()` is not covered
   by R1 and stays.
3. Test-then-`unwrap()` (`if (o.is_some()) { … o.unwrap() … }`): rewrite as `match o { Some(v) => …, None => … }`,
   `o ?? d` (Option only, R5), or `?` in a Result function (§1-9.4, §1-5.6, §1-5.7). `unwrap()` stays where the row is about it or
   where absence is a programming error the row explains.
4. `var x: S;` with no initialiser: the spec's form for a default-initialised struct (core §1-10.1.1, "A `var`
   local of struct type declared with no initializer … is default-initialized"), and the only way to make a struct
   whose `buffer[T, N]` fields have no constructor argument. Kept.
5. `xs.remove(0)` as a queue: there is no general deque/queue in the stdlib (only `structures.priority_queue`
   §21.15 and the concurrency `sync.shared.SharedQueue` §21.3.6). `remove(index)` is a list intrinsic (§1-4.1).
   Ruling: fine for a small FIFO; where a row claims O(1) dequeue or performance, use a head index or a ring
   buffer instead, and say so.
6. `safe { }` around `modifier` calls: required on ARC receivers (§3-2.4.12 E_SAFE_CONTEXT_REQUIRED; checked by
   the toolchain). A `safe {}` with no modifier call inside is dead and is removed.
7. `e.message` is a property (§1-18.1, `pub let message: string`). No `e.message()` in this category.
8. `main();` in host.scripted: top-level statements are allowed; a `main` wrapper is kept only when it scopes
   locals captured by closures (needed for `nonlocal`) or the row is about entry points.

9. **Collections are values.** `list` / `dict` / `set` are copied where bound or stored (§1-10.3,
   *Compiler's rule (collection values)*; the runtime MAY share storage copy-on-write, which is permitted, not
   promised, so explanations do not state it as fact). `==` on them is identity by design (§1-5.1, lead ruling
   R2); rows compare contents element-wise or by rendering (`str(a) == str(b)`). Explanations that say "a list is a value, the
   thread/callee gets its own copy" are right; a parameter without a verb is a read-only borrow
   (`E_READS_MUTATION`, Vol 3 §3-2.4.9).
10. **Parse text with `system.text.parseInt` / `parseFloat`, not `.toInt()` / `.toFloat()`,** wherever
   the input is external (env, args, files): the methods return 0 on garbage, the functions return
   `Result` (stdlib §system.text). `.toInt()` stays only where a row demonstrates that pitfall.
11. **No one-shot `async func main()/runAll()` wrapper** whose only caller is the next line: top-level
   `await` (also inside a top-level loop) runs. Keep an async function when the row is about the
   function (it is called several times, passed as a value, or is the API being shown).
12. **Hashing / byte scans of a string** use `for (i in 0..s.byteLength())` with `s.byteAt(i)` (§1-4.1.5,
   the spec's own fnv1a example), not `for (ch in s.chars())` + `ch.byteAt(0)`. `chars()` returns
   `list[string]` (§1-4.1.5), so comparing its items with `"a"` / `"0"` string literals is correct.
13. **Combine per-worker dicts with `system.collections.mergeWith(a, b, f)`** (stdlib system.collections), not a
   hand-written `for ((k, v) in part.entries()) { total[k] = (total.get(k) ?? 0) + v; }` loop; likewise
   `sum` / `min` / `max` / `chunk` / `groupBy` / `distinct` over hand-rolled loops. For list-valued merges,
   give the lambda a declared result (`func(a: list[T], b: list[T]): list[T] { return a + b; }`).
   Disjoint shards copied into one map may stay a plain loop (nothing to combine).
14. **Draining an Option-returning source**: `while (true) { match next() { Some(x) => ..., None => { break; } } }`,
   not `var x = next(); while (x.is_some()) { use(x.unwrap()); x = next(); }`.
15. **Empty set**: `var s: set[T] = {};` or `set[T]()` (core §1-3.8, both run).
16. **Helpers that advance a reader/writer take it as `edits r: ByteReader`** (a plain parameter is a
   read-only borrow: a modifier call on it is E_READS_MUTATION, §3-2.4.9). The `edits` parameter makes the
   function an implicit safe func (§3-2.4.12), so no `safe func` keyword and no inner `safe {}` (agrees with
   functions_methods' ruling).
17. **No `.clone()` to make a copy.** Binding a list/dict to a new `var` already copies it (ruling 9), nested
   rows included; `var sorted = xs;` replaces `xs.clone()` before an in-place sort, and a getter returns its field
   directly. `clone()` (§1-4.1 table) stays only where a row is about the method itself.
18. **Thread captures**: a value captured by a `Thread.spawnWith` closure crosses the thread boundary as a copy
   (Vol 2 §2-1.8.1); explanations say "as a copy", not "captured by value" (closures capture bindings by reference,
   §1-7.3). Class instances are not implicitly Sendable (E_NON_SENDABLE_CAPTURE); a script runs each thread body at
   its spawn site (Vol 2 §2-1.8 preamble), so "global lock" / "interleave" claims are removed.
19. **No `await` inside `safe {}`** (E_SAFE_BLOCK_AWAIT, Vol 3 §3-2.4.12): take/pop in its own safe block, await
   outside it.
20. **No `\t`, `\n` or `\"` inside `i"..."`** on this runner (they come out literally; notes): build such text with a
   plain literal and `+`, or use single quotes in display text.
21. **No `??` / `?.` on a `Result`** (lead ruling R5, §1-5.6: "`?.` and `??` do not interact with
   `Result[T,E]`"). `parseInt` / `parseFloat` / `parse` / `fromHex` / `fromBase64` / `fromBytes` and the json `get*`
   accessors return `Result[…, string]`: default them with `.unwrap_or(d)`, `match`, or `?`. `??` stays for `Option`
   (`env(x) ?? "17"` inside `parseInt(...)` is an Option default and is correct). R5 sweep 2026-11-19: a paren-matched
   scan of all 41 batches (stdlib Result functions plus every row's own `Result`-returning functions, direct calls and
   bindings) found no `??` or `?.` applied to a Result; nothing to change.
