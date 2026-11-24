#!/usr/bin/env python3
"""
    Check one loup-coder output batch: schema, running every program, and instruction diversity.

    Usage: python3 -I datasets/loup-coder/tools/check_batch.py <category_slug> <batch_name>
      e.g. python3 -I datasets/loup-coder/tools/check_batch.py error_handling b0003

    Reads  batches/<category>/<batch>.json      (the input rows)
           out/<category>/<batch>.txt           (the agent's rows, delimited text; see parse_text_batch)
           or out/<category>/<batch>.json       (the agent's rows as JSON; regenerated from .txt when present)
    Writes out/<category>/code/<source_id>.<ext> (or tests/<source_id>/<name>_test.<ext>)
           out/<category>/<batch>.verify.json    (per-row result)
    Exit code 0 only when every row passes and no diversity error is found.
"""

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from loupslot import (command_for, run_in_slot)  # noqa: E402
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))
LOUP_UNITS = os.path.join(REPO, "target", "loup-units")
LOUP = os.path.join(LOUP_UNITS, "loup")
LOUP_BOOTSTRAP = os.path.join(REPO, "target", "release", "loup-bootstrap")
TIMEOUT_SECONDS = 120
TRANSIENT_MARKERS = ["TIMEOUT after", "read_text failed", ".loup-pkg-scan"]
CHECK_MODES = ["run", "test", "bootstrap-run", "none"]
EXTENSIONS = ["lpscr", "lphc", "loup"]
REQUIRED_FIELDS = ["source_id", "loup_topic", "instruction", "explanation", "code", "check"]
OPENING_WORDS = 4
OPENING_SHARE_LIMIT = 0.04
NEAR_DUP_JACCARD = 0.6
NONE_SHARE_LIMIT = 0.10
FIRMWARE_WORDS = (r"\bfirmware\b|\bmicrocontroller|\bMCU\b|bare[- ]metal|\bEEPROM\b|\binterrupt (?:handler|service)"
                  r"|\bISR\b|\bembedded (?:device|target|board|system|controller)|\bon[- ]device\b")
TOOLCHAIN_TALK = [
    r"\b(?:loup\s+)?v?1\.(?:2[1-9]|3\d)\b(?!\.)",  # spec v1.20 stays allowed
    r"self-hosted",
    r"loup-bootstrap",
    r"bootstrap toolchain",
    r"(?:current|today's|this) (?:loup )?(?:toolchain|implementation|compiler|interpreter)",
    r"toolchain (?:does not|doesn't|never|cannot|can't|lacks|ignores|only)",
    r"not yet (?:implemented|supported|checked|generated|enforced)",
    r"(?:does not|doesn't) yet",
    r"known (?:bug|issue|limitation)",
    r"\bbug in (?:loup|the)",
    r"\b(?:until|once)\b[^.;:\n]{0,40}(?:`[^`]+`|\bLoup\b|\bsupport\b|\bthe (?:language|compiler|runtime|stdlib)\b)[^.;:\n]{0,30}\b(?:ships?|lands?)\b",
]


def load_json(path: str) -> object:
    """
        Load a JSON file.

        :param path: The file path.

        :returns: The parsed value.
    """
    with open(path) as handle:
        rtnval = json.load(handle)
    return rtnval


def words_of(text: str) -> list:
    """
        Lowercase word tokens of a text.

        :param text: The text.

        :returns: The list of words.
    """
    lowered = text.lower()
    rtnval = re.findall(r"[a-z0-9_]+", lowered)
    return rtnval


def trigrams(text: str) -> set:
    """
        The set of word trigrams of a text.

        :param text: The text.

        :returns: The set of 3-word tuples.
    """
    words = words_of(text=text)
    rtnval = set()
    for index in range(0, len(words) - 2):
        gram = (words[index], words[index + 1], words[index + 2])
        rtnval.add(gram)
    return rtnval


def jaccard(left: set, right: set) -> float:
    """
        Jaccard similarity of two sets.

        :param left: The first set.
        :param right: The second set.

        :returns: |intersection| / |union|, 0.0 when both are empty.
    """
    union = left | right
    if len(union) == 0:
        rtnval = 0.0
        return rtnval
    intersection = left & right
    rtnval = len(intersection) / len(union)
    return rtnval


