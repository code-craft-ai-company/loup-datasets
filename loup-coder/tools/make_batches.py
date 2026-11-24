#!/usr/bin/env python3
"""
    Shard the Rust-Coder source rows into per-category batch files for the loup-coder agents.

    Usage: python3 -I datasets/loup-coder/tools/make_batches.py [--size 30]
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

KINDS = [
    ("explain_goal", r"^Explain how .* contributes to Rust's goal of .* performance\.$"),
    ("show_example", r"^Show an example of "),
    ("explain_concept", r"^Explain the concept of "),
    ("write_snippet", r"^Write a .* Rust snippet demonstrating "),
    ("best_practices", r"^What are the best practices for "),
    ("how_do_you", r"^How do you "),
    ("unit_test", r"^Create a unit test for a function that uses "),
    ("pitfalls", r"^Identify common pitfalls when using "),
    ("compare", r"^Compare .* with other .* concepts in Rust\.$"),
    ("relationship", r"^Describe the relationship between "),
]


def slug(text: str) -> str:
    """
        Turn a category or topic name into a lowercase underscore slug.

        :param text: The name to convert.

        :returns: The slug.
    """
    lowered = text.lower()
    replaced = re.sub(r"[^a-z0-9]+", "_", lowered)
    rtnval = replaced.strip("_")
    return rtnval


def kind_of(instruction: str) -> str:
    """
        Classify a source instruction into one of the template kinds.

        :param instruction: The Rust-Coder instruction text.

        :returns: The kind name.
        :raises: ValueError
    """
    for kind, pattern in KINDS:
        found = re.search(pattern, instruction)
        if found is not None:
            return kind
    err_msg = "Unclassified instruction: {}".format(instruction)
    raise ValueError(err_msg)


def explanation_prose(row: dict) -> str:
    """
        Return the prose part of a source explanation, without the embedded Rust code.

        :param row: The source row.

        :returns: The explanation text before the code snippet.
    """
    explanation = row["explanation"]
    code = row["code"]
    position = explanation.find(code)
    if position < 0:
        rtnval = explanation.strip()
        return rtnval
    rtnval = explanation[:position].strip()
    return rtnval


def main() -> int:
    """
        Write datasets/loup-coder/batches/<category>/bNNNN.json files.

        :returns: The process exit code.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=30)
    args = parser.parse_args()

    rows = []
    for split in ["train", "validation"]:
        path = os.path.join(ROOT, "raw", split + ".json")
        with open(path) as handle:
            loaded = json.load(handle)
        for row in loaded:
            row["split"] = split
            rows.append(row)

    by_category = {}
    for row in rows:
        category_slug = slug(text=row["category"])
        if category_slug not in by_category:
            by_category[category_slug] = []
        by_category[category_slug].append(row)

    for category_slug, category_rows in sorted(by_category.items()):
        category_rows.sort(key=lambda r: (r["topic"], kind_of(instruction=r["instruction"]), r["id"]))
        out_dir = os.path.join(ROOT, "batches", category_slug)
        os.makedirs(out_dir, exist_ok=True)
        batch_count = 0
        for start in range(0, len(category_rows), args.size):
            chunk = category_rows[start:start + args.size]
            items = []
            for row in chunk:
                metadata = row["metadata"]
                item = {
                    "source_id": row["id"],
                    "split": row["split"],
                    "kind": kind_of(instruction=row["instruction"]),
                    "category": row["category"],
                    "topic": row["topic"],
                    "adjective": metadata["adjective"],
                    "context": metadata["context"],
                    "verb": metadata["verb"],
                    "rust_instruction": row["instruction"],
                    "rust_explanation": explanation_prose(row=row),
                }
                items.append(item)
            batch_count += 1
            name = "b{:04d}.json".format(batch_count)
            with open(os.path.join(out_dir, name), "w") as handle:
                json.dump(items, handle, indent=1)
        print("{}: {} rows, {} batches".format(category_slug, len(category_rows), batch_count))

    rtnval = 0
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
