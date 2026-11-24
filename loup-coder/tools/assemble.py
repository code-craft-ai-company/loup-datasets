#!/usr/bin/env python3
"""
    Report progress, or assemble the verified loup-coder rows into train/validation JSONL.

    Usage: python3 -I datasets/loup-coder/tools/assemble.py progress
           python3 -I datasets/loup-coder/tools/assemble.py build [--allow-partial]
"""

import json
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NAMESPACE = uuid.UUID("6f1c3c9e-0d55-4f3b-9a43-6c6f75702d63")


def load_json(path: str) -> object:
    """
        Load a JSON file.

        :param path: The file path.

        :returns: The parsed value.
    """
    with open(path) as handle:
        rtnval = json.load(handle)
    return rtnval


def portable_stdout(stdout: str, category: str, source_id: str) -> str:
    """
        Remove this machine's paths from recorded output, so a row shows only file names.

        :param stdout: The recorded standard output.
        :param category: The category slug.
        :param source_id: The source row id (names the row's staging directories).

        :returns: The output with staging and dataset paths removed.
    """
    rtnval = stdout
    for area in ["tests", "multi", "code"]:
        staging = os.path.join(ROOT, "out", category, area, source_id) + os.sep
        rtnval = rtnval.replace(staging, "")
    rtnval = rtnval.replace(os.path.join(ROOT, "out", category, "code") + os.sep, "")
    rtnval = rtnval.replace(ROOT + os.sep, "")
    return rtnval


def batch_names(category: str) -> list:
    """
        The input batch names of a category.

        :param category: The category slug.

        :returns: The sorted batch names (without extension).
    """
    names = os.listdir(os.path.join(ROOT, "batches", category))
    rtnval = sorted([name[:-5] for name in names if re.match(r"^b\d{4}\.json$", name)])
    return rtnval


def batch_state(category: str, batch: str) -> str:
    """
        Whether a batch is verified, written but failing, or not started.

        :param category: The category slug.
        :param batch: The batch name.

        :returns: "ok", "failing" or "todo".
    """
    verify_path = os.path.join(ROOT, "out", category, batch + ".verify.json")
    if os.path.isfile(verify_path):
        verify = load_json(path=verify_path)
        if verify["ok"] is True:
            rtnval = "ok"
            return rtnval
        rtnval = "failing"
        return rtnval
    rtnval = "todo"
    return rtnval


def progress() -> int:
    """
        Print per-category batch progress.

        :returns: The process exit code.
    """
    total_ok = 0
    total = 0
    for category in sorted(os.listdir(os.path.join(ROOT, "batches"))):
        states = [batch_state(category=category, batch=batch) for batch in batch_names(category=category)]
        ok_count = states.count("ok")
        failing = states.count("failing")
        total_ok += ok_count
        total += len(states)
        print("{:32s} {:3d}/{:3d} ok  {} failing".format(category, ok_count, len(states), failing))
    print("{:32s} {:3d}/{:3d} ok".format("TOTAL", total_ok, total))
    rtnval = 0
    return rtnval


def build(allow_partial: bool) -> int:
    """
        Write train.jsonl, validation.jsonl and stats.json from the verified batches.

        :param allow_partial: Build even when some batches are not verified.

        :returns: The process exit code.
    """
    splits = {"train": [], "validation": []}
    missing = []
    check_counts = {}
    for category in sorted(os.listdir(os.path.join(ROOT, "batches"))):
        for batch in batch_names(category=category):
            state = batch_state(category=category, batch=batch)
            if state != "ok":
                missing.append("{}/{}".format(category, batch))
                continue
            inputs = load_json(path=os.path.join(ROOT, "batches", category, batch + ".json"))
            outputs = load_json(path=os.path.join(ROOT, "out", category, batch + ".json"))
            verify = load_json(path=os.path.join(ROOT, "out", category, batch + ".verify.json"))
            by_id = {}
            for row in outputs:
                by_id[row["source_id"]] = row
            for source in inputs:
                source_id = source["source_id"]
                row = by_id[source_id]
                result = verify["results"][source_id]
                check = row["check"]
                check_counts[check] = check_counts.get(check, 0) + 1
                new_id = str(uuid.uuid5(NAMESPACE, source_id))
                ext = row.get("ext", "lpscr")
                lib = row.get("lib", "")
                if check == "test":
                    main_name = "{}_test.{}".format(row.get("test_name", "case"), ext)
                else:
                    main_name = "main.{}".format(ext)
                files = []
                code = row["code"]
                if len(lib.strip()) > 0:
                    lib_name = row["lib_name"] + ".loup"
                    files.append({"path": lib_name, "content": lib})
                    code = "# file: {}\n{}\n\n# file: {}\n{}".format(lib_name, lib.rstrip("\n"), main_name, row["code"])
                files.append({"path": main_name, "content": row["code"]})
                entry = {
                    "id": new_id,
                    "instruction": row["instruction"],
                    "code": code,
                    "files": files,
                    "explanation": row["explanation"],
                    "category": source["category"],
                    "topic": row["loup_topic"],
                    "rust_topic": source["topic"],
                    "kind": source["kind"],
                    "metadata": {
                        "adjective": source["adjective"],
                        "context": source["context"],
                        "verb": source["verb"],
                        "source_id": source_id,
                        "source_instruction": source["rust_instruction"],
                    },
                    "verification": {
                        "check": check,
                        "file_ext": row.get("ext", "lpscr"),
                        "exit": result["exit"],
                        "stdout": portable_stdout(stdout=result["stdout"], category=source["category_slug"] if "category_slug" in source else category, source_id=source_id),
                        "no_check_reason": row.get("no_check_reason", ""),
                        "host_side": row.get("host_side", ""),
                    },
                }
                splits[source["split"]].append(entry)
    if len(missing) > 0 and allow_partial is not True:
        print("{} batch(es) not verified, e.g. {}; pass --allow-partial to build anyway".format(len(missing), missing[:5]))
        rtnval = 1
        return rtnval
    for split, entries in splits.items():
        entries.sort(key=lambda e: e["id"])
        with open(os.path.join(ROOT, split + ".jsonl"), "w") as handle:
            for entry in entries:
                handle.write(json.dumps(entry, ensure_ascii=False))
                handle.write("\n")
    instructions = [e["instruction"] for entries in splits.values() for e in entries]
    unique = len(set(instructions))
    openings = {}
    for instruction in instructions:
        words = re.findall(r"[a-z0-9_]+", instruction.lower())
        opening = " ".join(words[:3])
        openings[opening] = openings.get(opening, 0) + 1
    top_openings = sorted(openings.items(), key=lambda item: -item[1])[:25]
    stats = {
        "rows": {split: len(entries) for split, entries in splits.items()},
        "unique_instructions": unique,
        "distinct_3word_openings": len(openings),
        "top_3word_openings": top_openings,
        "check_modes": check_counts,
        "unverified_batches": missing,
    }
    with open(os.path.join(ROOT, "stats.json"), "w") as handle:
        json.dump(stats, handle, indent=1)
    print(json.dumps(stats, indent=1)[:3000])
    rtnval = 0
    return rtnval


def main() -> int:
    """
        Dispatch the subcommand.

        :returns: The process exit code.
    """
    if len(sys.argv) < 2:
        print(__doc__)
        rtnval = 2
        return rtnval
    command = sys.argv[1]
    if command == "progress":
        rtnval = progress()
        return rtnval
    if command == "build":
        allow_partial = "--allow-partial" in sys.argv
        rtnval = build(allow_partial=allow_partial)
        return rtnval
    print(__doc__)
    rtnval = 2
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
