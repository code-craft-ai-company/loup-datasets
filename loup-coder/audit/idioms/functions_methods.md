# Idiom rulings: functions_methods (auditor: lc-stdlib)

Rulings are taken from the v1.20 specs. Each one says what this category does and why.

## `safe { }` around `modifier` calls (§3-2.4.11, §3-2.4.12)
- A safe context is REQUIRED for these:
  - calling a `modifier` method on a plain ARC class instance (§3-2.4.11, invariant 2);
  - a direct external write to a `pub var` field of such an instance (§3-2.4.11, "Direct external writes");
  - calling a function declared `safe func` (§3-2.4.12, "both requires and provides a safe context").
- A safe context is NOT required for these:
  - `unique` or `synchronized` receivers (§3-2.4.11);
  - anything inside a `safe func`;
  - anything inside a function with an `edits` parameter, which is an implicit `safe func` (§3-2.4.12, "Implicit `safe func`").
- A `safe {}` that wraps none of the required operations is noise and is removed, for example one around struct updates or reads.
- For value-typed arguments (lists, structs) passed with `edits:`, a wrapper is not added: the spec makes such a function an implicit `safe func`, but the caller-side requirement is listed as not enforced, and the books call `f(edits: xs)` bare.
- Explanations must not claim `safe` is needed for struct methods or for reads.

## `global x;` (§1-7.3, compiler's rule loup#773)
- `global` / `nonlocal` is needed only in a CLOSURE (a lambda or a block-level function) that assigns an outer `var`.
- A module-level function or a method that assigns a module-level `var` needs no `global`, so it is removed there.
- Module-level mutable state is kept only where the row is about it (counters observed by the demo).
- Otherwise state should be a parameter, a field or a returned value.

## Option / Result method spelling
- The core spec writes `unwrap` / `expect` / `unwrapErr` (§1-5.6) and uses `isOk()` in its sealed-class example (§1-8.3.2).
- The scripting book (ch10) and both toolchains accept the snake_case forms (`is_some`, `is_none`, `is_ok`, `is_err`, `unwrap_or`, `unwrap_err`).
- The camelCase forms run on the self-hosted `loup` only; `loup-bootstrap` rejects `Result.isOk()` at run time.
- Ruling: use the snake_case spellings throughout, for consistency with the rest of the dataset (274 `is_some` rows against 7 `isSome` rows).
- Prefer `match`, `??`, `?` and `unwrap_or` over test-then-`unwrap()`. Keep `unwrap()` where the row is about it, or where the value was just proven present in a way `match` would only make noisier.

## `e.message`
- `message` is a property of `BaseException` (§1-18.1: "`message: string`").
- Write `e.message`, never `e.message()`.

## `for (i in 0..xs.length())` + `xs[i]`
- The spec shows `for ((index, item) in items.enumerate())` (§1-6.8 Destructuring, "In loops").
- `list.enumerate()` does not run on the self-hosted toolchain ("type 'list[string]' has no method 'enumerate'"), so an index loop stays and the gap is logged in notes.
- Where the index is unused, rows use `for (x in xs)`.

## `var s: S;` with no initialiser (§1-10.1.1, §1-2.4.7 PSTORE)
- This is the spec's default-initialisation form for struct locals in host.native and freestanding, and its compiler's rule applies it on every lane.
- Accepted for portable-library structs with `buffer[T, N]` fields, where no constructor call can supply the buffer.
- For ordinary structs, prefer a constructor call with named arguments.

## `main();` at the end of a host.scripted file (§1-2)
- Scripts run their top-level statements, so a `main` wrapper needs a reason (for example a row about moving to host.dual).
- Otherwise the statements go at top level; top-level `await` works.
- A named async function (not `main`) is kept where the body uses `for await`, which must sit inside an async function.

## String building
- Use an i-string `i"…{$ x $}…"` where it reads better than `+` chains.
- Exception: i-strings do not process escapes on this toolchain, so text containing `\n` or `\"` keeps plain `"..."` pieces.

## Calling a `safe async func` from a script's top level (§3-2.4.12)
- A `safe func` "requires" a safe context, and `safe {}` may not contain `await` (E_SAFE_BLOCK_AWAIT).
- So the script starts the task inside the block and awaits it after: `var t: Task[T]; safe { t = f(); } await t;`
  (the same form as ownership_borrowing's ruling). `let t: Task[T];` with a deferred assignment is rejected, so `var`.
- Never `safe { await f(); }`, and never a bare top-level `await f();` of a `safe` function.

## Async calls and failures (§2-1.1)
- "Calling an async function starts the task immediately and returns its `Task[T]`": rows may say so.
- A task's failure is rethrown by `await`. Rows must not claim a failure "escapes at the call"; the `await` goes
  inside the `try` that handles it.
- `async func f(): Task[T]` is the canonical annotation, the bare `: T` form means the same; neither is a pitfall.

## Collections are values (§1-10.3 "Compiler's rule (collection values)"), compared by identity (§1-5.1)
- Binding a collection read from elsewhere copies it (`var t = e.tags; t.push(x)` leaves `e` unchanged), so no
  `clone()` is needed before a local edit; `==` on two collections is identity (lead ruling R2).
- `nonlocal` / `global` only for REBINDING a captured variable; `xs.push(...)` / `d[k] = v` on a captured
  collection needs none.
- Calling a function-typed field: `s.run()` works on a `let`, a parameter and `this`; on a `match` payload or a
  `for` element it fails at run time (notes), so those rows bind `let run = s.run;` first, without comment.

## Threads in scripts (§2-1.8 preamble)
- Scripted mode runs each `Thread.spawn` / `spawnWith` body at its spawn site: the API is complete, nothing overlaps.
  Rows say that, not "an interpreter lock"; real parallelism is a `host.native` / `host.dual` property.

## Interfaces are implemented with `implements` (§1-11.1)
- `class C : Base` names a superclass; an interface is named with `implements I`. `class Circle : Shape` for an
  interface `Shape` is wrong and is fixed.

## Calling function values
- A function-typed PARAMETER is called directly (`f(x)`, `await op()`); copying it into a local first is noise.

## Methods that change a field's contents are `modifier` (§3-2.4.11)
- `this.cache[k] = v` and `this.items.push(x)` write a `var` field on `this` (§1-10.3 COLL-2: the write lands in
  the field), so the method is `modifier`; callers that await it are `safe async func`s.
