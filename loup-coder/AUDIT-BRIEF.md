# loup-coder audit brief

You are auditing a category of the loup-coder dataset that ANOTHER agent wrote. You are the only writer of
that category while the audit runs. Read every row; do not sample. `AGENT-BRIEF.md` still applies (output
format, checker, slot limiter, known toolchain bugs, no git, no subagents).

The maintainer's request, verbatim:

> Go back through the data sets and audit them. Look at the prompt to make sure it is applicable to Loup,
> look at the explanation and make sure it was adapted for applicability to Loup, its syntax and semantics.
> Then look at the code output and make sure the code utilizes the best pattern from the Loup language that
> aligns with the solution for the prompt and aligns with the explanation.

The instructions matter most: a model trained on this learns what people ask about Loup and how Loup answers.

## The three checks, per row

Read the source row in `batches/<cat>/bNNNN.json` (the Rust instruction, topic, context and explanation) next
to the Loup row in `out/<cat>/bNNNN.txt`, and the recorded output in `out/<cat>/bNNNN.verify.json`.

### 1. Instruction: is it a question someone would ask about Loup?

Fail it when:
- It asks about something Loup doesn't have, under a Loup name (a borrow checker, lifetimes annotations, a
  crate registry, a trait object vtable, a specific Rust crate's runtime). The Rust topic must have been
  MAPPED to what a Loup programmer does about the same need, not transliterated.
- It still carries the source template's nonsense ("thread-safe doc comments", "performant performance",
  "parallelize dangling references"). The adjective and context are prompts for variety, not requirements:
  if they don't fit the topic, the instruction should use what fits and drop the rest.
- It names an API, keyword, annotation or tool flag that doesn't exist in the v1.20 specs.
- It asks for one thing and the code delivers another.
- It is a vague essay prompt with no concrete situation where the source kind calls for one.
- It drifted so far from the source row's topic that the mapping is lost (the row should still be
  recognisably the Loup counterpart of the Rust topic, or of the nearest thing Loup has).

### 2. Explanation: is it true of Loup?

Fail it when:
- A claim is Rust semantics carried over (moves, borrows, zero-cost abstraction, monomorphisation, `Drop`
  order, `Send`/`Sync`) without the Loup spec saying so. Loup has its own model (ARC, `Sendable`, `modifier`
  / `safe`, `edits` parameters, hard-fail exceptions plus `Result`): the explanation must describe THAT.
- A `§V-N.M` reference doesn't say what the explanation says it does. Open the section and check. Fix or
  drop wrong references; don't leave a citation you haven't read.
- It describes what the program prints or does and the recorded stdout disagrees.
- It claims a cost, a guarantee or a compile-time check the spec doesn't give.
- It explains a workaround as if it were the language's design.
- It doesn't answer the instruction, or explains code that isn't there.

### 3. Code: is it the best Loup pattern for this instruction?

Ask "would a Loup maintainer write it this way?". Fail it when:
- The spec or stdlib has a direct construct and the code hand-rolls it. Look the task up in
  `specs/loup-language-core-v1_20.md` and `specs/loup-stdlib-reference-v1_20.md` before accepting a manual
  version.
- The instruction is about a language feature and the code SIMULATES the feature (parses a string that
  contains Loup source, models a manifest as a dict) when the real feature can be written and run or tested.
  A simulation is right only where the real thing can't run under the checker (a package registry, real
  hardware); the explanation must then say what is real and what is stood in for.
- It is shaped by a toolchain bug (see the bug list in AGENT-BRIEF.md and `notes/*.md`). Bugs must be AVOIDED
  by choosing a different example, never worked around in a way that a reader would copy as idiom.
