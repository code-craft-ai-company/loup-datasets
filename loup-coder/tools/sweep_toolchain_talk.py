#!/usr/bin/env python3
"""
    List the rows of a category whose instruction, explanation or code talks about the toolchain's state
    (versions, bugs, gaps), using the checker's TOOLCHAIN_TALK patterns.

    Usage: python3 -I datasets/loup-coder/tools/sweep_toolchain_talk.py [<category_slug>]
"""

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from check_batch import (TOOLCHAIN_TALK)  # noqa: E402


def main() -> int:
    """
        Print one line per offending row: batch, source_id, matched text.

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
        with open(path) as handle:
            rows = json.load(handle)
        for row in rows:
            combined = row["instruction"] + "\n" + row["explanation"] + "\n" + row["code"]
            for pattern in TOOLCHAIN_TALK:
                found = re.search(pattern, combined, flags=re.IGNORECASE)
                if found is not None:
                    total += 1
                    print("{}/{} {} '{}'".format(category_name, batch, row["source_id"], found.group(0)))
                    break
    print("{} row(s)".format(total))
    rtnval = 0
    if total > 0:
        rtnval = 1
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
