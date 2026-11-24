# Idiom rulings: types_data_structures (auditor lc-ownership)

- Index loops vs `enumerate()`: the spec's form is `for ((i, x) in xs.enumerate())` (core §1-6.8, "In loops"),
  but `list.enumerate()` does not run on the checker's toolchain (`type 'list[string]' has no method 'enumerate'`).
  Keep `for (i in 0..xs.length())` where the index is needed; use `for (x in xs)` where it is not.
- Exception text: `e.message` is a property (core §1-18.1, BaseException `message: string`). Never `e.message()`.
- Option/Result methods: snake_case (`is_some`, `is_none`, `is_ok`, `is_err`, `unwrap_or`, `unwrap_err`, and likewise
  `map_err`, `and_then`), per lead ruling R1 (_LEAD-RULINGS.md: the trusted Stage0 rejects the camelCase forms; the spec
  is split). Preferred over test-then-`unwrap()`: `match`, `??`, `?`, unless the row is about `unwrap` itself.
- `safe { }`: required around a `modifier` call on an ordinary (ARC) class instance and around writes to its `pub var`
  fields (compilation §3-2.4.12, E_SAFE_CONTEXT_REQUIRED); not needed for `unique` receivers or structs.
- `xs.remove(0)` as a FIFO: the stdlib has no deque/queue type for scripts (`PriorityQueue[T]` and the shared-memory
  `SharedQueue[T]` only, stdlib §21.3.6); `remove(0)` on a small list is acceptable.
- Collection equality: `==` on `list` / `dict` / `set` is referential identity, deliberately (core §1-5.1, the
  "Collections" bullet: "`[1,2] == [1,2]` is `false` ... Compare contents explicitly"). Rows compare contents
  element-wise (length, then each element / key); comparing `repr(a) == repr(b)` text is replaced. Tuples, structs
  and enums compare structurally (§1-5.1), so `expectEq` on them is fine.
- `global x;` only inside a closure that assigns a module `var` (§1-7.3); removed from module-level functions.
- `main();` wrapper in a host.scripted file: not needed (top-level statements run, §1-2); kept only with a reason.
- Absence is `Option[T]`, not a `-1` / `""` sentinel, where the row's code is otherwise idiomatic.
- Parameters must not be renamed (`givenX`) to dodge a capture collision; rename the top-level binding instead.
- `Thread.spawn` / `spawnWith` inside an `async func` is a compile-time error per runtime §2-1.8.3 ("An async task may not
  call `Thread.spawn` directly"), not enforced by the toolchain. Rows use `spawnBlocking(func() => ...)` (§2-1.9.3), start
  all tasks, then `await` each.
- `is` on an enum variant (`x is E.V`) is a valid variant test and narrows payload access (core §1-9.1 payload-access rule).
- No or-patterns: one pattern per arm (core §1-9.4).
- A field of function type is called directly (`t.render(x)`, `this.producer()`); copying it to a local first
  (`let f = t.render; f(x)`) is not needed (runs on the toolchain; the one exception found is logged in notes).
- Parsing integers/floats from text: `system.text.parseInt` / `parseFloat` (return `Result`), used with `match` or
  `.map_err(...)?`. The `str(s.toInt()) == s` round trip is replaced: it rejects valid input such as "0155", and bare
  `toInt()` turns "abc" into 0 silently.
- JSON produced by a row uses double quotes (a `q = "\""` / `quoted()` helper; i-strings do not process escapes on the
  toolchain), never single-quoted pseudo-JSON.
- Copy-then-modify of a collection is `var out = src; out[k] = v;` / `out.remove(k)` (value semantics, core §1-10.3),
  not a key-by-key rebuild.
- Cost / speed claims ("zero-cost", "cheap", "no overhead", "as fast as", "specialized") are kept only where the spec
  gives them: type aliases do not exist at run time (§1-4.6), so "an alias adds nothing at run time" stands. Generic code
  receives its type arguments at run time on managed lanes and is monomorphized only in freestanding (§1-12), so
  "no run-time type tests / specialized code" claims about generics are rewritten as "no casts needed".