def stage_program(category_dir: str, row: dict) -> str:
    """
        Write a row's code to disk where its check mode expects it.

        :param category_dir: out/<category>.
        :param row: The agent row.

        :returns: The path of the written program.
    """
    ext = row.get("ext", "lpscr")
    source_id = row["source_id"]
    lib = row.get("lib", "")
    if len(lib.strip()) > 0 and row["check"] != "test":
        row_dir = os.path.join(category_dir, "multi", source_id)
        if os.path.isdir(row_dir):
            shutil.rmtree(row_dir)
        os.makedirs(row_dir)
        lib_path = os.path.join(row_dir, row["lib_name"] + ".loup")
        with open(lib_path, "w") as handle:
            handle.write(lib)
            if not lib.endswith("\n"):
                handle.write("\n")
        path = os.path.join(row_dir, "main.{}".format(ext))
        with open(path, "w") as handle:
            handle.write(row["code"])
            if not row["code"].endswith("\n"):
                handle.write("\n")
        return path
    if row["check"] == "test":
        test_dir = os.path.join(category_dir, "tests", source_id)
        if os.path.isdir(test_dir):
            shutil.rmtree(test_dir)
        os.makedirs(test_dir)
        test_name = row.get("test_name", "case")
        path = os.path.join(test_dir, "{}_test.{}".format(test_name, ext))
        if len(lib.strip()) > 0:
            lib_path = os.path.join(test_dir, row["lib_name"] + ".loup")
            with open(lib_path, "w") as handle:
                handle.write(lib)
                if not lib.endswith("\n"):
                    handle.write("\n")
    else:
        code_dir = os.path.join(category_dir, "code")
        os.makedirs(code_dir, exist_ok=True)
        path = os.path.join(code_dir, "{}.{}".format(source_id, ext))
    with open(path, "w") as handle:
        handle.write(row["code"])
        if not row["code"].endswith("\n"):
            handle.write("\n")
    return path


