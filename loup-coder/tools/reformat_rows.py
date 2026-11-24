#!/usr/bin/env python3
"""
    Lay out crammed row code the way the spec's examples are laid out: one member, one statement per line.

    The layout comes from `loup-fmt`; this tool restores what the formatter drops (blank lines between
    declarations, the spaced `{$ x $}` interpolation form). A row is rewritten only when the formatted code
    equals the original with all whitespace removed, so only layout can change.

    Usage: python3 -I datasets/loup-coder/tools/reformat_rows.py plan <category>
           python3 -I datasets/loup-coder/tools/reformat_rows.py apply <category> [<batch> ...]
           python3 -I datasets/loup-coder/tools/reformat_rows.py list <category> [<batch> ...]
"""

import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))
LOUP_FMT = os.path.join(REPO, "target", "loup-units", "loup-fmt")
MAX_LINE = 120

CRAMMED = [
    r"^\s*(?:pub )?(?:unique |synchronized |sealed )*(?:struct|class) \w+[^\n{]*\{[^\n}]*;[^\n}]*;[^\n}]*\}",
    r"^\s*(?:for|while|if) \(.*\) \{ [^\n]*; \}\s*$",
    r"^\s*(?:\} )?else(?: if \(.*\))? \{ [^\n]*; \}\s*$",
    r"^\s*(?:pub )?(?:static )?(?:modifier |async |safe |const )*func [^\n]*\{ [^\n]*; \}\s*$",
    r"^\s*new\([^\n]*\{ [^\n]*; \}\s*$",
]
DECLARATION = r"^\s*(?:pub )?(?:static )?(?:unique |synchronized |sealed |abstract |override |modifier |async |safe |const )*(?:func|new\(|struct|class|enum|interface|macro)\b"


def is_crammed(code: str) -> bool:
    """
        Whether code has a crammed one-line declaration or body.

        :param code: The Loup source.

        :returns: True when a crammed pattern matches.
    """
    rtnval = False
    for pattern in CRAMMED:
        found = re.search(pattern, code, flags=re.MULTILINE)
        if found is not None:
            rtnval = True
            break
    return rtnval


def squeeze(code: str) -> str:
    """
        The code with all whitespace removed, for comparing two layouts of the same program.

        :param code: The Loup source.

        :returns: The source without whitespace.
    """
    rtnval = re.sub(r"\s+", "", code)
    return rtnval


def restore_spacing(formatted: str) -> str:
    """
        Put back the blank lines and interpolation spacing that the formatter removes.

        :param formatted: The formatter's output.

        :returns: The code with a blank line around each declaration and `{$ x $}` spacing.
    """
    text = re.sub(r"\{\$(?=\S)", "{$ ", formatted)
    text = re.sub(r"(?<=\S)\$\}", " $}", text)
    lines = text.rstrip("\n").split("\n")
    out = []
    in_imports = False
    block_depth_at_start = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" "))
        starts_block = re.match(DECLARATION, line) is not None and stripped.endswith("{")
        is_import = indent == 0 and (stripped.startswith("from ") or stripped.startswith("import "))
        need_blank = False
        if len(out) > 0:
            previous = out[-1].strip()
            if in_imports and not is_import:
                need_blank = True
            if previous.startswith("@mode("):
                need_blank = True
            if starts_block and not previous.endswith("{"):
                need_blank = True
            if indent == 0 and previous == "}" and len(out[-1]) == 1 and stripped != "}":
                need_blank = True
        if need_blank:
            position = len(out)
            if starts_block:
                while position > 0:
                    above = out[position - 1].strip()
                    above_indent = len(out[position - 1]) - len(out[position - 1].lstrip(" "))
                    attached = above_indent == indent and (above.startswith("#") or (above.startswith("@") and not above.startswith("@mode(")))
                    if not attached:
                        break
                    position -= 1
            if position > 0 and out[position - 1].strip() != "" and not out[position - 1].strip().endswith("{"):
                out.insert(position, "")
        out.append(line)
        in_imports = is_import
    rtnval = "\n".join(out)
    return rtnval


def format_code(code: str, extension: str) -> str:
    """
        Format one source text.

        :param code: The Loup source.
        :param extension: The file extension to format it under.

        :returns: The laid-out source, or the empty string when the formatter fails or changes more than layout.
    """
    rtnval = ""
    with tempfile.TemporaryDirectory() as work:
        path = os.path.join(work, "row." + extension)
        with open(path, "w") as handle:
            handle.write(code)
        done = subprocess.run([LOUP_FMT, "--indent-width", "4", "--sort-imports", "false", path], capture_output=True, text=True, timeout=60)
    if done.returncode != 0:
        return rtnval
    candidate = restore_spacing(formatted=done.stdout)
    if squeeze(code=candidate) != squeeze(code=code):
        return rtnval
    if '"""' in code:
        return rtnval
    longest_before = max([len(line) for line in code.split("\n")])
    longest_after = max([len(line) for line in candidate.split("\n")])
    if longest_after > MAX_LINE and longest_after > longest_before:
        return rtnval
    rtnval = candidate
    return rtnval


def plan_batch(category: str, batch: str) -> list:
    """
        The replacements for one batch.

        :param category: The category slug.
        :param batch: The batch name.

        :returns: A list of (source_id, old_text, new_text) for each code or library block to rewrite.
    """
    rows = json.load(open(os.path.join(ROOT, "out", category, batch + ".json")))
    rtnval = []
    for row in rows:
        blocks = [(row["code"], row.get("ext") or "lpscr")]
        lib = row.get("lib") or ""
        if len(lib.strip()) > 0:
            blocks.append((lib, "loup"))
        for code, extension in blocks:
            if not is_crammed(code=code):
                continue
            formatted = format_code(code=code, extension=extension)
            if formatted == "" or formatted.strip() == code.strip():
                continue
            rtnval.append((row["source_id"], code.strip("\n"), formatted.strip("\n")))
    return rtnval


def main() -> int:
    """
        Dispatch the subcommand.

        :returns: The process exit code.
    """
    if len(sys.argv) < 3:
        print(__doc__)
        rtnval = 2
        return rtnval
    command = sys.argv[1]
    category = sys.argv[2]
    batches = sys.argv[3:]
    if len(batches) == 0:
        names = os.listdir(os.path.join(ROOT, "batches", category))
        batches = sorted([name[:-5] for name in names if re.match(r"^b\d{4}\.json$", name)])
    total = 0
    skipped = 0
    if command == "list":
        for batch in batches:
            rows = json.load(open(os.path.join(ROOT, "out", category, batch + ".json")))
            for row in rows:
                combined = row["code"] + "\n" + (row.get("lib") or "")
                if is_crammed(code=combined):
                    total += 1
                    print("{}/{} {}".format(category, batch, row["source_id"]))
        print("{} row(s) still crammed".format(total))
        rtnval = 0
        return rtnval
    for batch in batches:
        replacements = plan_batch(category=category, batch=batch)
        if command == "apply" and len(replacements) > 0:
            text_path = os.path.join(ROOT, "out", category, batch + ".txt")
            with open(text_path) as handle:
                text = handle.read()
            for source_id, old, new in replacements:
                if text.count(old) != 1:
                    skipped += 1
                    continue
                text = text.replace(old, new)
                total += 1
            with open(text_path, "w") as handle:
                handle.write(text)
        else:
            total += len(replacements)
        print("{}/{} {} block(s)".format(category, batch, len(replacements)))
    print("{} block(s) {}; {} skipped (text not found exactly once)".format(total, "rewritten" if command == "apply" else "planned", skipped))
    rtnval = 0
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
