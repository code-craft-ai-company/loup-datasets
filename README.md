# loup-datasets

Training and benchmark datasets for the **Loup** programming language.

## Datasets

### [`loup-coder/`](./loup-coder)
12,000 instruction / code / explanation rows for Loup v1.20 (`train.jsonl`: 10,800 rows; `validation.jsonl`: 1,200 rows), verified against the Loup toolchain. See [`loup-coder/README.md`](./loup-coder/README.md) for row format, category breakdown, and verification details.

### [`rosetta-code/`](./rosetta-code)
Verified Loup v1.20 implementations of the Rosetta Code task catalog ([`tasks-catalog.json`](./rosetta-code/tasks-catalog.json), 1,363 tasks total):
- **1,281** passing `.loup` scripts verified with `loup-bootstrap run`
- **82** tasks skipped due to capabilities outside Loup v1.20 script mode (recorded in [`skipped.json`](./rosetta-code/skipped.json) and [`skipped.md`](./rosetta-code/skipped.md))
