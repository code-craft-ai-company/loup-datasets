# loup-datasets

Training and benchmark datasets for the **Loup** programming language.

## Datasets

### [`loup-coder/`](./loup-coder)
12,000 instruction / code / explanation rows for Loup v1.20 (`train.jsonl`: 10,800 rows; `validation.jsonl`: 1,200 rows), verified against the Loup toolchain. See [`loup-coder/README.md`](./loup-coder/README.md) for row format, category breakdown, and verification details.

### [`rosetta-code/`](./rosetta-code)
Verified Loup v1.20 implementations of the Rosetta Code task catalog ([`tasks-catalog.json`](./rosetta-code/tasks-catalog.json), 1,363 tasks total):
- **1,281** passing `.loup` scripts verified with `loup-bootstrap run`
- **82** tasks skipped due to capabilities outside Loup v1.20 script mode (recorded in [`skipped.json`](./rosetta-code/skipped.json) and [`skipped.md`](./rosetta-code/skipped.md))

### [`loup-modes/`](./loup-modes)
1,016 instruction / code / explanation rows that teach Loup **mode by mode** (host.scripted, host.dual, host.native, web.scripted, web.compiled, freestanding, portable), including cross-platform code with seams in every mode, plus a section on performance constructs. Every row was run, rejected with its real diagnostic, built, or booted (freestanding kernels on QEMU x86_64). Also holds the per-mode feature catalogue ([`MODE-FEATURES.md`](./loup-modes/MODE-FEATURES.md)), the optimisation guide ([`OPTIMIZATION.md`](./loup-modes/OPTIMIZATION.md)) and an analysis of the two datasets above ([`ANALYSIS-existing-datasets.md`](./loup-modes/ANALYSIS-existing-datasets.md)). See [`loup-modes/README.md`](./loup-modes/README.md).
