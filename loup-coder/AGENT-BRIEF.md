# loup-coder: agent brief

You are building one category of **loup-coder**, a Loup counterpart to the Hugging Face dataset
`Convence/Rust-Coder` (12,000 rows). Rust-Coder is template-generated: 68 topics × ~10 instruction
templates with an adjective, a context and a verb filled in, and its code column is placeholder junk.
**loup-coder's value is its instructions: they must be good, concrete, accurate for Loup, and diverse.**
Each row also carries a Loup answer (an explanation plus a program that really runs).

Paths below are relative to `datasets/loup-coder/` in the Loup repo
(`/Users/myron/ccai/repos/components/loup`).

## Your input

`batches/<category>/bNNNN.json`: 30 source rows each, sorted by topic then kind. Each row has
`source_id`, `kind`, `category`, `topic`, `adjective`, `context`, `verb`, `rust_instruction`, and
`rust_explanation` (the prose of the Rust explanation).

`kind` is the template the row came from:

| kind | Rust template | what the Loup row must be |
|---|---|---|
| explain_goal | Explain how {T} contributes to Rust's goal of {A} performance. | a conceptual question about how the Loup feature serves a quality goal, answered with prose plus a demonstrating program |
| show_example | Show an example of {V}ing {T} {C}. | a request for a worked example in a concrete scenario |
| explain_concept | Explain the concept of {T} in Rust and provide an {A} example. | a "teach me" request |
| write_snippet | Write a {A} Rust snippet demonstrating {T}. | a coding task with stated requirements |
| best_practices | What are the best practices for {T} when you {V} {C}? | a practices or design-guidance question, answered with a program that shows the practices |
| how_do_you | How do you {V} {T} {C}? | a how-to question |
| unit_test | Create a unit test for a function that uses {T} {C}. | a testing task; the code is a `loup test` file (check `test`) |
| pitfalls | Identify common pitfalls when using {T} and how to avoid them. | a pitfalls question; the program shows the pitfall (caught, or in a comment) and the fix |
| compare | Compare {T} with other {Category} concepts in Rust. | a comparison request; the program contrasts the alternatives side by side |
| relationship | Describe the relationship between {Category} and {T} in the context of memory safety. | a conceptual question about memory safety in Loup |

## Read the explanation first: it is the "what"

`rust_explanation` says more precisely than the instruction **what** the row is about. It comes from
6 sentence frames over the same slots, e.g. "In Rust, {topic} allows for {adjective} control over
system resources. This is particularly useful {context}. Here is a concise way to {verb} it", or
"When you {verb} {topic} {context}, it's important to follow {adjective} patterns". For every row:

1. Read the explanation's claim: what the topic is for, what it gives you ({adjective}), where it
   matters ({context}), and what you do to it ({verb}).
2. Work out the **Loup equivalent**: the Loup feature, idiom or tool that serves that same purpose in
   that same situation. Ground it in the specs and books, not in Rust analogy. Sometimes it's a direct
   counterpart (Rust `Result` → Loup's failure/exception model, or Loup `Result` if the stdlib has one;
   check). Sometimes it's a different mechanism (Rust lifetimes → Loup's ARC and ownership verbs).
   Sometimes the Loup answer is "this whole class of problem doesn't arise, here's why" (dangling
   references). Record it per row in `@@@LOUP_TOPIC`: a short noun phrase naming the Loup concept,
   e.g. `ARC ownership and the move verb`, `capability-gated file access (runtime.fs())`, or
   `Volatile[T] MMIO in freestanding mode`. It becomes the dataset's `topic` column. The original Rust
   topic is kept as `rust_topic`.
3. Write the instruction, explanation and code about that Loup equivalent, carrying the explanation's
   claim over: the Loup explanation should establish the same "what" for Loup, and correct the claim
   honestly where it doesn't hold for Loup.

Keep the mapping consistent within a topic, but you may choose different facets of the Loup
equivalent across rows for diversity. Your notes file holds the topic → Loup-equivalent table.

## What you produce for each row