def run_program(row: dict, path: str) -> dict:
    """
        Run one staged program per its check mode.

        :param row: The agent row.
        :param path: The staged program path.

        :returns: A result dict with ok, exit, stdout, stderr.
    """
    mode = row["check"]
    expect_exit = row.get("expect_exit", 0)
    if mode == "none":
        rtnval = {"ok": True, "mode": mode, "exit": None, "stdout": "", "stderr": "", "reason": row.get("no_check_reason", "")}
        return rtnval
    target = os.path.dirname(path) if mode == "test" else path
    command = command_for(mode=mode, path=target)
    try:
        completed = run_in_slot(command=command, cwd=os.path.dirname(path), timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        rtnval = {"ok": False, "mode": mode, "exit": None, "stdout": "", "stderr": "TIMEOUT after {}s".format(TIMEOUT_SECONDS)}
        return rtnval
    ok = completed.returncode == expect_exit
    if mode == "test":
        ok = completed.returncode == 0 and " 0 failed" in completed.stdout and "1 passed" in completed.stdout
    rtnval = {
        "ok": ok,
        "mode": mode,
        "exit": completed.returncode,
        "stdout": completed.stdout[-4000:],
        "stderr": completed.stderr[-4000:],
    }
    return rtnval


def first_mode(source: str) -> str:
    """
        The mode named by a source's @mode(...) directive.

        :param source: Loup source text.

        :returns: The mode string, or "" when there is no directive.
    """
    found = re.search(r"@mode\(\s*([a-z.]+)\s*\)", source)
    if found is None:
        rtnval = ""
        return rtnval
    rtnval = found.group(1)
    return rtnval


def embedded_errors(row: dict, source: dict) -> list:
    """
        Embedded and firmware rows must ship device code: a portable library (or freestanding code),
        not a host.scripted script. A row about genuinely host-side tooling says so with HOST_SIDE.

        :param row: The agent row.
        :param source: The input row (for its context slot).

        :returns: A list of error strings.
    """
    errors = []
    is_embedded = source.get("context", "") == "within an embedded system"
    firmware_words = re.search(FIRMWARE_WORDS, row["instruction"], flags=re.IGNORECASE)
    if not is_embedded and firmware_words is None:
        return errors
    if len(row.get("host_side", "").strip()) > 0:
        return errors
    lib = row.get("lib", "")
    if len(lib.strip()) > 0:
        return errors
    code_mode = first_mode(source=row["code"])
    if code_mode == "freestanding":
        return errors
    why = "the context is 'within an embedded system'"
    if firmware_words is not None:
        why = "the instruction mentions '{}'".format(firmware_words.group(0))
    errors.append("{}: device code must be a @mode(portable) library (@@@LIB_NAME / @@@LIB) imported by the "
                  "harness, or @mode(freestanding) code; a host.scripted script is not firmware. If the task "
                  "really is a host-side tool, say so with @@@HOST_SIDE <reason>".format(why))
    return errors


def lib_errors(row: dict) -> list:
    """
        Check a row's optional portable library.

        :param row: The agent row.

        :returns: A list of error strings.
    """
    errors = []
    lib = row.get("lib", "")
    lib_name = row.get("lib_name", "")
    if len(lib.strip()) == 0 and len(lib_name) == 0:
        return errors
    if len(lib.strip()) == 0:
        errors.append("@@@LIB_NAME given without a @@@LIB block")
        return errors
    if re.match(r"^[a-z][a-z0-9]*$", lib_name) is None:
        errors.append("@@@LIB_NAME must be a lowercase identifier without underscores, e.g. 'thermistor'")
        return errors
    if first_mode(source=lib) != "portable":
        errors.append("the @@@LIB module must declare @mode(portable)")
    imports = re.search(r"\bfrom\s+" + lib_name + r"\s+import\b", row["code"])
    if imports is None:
        errors.append("the harness code must import from '{}'".format(lib_name))
    return errors


def schema_errors(row: dict) -> list:
    """
        List schema problems of an agent row.

        :param row: The agent row.

        :returns: A list of error strings (empty when the row is well formed).
    """
    errors = []
    for field in REQUIRED_FIELDS:
        if field not in row:
            errors.append("missing field '{}'".format(field))
    if len(errors) > 0:
        return errors
    if row["check"] not in CHECK_MODES:
        errors.append("check must be one of {}".format(CHECK_MODES))
    if row.get("ext", "lpscr") not in EXTENSIONS:
        errors.append("ext must be one of {}".format(EXTENSIONS))
    if row["check"] == "none":
        reason = row.get("no_check_reason", "")
        if len(reason.strip()) == 0:
            errors.append("check 'none' needs a no_check_reason")
    instruction = row["instruction"]
    if re.search(r"\bRust\b", instruction) is not None:
        errors.append("instruction mentions Rust; it must be a Loup task")
    errors.extend(lib_errors(row=row))
    combined = instruction + "\n" + row["explanation"] + "\n" + row["code"] + "\n" + row.get("lib", "")
    for pattern in TOOLCHAIN_TALK:
        found = re.search(pattern, combined, flags=re.IGNORECASE)
        if found is not None:
            errors.append("mentions the toolchain's state ('{}'); teach the language per the spec, "
                          "avoid the construct instead of describing a bug or gap".format(found.group(0)))
            break
    if len(words_of(text=instruction)) < 8:
        errors.append("instruction is too short to be a concrete task")
    if len(row["explanation"].strip()) < 120:
        errors.append("explanation is too short")
    if len(row["code"].strip()) == 0:
        errors.append("code is empty")
    return errors


def diversity_report(category_dir: str, batch_name: str, batch_rows: list) -> list:
    """
        Find exact and near duplicate instructions, and overused openings, across the category.

        :param category_dir: out/<category>.
        :param batch_name: The batch being checked.
        :param batch_rows: The agent rows of this batch.

        :returns: A list of diversity error strings.
    """
    others = []
    for name in sorted(os.listdir(category_dir)):
        if not re.match(r"^b\d{4}\.json$", name):
            continue
        if name == batch_name + ".json":
            continue
        for row in load_json(path=os.path.join(category_dir, name)):
            others.append((name, row))
    errors = []
    seen = {}
    other_grams = []
    for name, row in others:
        key = " ".join(words_of(text=row["instruction"]))
        seen[key] = name
        other_grams.append((name, row["source_id"], trigrams(text=row["instruction"])))
    batch_grams = []
    for row in batch_rows:
        key = " ".join(words_of(text=row["instruction"]))
        if key in seen:
            errors.append("{}: exact duplicate of an instruction in {}".format(row["source_id"], seen[key]))
        seen[key] = batch_name
        grams = trigrams(text=row["instruction"])
        for name, other_id, other in other_grams + batch_grams:
            score = jaccard(left=grams, right=other)
            if score >= NEAR_DUP_JACCARD:
                errors.append("{}: near duplicate ({:.2f}) of {} in {}".format(row["source_id"], score, other_id, name))
                break
        batch_grams.append((batch_name, row["source_id"], grams))

    all_rows = [row for _, row in others] + batch_rows
    openings = {}
    for row in all_rows:
        words = words_of(text=row["instruction"])
        opening = " ".join(words[:OPENING_WORDS])
        openings[opening] = openings.get(opening, 0) + 1
    total = len(all_rows)
    limit = max(4, int(total * OPENING_SHARE_LIMIT))
    for row in batch_rows:
        words = words_of(text=row["instruction"])
        opening = " ".join(words[:OPENING_WORDS])
        if openings[opening] > limit:
            errors.append("{}: opening '{}' used {} times in the category (limit {})".format(
                row["source_id"], opening, openings[opening], limit))
            openings[opening] = 0

    none_count = 0
    for row in all_rows:
        if row.get("check") == "none":
            none_count += 1
    if total >= 60 and none_count > total * NONE_SHARE_LIMIT:
        errors.append("check 'none' used for {} of {} rows in the category (limit {:.0%})".format(
            none_count, total, NONE_SHARE_LIMIT))
    return errors


TEXT_FIELDS = {
    "@@@INSTRUCTION": "instruction",
    "@@@EXPLANATION": "explanation",
    "@@@LIB": "lib",
    "@@@CODE": "code",
}
TEXT_SCALARS = {
    "@@@LOUP_TOPIC": "loup_topic",
    "@@@LIB_NAME": "lib_name",
    "@@@HOST_SIDE": "host_side",
    "@@@CHECK": "check",
    "@@@EXT": "ext",
    "@@@EXPECT_EXIT": "expect_exit",
    "@@@TEST_NAME": "test_name",
    "@@@NO_CHECK_REASON": "no_check_reason",
}


def parse_text_batch(path: str) -> list:
    """
        Parse the delimited text batch format into rows.

        Each row:
            @@@ROW <source_id>
            @@@LOUP_TOPIC <the Loup equivalent of the Rust topic>
            @@@CHECK run            (run | test | bootstrap-run | none)
            @@@EXT lpscr            (optional)
            @@@EXPECT_EXIT 0        (optional)
            @@@TEST_NAME word       (optional, check test)
            @@@NO_CHECK_REASON ...  (check none)
            @@@LIB_NAME thermistor  (optional: names the portable library file)
            @@@HOST_SIDE ...        (optional: why an embedded-context row is host-side tooling)
            @@@INSTRUCTION
            <text lines>
            @@@EXPLANATION
            <text lines>
            @@@LIB                  (optional: the @mode(portable) library, saved as <LIB_NAME>.loup)
            <code lines>
            @@@CODE                 (the harness, or the test file for check test)
            <code lines>
            @@@END

        :param path: The .txt file.

        :returns: The list of row dicts.
        :raises: ValueError
    """
    rows = []
    current = None
    block = None
    lines = []
    with open(path) as handle:
        content = handle.read()
    for line_number, line in enumerate(content.split("\n"), start=1):
        stripped = line.rstrip()
        marker = stripped.split(" ", 1)[0]
        if marker == "@@@ROW":
            if current is not None:
                err_msg = "line {}: @@@ROW before @@@END".format(line_number)
                raise ValueError(err_msg)
            current = {"source_id": stripped.split(" ", 1)[1].strip()}
            block = None
            lines = []
            continue
        if current is None:
            continue
        if marker in TEXT_FIELDS or marker == "@@@END":
            if block is not None:
                current[block] = "\n".join(lines).strip("\n")
            lines = []
            if marker == "@@@END":
                rows.append(current)
                current = None
                block = None
            else:
                block = TEXT_FIELDS[marker]
            continue
        if marker in TEXT_SCALARS and block != "code":
            value = stripped.split(" ", 1)[1].strip() if " " in stripped else ""
            key = TEXT_SCALARS[marker]
            if key == "expect_exit":
                value = int(value)
            current[key] = value
            continue
        if block is not None:
            lines.append(line)
    if current is not None:
        err_msg = "{}: last row has no @@@END".format(path)
        raise ValueError(err_msg)
    return rows


def main() -> int:
    """
        Check one batch and print a report.

        :returns: The process exit code.
    """
    if len(sys.argv) != 3:
        print(__doc__)
        rtnval = 2
        return rtnval
    category, batch_name = sys.argv[1], sys.argv[2]
    input_rows = load_json(path=os.path.join(ROOT, "batches", category, batch_name + ".json"))
    category_dir = os.path.join(ROOT, "out", category)
    out_path = os.path.join(category_dir, batch_name + ".json")
    text_path = os.path.join(category_dir, batch_name + ".txt")
    if os.path.isfile(text_path):
        parsed = parse_text_batch(path=text_path)
        with open(out_path, "w") as handle:
            json.dump(parsed, handle, indent=1)
    if not os.path.isfile(out_path):
        print("missing output file {}".format(out_path))
        rtnval = 2
        return rtnval
    batch_rows = load_json(path=out_path)

    problems = []
    expected_ids = [row["source_id"] for row in input_rows]
    got_ids = [row.get("source_id") for row in batch_rows]
    if sorted(expected_ids) != sorted(got_ids):
        missing = sorted(set(expected_ids) - set(got_ids))
        extra = sorted(set(got_ids) - set(expected_ids))
        problems.append("source_id mismatch; missing={} extra={}".format(missing, extra))

    sources = {}
    for source in input_rows:
        sources[source["source_id"]] = source
    staged = []
    for row in batch_rows:
        errors = schema_errors(row=row)
        if len(errors) == 0 and row.get("source_id") in sources:
            errors.extend(embedded_errors(row=row, source=sources[row["source_id"]]))
        for error in errors:
            problems.append("{}: {}".format(row.get("source_id"), error))
        if len(errors) == 0:
            path = stage_program(category_dir=category_dir, row=row)
            staged.append((row, path))

    results = {}
    workers = int(os.environ.get("LOUP_CODER_WORKERS", "3"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {}
        for row, path in staged:
            future = pool.submit(run_program, row, path)
            futures[future] = (row, path)
        for future in concurrent.futures.as_completed(futures):
            row, path = futures[future]
            result = future.result()
            if not result["ok"]:
                text = result["stderr"] + result["stdout"]
                transient = [m for m in TRANSIENT_MARKERS if m in text]
                if len(transient) > 0:
                    result = run_program(row=row, path=path)
            result["path"] = os.path.relpath(path, ROOT)
            results[row["source_id"]] = result
            if not result["ok"]:
                detail = (result["stderr"].strip() or result["stdout"].strip())[-1200:]
                problems.append("{}: {} FAILED (exit {}) {}\n{}".format(
                    row["source_id"], result["mode"], result["exit"], result["path"], detail))

    diversity = diversity_report(category_dir=category_dir, batch_name=batch_name, batch_rows=batch_rows)
    problems.extend(diversity)

    with open(os.path.join(category_dir, batch_name + ".verify.json"), "w") as handle:
        json.dump({"ok": len(problems) == 0, "results": results, "problems": problems}, handle, indent=1)

    passed = len([r for r in results.values() if r["ok"]])
    print("{}/{}: {} of {} programs ok, {} problem(s)".format(category, batch_name, passed, len(batch_rows), len(problems)))
    for problem in problems:
        print("- " + problem)
    rtnval = 0
    if len(problems) > 0:
        rtnval = 1
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
