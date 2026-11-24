#!/usr/bin/env python3
"""
    List the rows of a category that the checker's embedded rule rejects: rows whose context is
    "within an embedded system", or whose instruction is about firmware, but whose code is a plain
    host-side script (no portable library, not freestanding, no HOST_SIDE reason).

    Usage: python3 -I datasets/loup-coder/tools/sweep_embedded.py [<category_slug>]
"""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from check_batch import (embedded_errors)  # noqa: E402


def main() -> int:
    """
        Print one line per offending row: category/batch source_id.

        :returns: The process exit code (1 when any row matches).
    """
    category = "*"
    if len(sys.argv) > 1:
        category = sys.argv[1]
    pattern_files = os.path.join(ROOT, "out", category, "b[0-9][0-9][0-9][0-9].json")
    total = 0
    for path in sorted(glob.glob(pattern_files)):
        batch = os.path.basename(path)[:-5]
        category_name = os.path.basename(os.path.dirname(path))
        with open(os.path.join(ROOT, "batches", category_name, batch + ".json")) as handle:
            sources = {}
            for source in json.load(handle):
                sources[source["source_id"]] = source
        with open(path) as handle:
            rows = json.load(handle)
        for row in rows:
            errors = embedded_errors(row=row, source=sources[row["source_id"]])
            if len(errors) > 0:
                total += 1
                print("{}/{} {}".format(category_name, batch, row["source_id"]))
    print("{} row(s)".format(total))
    rtnval = 0
    if total > 0:
        rtnval = 1
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