1. **instruction**: a Loup task. Use the row's slots as a **seed**, not a template. Keep the kind's
   intent, and make the topic's Loup counterpart the subject. Turn the adjective into a real
   requirement (e.g. "memory-efficient" → "without copying the 50k-entry list"). Turn the context into
   a real scenario ("within an embedded system" → a sensor-polling loop with a fixed buffer). Make
   the verb the action.
   - **Concrete and self-contained**: a named domain, specific data or behaviour, constraints. A
     developer should be able to act on it as asked.
   - **Diverse.** Vary the form: imperative tasks, questions, "my code does X, why?" bug reports, code
     review requests, refactoring requests that paste a short Loup snippet, design questions, user
     stories, test-writing requests, explain-like-I'm-new requests. Vary the length from one sentence to
     a short paragraph, and vary the persona and the domain (finance, games, embedded, compilers,
     logistics, science, web, CLI tools, healthcare, and so on). Never reuse a sentence frame you
     already used in this category. The checker rejects exact or near duplicates (word-trigram
     Jaccard ≥ 0.6) and any 4-word opening that exceeds 4% of the category's rows.
   - Never say "Rust" in the instruction. It is a Loup dataset. The checker rejects it.
   - **Honest mapping.** Some Rust topics have no direct Loup analogue: lifetimes, `unsafe`, Cargo,
     `macro_rules!`, Tokio, PhantomData, Send/Sync and so on. Find what Loup actually does in that
     space and ask about that, e.g. ARC and ownership verbs, the capability system, freestanding mode
     and `Volatile[T]`, Loup packages and manifests, Loup macros/templates, Loup async and structured
     concurrency. Never invent a Loup feature to match Rust. Record your mapping decisions in your
     notes file.
2. **explanation**: the answer prose, 3–8 sentences (more for compare and pitfalls). Read
   `rust_explanation` to see what the row is about, then explain how Loup does the same thing and what
   the program shows. Cite spec sections (`§V-N.M`) where they help. Only say true things about Loup.
3. **code**: a runnable, idiomatic Loup program that answers the instruction, usually 15–80 lines. It
   prints observable output (or, for `test`, asserts). Each row's program must really differ from the
   others, not be a copy with renamed identifiers. Start scripted programs with `@mode(host.scripted)`.

## Output format and the checker

Write `out/<category>/bNNNN.txt` (same batch number) in this delimited format, one block per input
row, every `source_id` exactly once:

```
@@@ROW <source_id>
@@@LOUP_TOPIC <the Loup equivalent of the Rust topic, a short noun phrase>
@@@CHECK run
@@@INSTRUCTION
<instruction text>
@@@EXPLANATION
<explanation text>
@@@CODE
<Loup program>
@@@END
```

Optional header lines, placed before `@@@INSTRUCTION`:
- `@@@EXT lphc`: the file extension (default `lpscr`; also `lphc` and `loup`).
- `@@@EXPECT_EXIT 1`: for a program that deliberately ends with an uncaught failure.
- `@@@TEST_NAME word`: for `@@@CHECK test`, names the file `<word>_test.<ext>`.
- `@@@NO_CHECK_REASON ...`: required with `@@@CHECK none`.

Check modes:
- `run`: `target/loup-units/loup run` (the self-hosted toolchain). This is the default; prefer it.
- `test`: `loup test --strict` on a directory holding just this file. It must report `1 passed, 0 failed`.
  Write arg-less `func test_*()` functions using `from debug.assert import (expect, expectEq, expectThrows, ...)`.
- `bootstrap-run`: `target/release/loup-bootstrap run`. Use it only when the self-hosted `loup run` lacks
  something the bootstrap supports.
- `none`: only for things that can't run as a script (a package manifest, freestanding, C linking).
  Give a reason. The cap is 10% of the category; prefer finding a runnable demonstration.

Then run:

```
python3 -I tools/check_batch.py <category> bNNNN
```

The checker parses the `.txt` into `bNNNN.json`, stages and runs every program, checks the schema
and diversity, and writes `bNNNN.verify.json`. Fix every problem it reports and rerun until it
reports `0 problem(s)`. Only then move to the next batch. A batch is done when its
`bNNNN.verify.json` has `"ok": true`. On resume, skip the batches that are done.

## Learning Loup (do this first; never guess syntax)

Loup is this repo's language. You don't know it from training. Learn it from:
- `loup-books/loup-scripting/ch01…ch19` (the best starting point), plus `loup-books/loup-native`
  and `loup-books/loup-freestanding` for the low-level topics.
