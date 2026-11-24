# Idiom rulings: ownership_borrowing

Auditor: lc-types (now the only writer of ownership_borrowing). Every ruling cites the section it rests on.

## safe {} / modifier (§3-2.4.11, §3-2.4.12)
- A safe context is REQUIRED only for: a `modifier` method call on a plain ARC class instance; a direct
  external write to a `pub var` field of a plain ARC class instance (both §3-2.4.11); a call of a `safe func`
  (explicit, or implicit through an `edits` parameter / `requires edits(...)`) (§3-2.4.12).
- NOT required: struct methods (structs never take `modifier`, `E_MODIFIER_ON_STRUCT`, §3-2.4.11); `unique`
  receivers; `synchronized` receivers (§3-2.4.11, §3-2.4.13); non-modifier calls; reads.
- Inside a function or method with an `edits` parameter the body is already a safe context (implicit
  `safe func`, §3-2.4.12), so no `safe {}` is needed there.
- Ruling: a `safe {}` that wraps none of the required cases is removed. A `safe {}` is kept tight around
  the statements that need it; wrapping a whole script "to be safe" is not the idiom. Explanations must
  describe it as shared-XOR-mutable enforcement over plain ARC instances (§3-2.4.12), never as Rust's
  borrow checker.
- A `safe {}` block may not contain `await` (E_SAFE_BLOCK_AWAIT, §3-2.4.12; NOT reported by the toolchain, so
  the checker cannot catch it). Async code that calls modifiers goes in a `safe async func`; the top level
  anchors it with `safe { t = f(edits: x); }` and awaits `t` after the block. Mutation that must be shared
  across awaits, threads or callbacks is a `synchronized` class (§3-2.4.13).

## Ownership vocabulary (§3-2.4.9, §3-2.4.7, §1-8.11, §1-10.3)
- Parameter verbs: `reads` (default, may be omitted), `edits`, `takes`, `shares`; call sites must write
  `edits:` / `takes:` / `shares:` (E_VERB_REQUIRED). `takes` consumes the caller's binding
  (E_USE_AFTER_TAKE). These are Loup's counterparts of Rust's &T / &mut T / move / Rc clone.
- Structs, enums, tuples and primitives are values, copied on assignment (§1-10.3); class instances are ARC
  references (§3-2.4). Structs with `unique` fields are move-only (§1-10.3.2).
- Loup DOES have lifetime parameters (`lifetime ~name`, `borrow[~name]`, §1-10.11, §1-12.1, §3-2.4.2),
  `unowned[~name]` (§3-2.4.3), `weak` (§3-2.4) and `unique` (§3-2.4.7). A row saying "Loup has no
  lifetimes / no borrow checker / no moves" is false and gets fixed; the right statement is what Loup's
  form is and where it applies.

## Option / Result accessors (§1-5.6, §3-2.4 Compiler's rule (`Result` payload access))
- Spelling as the toolchain and §3-2.4 use it: `is_some()`, `is_none()`, `is_ok()`, `is_err()`,
  `unwrap()`, `unwrap_err()`, `unwrap_or(d)`, `expect(msg)`.
- Prefer `match`, `??` (§1-5.6) or `?` (§1-5.7) over test-then-`unwrap()` when they say the same thing.

## Exceptions (§1-18.1)
- `e.message` is a property, not `e.message()`.

## Loops (§1-6.4; `enumerate` shown in §1-6.8 / core examples)
- `for ((i, x) in xs.enumerate())` where an index loop only pairs index with element, if it runs.

## global (§1-6.x Compiler's rule loup#773)
- `global x` is required only inside a closure (lambda or nested function); a module-level function
  assigning a module `var` needs none. A `global` in a module-level function is removed. Where module state
  is incidental, prefer a parameter, a field or a returned value.

## Queues
- No stdlib deque exists (stdlib reference has `SharedQueue[T]` for shared memory and
  `structures.priority_queue`). `xs.remove(0)` / slicing as a small FIFO is acceptable.

## del and Finalizable (§1-6.11, §1-8.9)
- `del expr;` requires `expr` to implement `Finalizable` (E_DEL_NOT_FINALIZABLE, §1-6.11); conformance is nominal,
  so a class that is `del`-ed declares `implements Finalizable` and `pub func finalize(): void`. The toolchain
  does not report E_DEL_NOT_FINALIZABLE, so the checker cannot catch a missing declaration; every row with
  `del` is fixed by hand.