- It disagrees with the explanation (different names, a different mechanism, a claim the code doesn't show).
- The output doesn't demonstrate the point (prints a hard-coded conclusion instead of a computed one).
- It is crammed onto long one-line bodies, or has dead code, unused imports or unused parameters.
- The wrong execution mode for the scenario (see the embedded rule in AGENT-BRIEF.md).

### Idioms to settle from the spec (found in a pre-scan; check each one yourself, cite the section)

A grep over all 12,000 rows found these splits. For each one that appears in your category, find the
normative form in the spec and make your category consistent with it. Record the ruling (with the section)
in `audit/idioms/<your-category>.md`, and read the other files in `audit/idioms/` before each batch so the
categories agree. If two auditors' rulings disagree, message the lead (`loup-67`) with both citations.

| Pattern | Rows | Question |
|---|---|---|
| `for (i in 0..xs.length())` then `xs[i]` | 799 | The spec has `for ((i, x) in xs.enumerate())` (§1 core, search `enumerate`); no row uses it. Use it wherever an index loop only pairs index with element, IF it runs correctly. |
| `e.message()` | 136 (135 in unsafe_ffi) | The spec makes `message` a property (§1-18.1); 1,394 rows use `e.message`. |
| `.is_some()` / `.isSome()`, `.is_ok()` / `.isOk()` | 274 / 7, 57 / 6 | Which spelling is normative? Is a `match` or `if let`-style form preferred over test-then-`unwrap()`? |
| test-then-`.unwrap()` | 775 rows use `unwrap()` | Prefer `match`, `??`, `?` where they say the same thing. `unwrap` belongs where the row is about it. |
| `safe { }` around `modifier` calls | 1,406 | §3-2.4.11–12 say when a safe context is required. Is every `safe {}` required where it's written, and every `modifier` where it's needed? Is the explanation's account right? |
| `global x;` inside functions | 201 | Is module-level mutable state the best pattern, or should the state be a parameter, a field, or a returned value? |
| `var q: S;` with no initialiser | 98 | Is this the spec's form for a struct with defaulted / `buffer` fields, or a workaround for the constructor bug? |
| `main();` at the end of a `host.scripted` file | 529 (519 in unsafe_ffi) | Scripted files have top-level statements. A `main` wrapper there needs a reason. |
| `xs.remove(0)` as a queue | 165 | Is there a stdlib queue / deque (search the stdlib reference)? |
| `"a" + b + "c"` concatenation | 1,162 | Where an i-string `i"…{$ x $}…"` reads better, use it. |
| source code held in a `"""` string and parsed | 68 (67 in cargo_tooling) | See "simulates the feature" above. |
| "Loup has no … / no equivalent" in the text | 130 | Is the statement true per the spec? Is the row still a useful Loup question? |

These are leads, not verdicts: a pattern can be right in a given row. Add your own as you find them.

## What to do with a finding

Fix it in `out/<cat>/bNNNN.txt` and re-run `python3 -I tools/check_batch.py <cat> bNNNN` until the batch is
ok. Fix the smallest thing that makes the row right: usually the code, or one sentence of the explanation.
Rewrite the instruction only when check 1 fails, and keep it distinct from its neighbours (the checker's
diversity rules still apply). When code changes, re-read the explanation against the NEW recorded stdout.

Never "fix" a row by weakening it into something trivially true. If a row can't be made right (the topic
has no honest Loup counterpart and a nearest-need mapping would duplicate another row), record it as FLAG
with the reason and leave it for the lead.

If a better pattern from the spec doesn't run on the toolchain, don't use it and don't mention why in the row;
log it in `notes/<cat>.md` as a toolchain gap (spec section, minimal repro) and keep the best form that runs.

## The audit log

Write `audit/<cat>/bNNNN.md` when a batch is finished (this is how the lead tracks progress, and how you
resume after a context compaction: a batch with a log file is done):

```
# <cat>/bNNNN  rows: 30  ok: 21  fixed: 8  flag: 1
<source_id first 8> FIXED instruction|explanation|code: <what was wrong> -> <what you changed>
<source_id first 8> FLAG: <why it can't be made right>
```

List only FIXED and FLAG rows; give the counts for all. Be specific ("explanation said §1-9.4 covers
exhaustiveness for ints, it doesn't; cited §1-9.6", not "improved explanation").

Start with any batch of the category that is failing or stale (`.txt` newer than `.verify.json`): re-run
the checker and fix it. Then audit the batches in order.

When the category is done, write `audit/<cat>/SUMMARY.md` (totals per check, the recurring problems in order
of frequency, idiom rulings, toolchain gaps found) and message the lead. Don't message per batch.

An honest "ok" is a valid result, and so is a high fix count. Don't inflate either. The lead will re-audit
a random sample of the rows you marked ok.