- `specs/loup-language-core-v1_20.md` (Vol 1), `-runtime-` (Vol 2: async, actors, threads, FFI,
  capabilities), `-compilation-` (Vol 3: native, ARC, freestanding, Volatile), `-data-` (Vol 4),
  `specs/loup-stdlib-reference-v1_20.md`, `specs/loup-packages-reference-v1_12.md`, and
  `specs/loup-testing-reference-v1_10.md`. Grep them; don't read them whole.
- Working programs with golden output: `samples/`, `tests/programs/lang/*.lpscr` + `.out`, the
  `*_test.lpscr` files under `source/stdloup/` and `source/packages/`, and the stdlib sources in
  `source/stdloup/`.

The spec describes some things the toolchain doesn't implement yet. A program counts only if it
runs. Experiment in your own scratch directory (below) before writing a batch.

Keep `notes/<category>.md` (create it) up to date. It holds your verified-syntax cheat sheet, your
Rust-topic → Loup-concept mapping table, the domains and sentence frames you've used, and any
toolchain bugs you hit. It survives context compaction, so re-read it whenever you resume.

## Embedded and firmware rows: a portable library plus a host harness

`host.scripted` is the interpreter mode for scripts and tools on a hosted OS (§1-2.4). It is **not**
how Loup firmware is written. Device code is `@mode(freestanding)` (§3-3), and logic shared between
the device and host tests is a **`@mode(portable)` library** (§1-2.4.7): written once, compiled in
the importer's mode, so the same source runs in a `host.scripted` harness, under `loup test`, and in a
freestanding image. The toolchain enforces the PORTABLE-SUBSET (`E_PORTABLE_FEATURE`), so a passing
check means the library really is firmware-ready.

**Rule (the checker enforces it).** A row whose source context is "within an embedded system", or
whose instruction is about firmware, an MCU, bare metal, EEPROM, ISRs or an embedded device, must
use one of these:
1. **Portable library + harness (the default).** Put the device logic in `@@@LIB` (a `@mode(portable)`
   module, saved as `<@@@LIB_NAME>.loup`). `@@@CODE` is then a `host.scripted` harness, or a
   `*_test` file for `check test`, that does `from <name> import (...)` and prints or asserts.
2. **`@mode(freestanding)` code** when the point is `@entry`, MMIO `Volatile[T]`, interrupts or boot.
   It can't run here, so use `check none` with a reason; the 10% cap applies.
3. **`@@@HOST_SIDE <reason>`** only when the task genuinely is host-side tooling for embedded work,
   e.g. a CLI that flashes boards or parses device logs on a workstation. Then plain host code is right.
   The instruction must make that clear.

**What the PORTABLE-SUBSET allows** (§1-2.4.7; read the table there before writing a library):
integers, `bool`, `char`; structs, enums with payloads, `match`, `Option`, `Result`, tuples; generics,
operator methods, function values and closures; read-only `string` (literals, `length()`,
`byteLength()`, `byteAt(i)`, `==`); `buffer[T, N]` fields of a struct or `unique class` for storage;
module-level `let` constants and `const`; `defer`, and `with` over `Scoped[T]`. **Not allowed:**
floats (use fixed-point integer units), `list`/`dict`/`set`, string concatenation or interpolation,
`for` over a string, module-level `var`, top-level statements or `main()`, `del`, interface-typed
values (dispatch by enum + `match`), and importing any non-portable module. Errors are therefore
enum values, not formatted strings; the harness formats them for printing.

Worked example (`functions_methods` b0001 row `1bd90250…`, rewritten):

```
@@@ROW 1bd90250-08ce-5185-884c-b93d8417b22e
@@@LOUP_TOPIC validating static factory in a portable driver library
@@@LIB_NAME thermistor
@@@CHECK run
@@@INSTRUCTION
Firmware story: as the developer of a thermistor driver, I need a `Calibration.fromRaw(offsetMilliC, gainPpm)` factory ...
@@@EXPLANATION
... The driver logic is a @mode(portable) module, so the same source is compiled into the freestanding
firmware image and into this host harness (§1-2.4.7). Errors are an enum, because the portable subset
has no string formatting ...
@@@LIB
@mode(portable)
pub enum CalError { OffsetOutOfRange(int), GainOutOfRange(int) }
pub struct Calibration {
    pub let offsetMilliC: int;
    pub let gainPpm: int;
    pub static func fromRaw(offsetMilliC: int, gainPpm: int): Result[Calibration, CalError] { ... }
    pub func apply(rawMilliC: int): int { return rawMilliC * this.gainPpm // 1000000 + this.offsetMilliC; }
}
@@@CODE
@mode(host.scripted)
from thermistor import (Calibration, CalError);
let images = [(-250, 1002000), (9000, 1000000), (0, 50)];
for ((offset, gain) in images) {
    match Calibration.fromRaw(offset, gain) {
        Ok(cal) => println(i"21500 raw -> {$ cal.apply(21500) $} m°C"),
        Err(CalError.OffsetOutOfRange(v)) => println(i"rejected offset {$ v $}"),
        Err(CalError.GainOutOfRange(v)) => println(i"rejected gain {$ v $}"),
    }
}
@@@END
```