- `del` calls `finalize()` immediately, then unbinds the name (E_USE_AFTER_DEL on later use); calling `del`
  again on an already-finalized object calls `finalize()` again, so implementations should be idempotent.

## Equality (§1-5.x "Equality operators", core lines on Tuples/Collections/Classes)
- `==` on a class instance compares identity unless it implements `Equatable[T]`; on `list`/`dict`/`set` it is
  referential identity BY DESIGN (compare contents via `join`, `repr` or element loops). Rows saying so are right.
- §1-8.1.1 gives classes the same ARC-equivalent contract in every mode (lifetime by reference count,
  `finalize()` at last release, cycles need `weak`), so "ARC" explanations in host.scripted rows are correct.

## More safe / modifier rulings (from b0019–b0022)
- A function or method with an `edits` parameter is a safe context, async ones included (§3-2.4.12 "Implicit
  `safe func`"): no `safe {}` inside it. But CALLING it with an ARC class argument `edits:` needs a safe context
  at the call site (E_SAFE_CONTEXT_REQUIRED, §3-2.4.12 table; the toolchain does not report it for top-level calls).
  For an async callee: `var t: Task[T]; safe { t = f(edits: x); } await t;`.
- Lambdas with an `edits` parameter are not treated as safe contexts by the toolchain (the spec rule names functions
  and methods), so they keep an inner `safe {}`.
- A method that calls a mutating collection method on a `var` field (`this.items.push(x)`) changes the object, so it
  is `modifier`, private helpers included (§3-2.4.11). The toolchain does not report this; fixed by hand.
- `synchronized` is §3-2.4.13, not §3-2.4.12; `spawnBlocking` / E_BLOCKING_CAPTURE is §2-1.9.3; `await group` is
  §2-1.2; async iterators / `for await` §2-1.4.
- Bit manipulation uses `<<`, `>>`, `&`, `|`, `^`, `bnot` (§1-5.1), not power-of-two loops with `//` and `%`.
- Tuples in loops are destructured: `for ((a, b) in pairs)`, not `p.0` / `p.1`.

## unique class bindings (§1-8.11 "Construction"; mode table §1-2.6 line "unique let / unique var / unique class")
- A `unique class` instance is bound only with `unique let` / `unique var`; a plain `let` / `var` binding of one is
  E_UNIQUE_CLASS_ARC_BINDING. This covers constructor results, results of functions returning the unique type, and
  re-bindings that move one (`unique let b = a`). The toolchain does not report the plain-`let` form, so the checker
  cannot catch it; ownership_borrowing fixed it in every row (134 rows, a mechanical `unique ` prefix, re-checked).
  Every category with portable `unique class` device libraries (types_data_structures above all) has the same
  plain-`let` bindings in its harnesses.
- §1-2.6 lists `unique class` as available in all modes; the toolchain rejects a `unique class` DECLARED in a
  host.scripted file ("only valid in @mode(native) or @mode(freestanding)"). Declared in a portable library and bound
  with `unique let` in a host.scripted harness it runs. Rows keep scripted single-owner examples on `unique let` over
  a plain class and never claim the restriction.
- `takes` parameters are the callee's own value (§1-10.3 compiler rule on returns): a builder step updates and
  returns its `takes` parameter directly; copying it first (`var req = r;`) is the anti-pattern.
- When an async `edits` call can throw, the anchored start `safe { t = f(edits: x); }` goes inside the same `try` as
  `await t` (the task may raise before its first suspension).
- A move out of a `unique let` goes into another `unique let` (`unique let b = a`, §3-2.4.7), never a plain `let`.

## Cleanup classes (§1-6.6, §1-6.9, §1-6.11, §1-8.9, core "modifier func finalize() and safe contexts")
- `try`/`finally` is §1-6.9; §1-6.5 is `defer`. (12 rows cited §1-6.5 for `finally`; all fixed.)
- A `close()` / `finalize()` that changes fields (directly or through a private helper) is a `pub modifier func`, and calls
  the helper directly; wrapping the call in `safe {}` inside a non-modifier is the anti-pattern. `with` calls a modifier
  `close()` without ceremony and `del` needs no `safe` around it; an explicit `x.close()` on a plain ARC instance goes in `safe`.
- A class that has both is `implements Closeable, Finalizable`.
- i-strings carry no backslash escapes on the toolchain: a newline or tab is a plain `"\n"` / `"\t"` literal joined with `+`,
  never `i"…\n"`. (Concatenation that exists only for this reason is left as is.)