The explanation should say why the code is split: the library is the firmware code, and the harness
exists to exercise it on the host. Don't apologise for the subset; present it as the design.

## Known toolchain bugs (work around them; never teach the wrong behaviour)

Rows teach the language as the spec defines it. Never let an instruction, explanation or program
present a toolchain bug as Loup behaviour, or mention toolchain versions, bugs or "limitations".
Just avoid the construct.

- A closure that captures a function **parameter** resolves to a module-level binding of the same name
  instead, silently, on both `loup run` and `loup-bootstrap`: with
  `func mk(name: string): fn(): string { return func(): string => name; }` and a top-level
  `let name = "GLOBAL"`, `mk("param")()` returns `"GLOBAL"`. Never give a top-level binding the same
  name as a parameter that a closure captures.
- **`match` on a tuple of enum variants silently takes the first arm** on the self-hosted `loup run`
  (`match (a, b) { (E.X, F.Y) => … (E.Z, F.W) => … }` always runs the first arm; `loup-bootstrap`
  rejects it). The checker cannot catch this. Use nested `match`es, or match one enum and test the
  other inside the arm.
- NOT a bug (corrected): `[1, 2] == [1, 2]` is `false` by design. §1-5.1 gives `list` / `dict` / `set`
  referential identity. Compare contents element by element; a row may teach this rule, citing §1-5.1.
- `for (ch in s.chars())` yields 1-character strings, so `ch.toInt()` is 0 for letters. Use
  `s.byteAt(i)` for codes.
- Many more are listed in the other categories' `notes/*.md` files. In particular,
  `notes/standard_library_collections.md` (finished) lists parse gaps (`in`, `?.`, `r"..."`,
  `readLine`), stdlib name collisions (`parse`/`stringify` across toml, json and csv), comprehension
  scoping, aliasing of comprehension lists, and dict/set keys compared by identity. Grep them before
  you build on a construct.
- Under heavy machine load, `loup run` is slow and may hit a transient `read_text failed …
  .loup-pkg-scan…` error. The checker retries these once.

## Running Loup: always through the slot limiter

Ten agents share a 10-core machine, and every `loup` run starts many shell subprocesses. Unthrottled,
the machine thrashes: a 0.2s run takes 45s+. **Never invoke `loup`, `loup-bootstrap` or `loup test`
directly, and never write your own parallel runner.** For every experiment use:

```
python3 -I datasets/loup-coder/tools/loupslot.py run <file.lpscr>        # or bootstrap-run <file>, test <dir>
```

It waits for one of 8 machine-wide slots, then runs. The checker uses the same slots, so its
timeout (120s) counts only the run itself, not the wait. Don't spawn subagents. Prefer fewer, larger
experiments: one scratch file that exercises several constructs beats ten tiny runs.

## Rules

- Write only inside `datasets/loup-coder/out/<category>/`, `datasets/loup-coder/notes/<category>.md`
  and your scratch directory. Don't edit `tools/`, `batches/`, other categories, or anything else in
  the repo. No git commands.
- Scratch: `/private/tmp/claude-501/-Users-myron-ccai-repos-components-loup/fe58d1a5-4279-4bce-b125-5924ca351eb7/scratchpad/<category>/`.
- Other agents run the toolchain at the same time; that's fine.
- If you hit a real toolchain bug, note it in your notes file, work around it, and keep going.
- Work through every batch of your category. When you're done, or if you must stop, end with a short
  report: the batches done and not done, the check-mode counts, your topic-mapping table, and the
  toolchain bugs found.
