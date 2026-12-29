#!/usr/bin/env python3
"""
    Parse and verify loup-modes rows: every program is run (or built and booted) on the Loup toolchain
    and its real output recorded.

    Usage:
        python3 -I tools/check_rows.py rows/<mode>/<file>.txt          # check one row file, write <file>.jsonl
        python3 -I tools/check_rows.py rows/<mode>/<file>.txt --only ID # check one row
        python3 -I tools/check_rows.py --assemble                      # rows/*/*.jsonl -> data/<mode>.jsonl + stats

    Environment:
        LOUP_BOOTSTRAP   Stage0 `loup-bootstrap` (default: ../loup/target/release/loup-bootstrap)
        LOUP_SH          the self-hosted `loup` (optional; when set, `run` rows also run on it and must agree)
        LOUP_LAUNCHER    `loup-launcher` (for `wasm` rows)
        ROWS_JOBS        parallel programs (default 3)

    Row text format (one block per row):

        @@@ROW <row id>                  e.g. hs-err-03-v2
        @@@ITEM <item id>                e.g. HS-ERR-03 (must exist in MODE-FEATURES.md)
        @@@CHECK <run|reject|fs-boot|fs-check|fs-reject|wasm|none>
        @@@EXPECT_EXIT <n>               (optional; run rows, default 0)
        @@@EXPECT_CODE <text>            (reject / fs-reject rows: a diagnostic code or message fragment)
        @@@ARGS <a> <b>                  (optional; run rows: program arguments)
        @@@NO_CHECK_REASON <text>        (required with none)
        @@@INSTRUCTION
        <the prompt>
        @@@EXPLANATION
        <the answer prose>
        @@@FILE <relative path>          (one or more; the first is the entry; fs rows put modules under src/)
        <file content>
        @@@END

    Checks:
        run       `loup-bootstrap run <entry> [ARGS]`; exit must equal EXPECT_EXIT; stdout recorded.
        reject    the same run must fail (exit != 0) and print EXPECT_CODE.
        fs-boot   a freestanding package built with `loup-bootstrap build --backend llvm` and booted under
                  qemu-system-x86_64. Without an .lppkg among its files the row is wrapped in tools/fskit_x86_64:
                  it supplies src/app.lpfree with `pub func appMain(): void` and may import io (putc, putStr,
                  putLine, putInt). Serial output is recorded; a kernel that reaches the kit's panic handler
                  ends its transcript with PANIC (expected only when EXPECT_EXIT is 3).
        fs-check  the freestanding package must build (no boot): for entry points, interrupts, sections.
        fs-reject the freestanding build must fail and print EXPECT_CODE.
        wasm      `loup-bootstrap build --target cli` then `loup-launcher --run-bare`; stdout recorded.
        none      not run (reason required).
"""

import concurrent.futures
import contextlib
import fcntl
import json
import time
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOUP_REPO = os.path.normpath(os.path.join(ROOT, "..", "..", "loup"))
BOOTSTRAP = os.environ.get("LOUP_BOOTSTRAP", os.path.join(LOUP_REPO, "target", "release", "loup-bootstrap"))
LOUP_SH = os.environ.get("LOUP_SH", "")
LAUNCHER = os.environ.get("LOUP_LAUNCHER", os.path.join(LOUP_REPO, "target", "release", "loup-launcher"))
FSKIT = os.path.join(HERE, "fskit_x86_64")
CHECKS = ["run", "reject", "fs-boot", "fs-check", "fs-reject", "wasm", "none"]
MODES = ["host.scripted", "host.dual", "host.native", "web.scripted", "web.compiled", "freestanding", "portable"]
TIMEOUT = 90
SLOTS = int(os.environ.get("ROWS_SLOTS", "4"))
SLOT_DIR = os.path.join(ROOT, ".slots")


@contextlib.contextmanager
def slot():
    """
        Hold one of SLOTS machine-wide run slots (flock), so that several checkers running at once
        never start more than SLOTS toolchain processes.
    """
    os.makedirs(SLOT_DIR, exist_ok=True)
    handle = None
    while handle is None:
        for index in range(0, SLOTS):
            candidate = open(os.path.join(SLOT_DIR, "slot{}.lock".format(index)), "w")
            try:
                fcntl.flock(candidate, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                candidate.close()
                continue
            handle = candidate
            break
        if handle is None:
            time.sleep(0.2)
    try:
        yield
    finally:
        fcntl.flock(handle, fcntl.LOCK_UN)
        handle.close()
SCALARS = {"@@@ITEM": "item_id", "@@@CHECK": "check", "@@@EXPECT_EXIT": "expect_exit",
           "@@@EXPECT_CODE": "expect_code", "@@@ARGS": "args", "@@@NO_CHECK_REASON": "no_check_reason"}
TEXTS = {"@@@INSTRUCTION": "instruction", "@@@EXPLANATION": "explanation"}
TOOLCHAIN_TALK = [r"loup-bootstrap", r"self-hosted", r"\bStage0\b", r"known (?:bug|issue|limitation)",
                  r"toolchain (?:does not|doesn't|cannot|lacks)", r"not yet implemented", r"\bRust\b"]


def parse(path: str) -> list:
    """
        Parse a row text file.

        :param path: The .txt file.

        :returns: The list of row dicts.
        :raises: ValueError
    """
    rows = []
    cur = None
    block = None
    lines = []

    def close_block() -> None:
        if cur is None or block is None:
            return
        text = "\n".join(lines).strip("\n")
        if block[0] == "file":
            cur["files"].append({"path": block[1], "content": text + "\n"})
        else:
            cur[block[1]] = text.strip()

    with open(path) as handle:
        content = handle.read()
    for number, line in enumerate(content.split("\n"), start=1):
        marker = line.rstrip().split(" ", 1)[0]
        arg = line.rstrip().split(" ", 1)[1].strip() if " " in line.rstrip() else ""
        if marker == "@@@ROW":
            if cur is not None:
                raise ValueError("{}:{}: @@@ROW before @@@END".format(path, number))
            cur = {"id": arg, "files": []}
            block = None
            lines = []
            continue
        if cur is None:
            continue
        if marker == "@@@END":
            close_block()
            rows.append(cur)
            cur = None
            block = None
            continue
        if marker in TEXTS or marker == "@@@FILE":
            close_block()
            lines = []
            block = ("file", arg) if marker == "@@@FILE" else ("text", TEXTS[marker])
            continue
        if marker in SCALARS and (block is None or block[0] == "text"):
            close_block()
            block = None
            lines = []
            value = arg
            if marker == "@@@EXPECT_EXIT":
                value = int(arg)
            cur[SCALARS[marker]] = value
            continue
        if block is not None:
            lines.append(line)
    if cur is not None:
        raise ValueError("{}: last row has no @@@END".format(path))
    return rows


def mode_of(row: dict) -> str:
    """
        The mode a row is about: the @mode of its entry file.

        :param row: The row.

        :returns: The mode, or "".
    """
    if len(row["files"]) == 0:
        return ""
    found = re.search(r"@mode\(\s*([a-z.]+)\s*\)", row["files"][0]["content"])
    rtnval = found.group(1) if found else ""
    return rtnval


def schema_errors(row: dict, item_ids: set) -> list:
    """
        Schema problems of a row.

        :param row: The row.
        :param item_ids: The item ids of MODE-FEATURES.md.

        :returns: Error strings.
    """
    errors = []
    for key in ["item_id", "check", "instruction", "explanation"]:
        if len(str(row.get(key, "")).strip()) == 0:
            errors.append("missing " + key)
    if len(row["files"]) == 0:
        errors.append("no @@@FILE")
    if row.get("check") not in CHECKS:
        errors.append("check must be one of {}".format(CHECKS))
    if row.get("check") in ("reject", "fs-reject") and len(row.get("expect_code", "")) == 0:
        errors.append("reject rows need @@@EXPECT_CODE")
    if row.get("check") == "none" and len(row.get("no_check_reason", "")) == 0:
        errors.append("none rows need @@@NO_CHECK_REASON")
    if len(item_ids) > 0 and row.get("item_id") not in item_ids:
        errors.append("unknown item id {}".format(row.get("item_id")))
    if row.get("check", "").startswith("fs") is False and row.get("check") != "none" and mode_of(row) not in MODES:
        errors.append("entry file must start with @mode(<one of the seven modes>)")
    text = row.get("instruction", "") + "\n" + row.get("explanation", "")
    for pattern in TOOLCHAIN_TALK:
        hit = re.search(pattern, text)
        if hit is not None:
            errors.append("instruction/explanation mentions '{}': teach the language, not the toolchain".format(hit.group(0)))
            break
    return errors


def stage(row: dict, where: str) -> str:
    """
        Write a row's files (and, for fs rows without a manifest, the kit) into a directory.

        :param row: The row.
        :param where: The directory.

        :returns: The entry path (host rows) or the package directory (fs rows).
    """
    is_fs = row["check"].startswith("fs")
    has_manifest = any(f["path"].endswith(".lppkg") for f in row["files"])
    if is_fs and not has_manifest:
        os.makedirs(os.path.join(where, "src"))
        shutil.copy(os.path.join(FSKIT, "kernel.ld"), where)
        shutil.copy(os.path.join(FSKIT, "kit.lppkg"), where)
        shutil.copy(os.path.join(FSKIT, "io.lpfree"), os.path.join(where, "src"))
        shutil.copy(os.path.join(FSKIT, "main.lpfree"), os.path.join(where, "src"))
    for f in row["files"]:
        path = os.path.join(where, f["path"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write(f["content"])
    if is_fs:
        return where
    return os.path.join(where, row["files"][0]["path"])


def run(cmd: list, cwd: str, timeout: int = TIMEOUT, cap: bool = True) -> tuple:
    """
        Run a command, capped in address space.

        :param cmd: The argv.
        :param cwd: The working directory.
        :param timeout: Seconds.
        :param cap: Cap the address space at 6 GB (off for the Wasm launcher, which reserves guard pages).

        :returns: (exit code, stdout, stderr); exit None on timeout.
    """
    limits = "ulimit -c 0; ulimit -v 6000000; " if cap else "ulimit -c 0; "
    wrapped = ["bash", "-c", limits + "exec \"$@\"", "x"] + cmd
    try:
        with slot():
            done = subprocess.run(wrapped, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                                  env=dict(os.environ, NO_COLOR="1"))
    except subprocess.TimeoutExpired:
        rtnval = (None, "", "TIMEOUT after {}s".format(timeout))
        return rtnval
    rtnval = (done.returncode, done.stdout, done.stderr)
    return rtnval


def boot(image: str, cwd: str) -> tuple:
    """
        Boot a kit kernel under QEMU.

        :param image: The kernel ELF.
        :param cwd: Where to write the serial log.

        :returns: (qemu exit, serial text).
    """
    serial = os.path.join(cwd, "serial.txt")
    cmd = ["qemu-system-x86_64", "-display", "none", "-no-reboot", "-m", "128M",
           "-device", "isa-debug-exit,iobase=0xf4,iosize=0x04", "-kernel", image, "-serial", "file:" + serial]
    try:
        with slot():
            done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)
        code = done.returncode
    except subprocess.TimeoutExpired:
        code = None
    text = ""
    if os.path.exists(serial):
        with open(serial, "rb") as handle:
            text = handle.read().replace(b"\x00", b"").decode("utf-8", "replace")
    rtnval = (code, text)
    return rtnval


def verify(row: dict) -> dict:
    """
        Run one row's check.

        :param row: The row.

        :returns: {ok, stdout, exit, detail, sh}.
    """
    check = row["check"]
    if check == "none":
        rtnval = {"ok": True, "stdout": "", "exit": None, "detail": row.get("no_check_reason", "")}
        return rtnval
    where = tempfile.mkdtemp(prefix="lm-")
    try:
        entry = stage(row, where)
        if check in ("run", "reject"):
            args = row.get("args", "").split() if row.get("args") else []
            code, out, err = run([BOOTSTRAP, "run", "--allow-all", os.path.basename(entry)] + args,
                                 cwd=os.path.dirname(entry))
            result = {"stdout": out, "exit": code, "detail": (err + out)[-1500:]}
            if check == "run":
                result["ok"] = code == row.get("expect_exit", 0)
                if result["ok"] and LOUP_SH:
                    sh_code, sh_out, sh_err = run([LOUP_SH, "run", os.path.basename(entry)] + args,
                                                  cwd=os.path.dirname(entry))
                    result["sh"] = {"exit": sh_code, "agrees": sh_code == code and sh_out == out,
                                    "detail": (sh_err + sh_out)[-600:] if sh_out != out or sh_code != code else ""}
            else:
                text = out + err
                result["ok"] = code not in (0, None) and row["expect_code"] in text
                result["stdout"] = ""
                result["diagnostic"] = text.strip()[-1200:]
            return result
        if check == "wasm":
            if not any(f["path"].endswith(".lppkg") for f in row["files"]):
                with open(os.path.join(where, "row.lppkg"), "w") as handle:
                    handle.write('name = "row"\nversion = "0.1.0"\n\n[build]\nentry = "{}"\ndelivery = "cli"\n'
                                 .format(row["files"][0]["path"]))
            code, out, err = run([BOOTSTRAP, "build", "--target", "cli"], cwd=where, timeout=240)
            wasm = [os.path.join(where, "build", n) for n in os.listdir(os.path.join(where, "build"))
                    if n.endswith(".wasm")] if os.path.isdir(os.path.join(where, "build")) else []
            if code != 0 or len(wasm) == 0:
                rtnval = {"ok": False, "stdout": "", "exit": code, "detail": "wasm build failed: " + (err + out)[-1200:]}
                return rtnval
            code, out, err = run([LAUNCHER, "--run-bare", wasm[0]], cwd=where, cap=False)
            rtnval = {"ok": code == row.get("expect_exit", 0), "stdout": out, "exit": code, "detail": (err + out)[-1200:]}
            return rtnval
        # freestanding
        code, out, err = run([BOOTSTRAP, "build", "--backend", "llvm", "--no-cache"], cwd=where, timeout=240)
        text = out + err
        if check == "fs-reject":
            rtnval = {"ok": code not in (0, None) and row["expect_code"] in text, "stdout": "", "exit": code,
                      "diagnostic": text.strip()[-1200:], "detail": text[-1200:]}
            return rtnval
        if code != 0:
            rtnval = {"ok": False, "stdout": "", "exit": code, "detail": "build failed: " + text[-1500:]}
            return rtnval
        if check == "fs-check":
            rtnval = {"ok": True, "stdout": "", "exit": 0, "detail": "built"}
            return rtnval
        images = [l.split(": ", 1)[1].strip() for l in text.splitlines() if l.startswith("Build complete: ")]
        image = images[0].split(" (")[0] if images else ""
        if not os.path.isfile(image):
            image = os.path.join(where, "fskit")
        qcode, serial = boot(image, where)
        expect = row.get("expect_exit", 0)
        # isa-debug-exit: exitQemu(0) -> qemu status 1; the kit's panic handler exitQemu(3) -> 7.
        want = {0: 1, 3: 7}.get(expect, expect)
        rtnval = {"ok": qcode == want, "stdout": serial, "exit": expect if qcode == want else qcode,
                  "detail": "qemu status {} (want {}) serial:\n{}".format(qcode, want, serial[-800:])}
        return rtnval
    finally:
        shutil.rmtree(where, ignore_errors=True)


def item_ids() -> set:
    """
        The item ids declared in MODE-FEATURES.md and OPTIMIZATION.md (a table row starting `| HS-ERR-03 |`).

        :returns: The set of ids.
    """
    rtnval = set()
    for name in ("MODE-FEATURES.md", "OPTIMIZATION.md"):
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            continue
        with open(path) as handle:
            text = handle.read()
        rtnval |= set(re.findall(r"^\|\s*`?([A-Z]{2,3}-[A-Z0-9]+-\d{2})`?\s*\|", text, flags=re.M))
    return rtnval


def check_file(path: str, only: str) -> int:
    """
        Check a row file and write its .jsonl.

        :param path: The .txt file.
        :param only: A row id to check alone, or "".

        :returns: The process exit code.
    """
    rows = parse(path)
    ids = item_ids()
    problems = []
    seen = set()
    for row in rows:
        if row["id"] in seen:
            problems.append("{}: duplicate row id".format(row["id"]))
        seen.add(row["id"])
    todo = [r for r in rows if only == "" or r["id"] == only]
    staged = []
    for row in todo:
        errors = schema_errors(row, ids)
        for e in errors:
            problems.append("{}: {}".format(row["id"], e))
        if len(errors) == 0:
            staged.append(row)
    out_path = re.sub(r"\.txt$", ".jsonl", path)
    previous = {}
    if only != "" and os.path.exists(out_path):
        with open(out_path) as handle:
            for line in handle:
                old = json.loads(line)
                previous[old["id"]] = old
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get("ROWS_JOBS", "3"))) as pool:
        futures = {pool.submit(verify, r): r for r in staged}
        for fut in concurrent.futures.as_completed(futures):
            row = futures[fut]
            res = fut.result()
            results[row["id"]] = res
            if not res["ok"]:
                problems.append("{}: {} FAILED (exit {})\n{}".format(row["id"], row["check"], res.get("exit"),
                                                                       res.get("detail", "")[-1200:]))
            elif res.get("sh") is not None and not res["sh"]["agrees"]:
                problems.append("{}: WARN the self-hosted run differs (exit {}):\n{}".format(
                    row["id"], res["sh"]["exit"], res["sh"]["detail"]))
    with open(out_path, "w") as handle:
        for row in rows:
            if row["id"] in results:
                res = results[row["id"]]
                record = {
                    "id": row["id"], "mode": mode_of(row) if not row["check"].startswith("fs") else "freestanding",
                    "item_id": row["item_id"], "instruction": row["instruction"],
                    "files": row["files"], "explanation": row["explanation"],
                    "verification": {"check": row["check"], "ok": res["ok"], "exit": res.get("exit"),
                                     "stdout": res.get("stdout", ""), "expect_code": row.get("expect_code", ""),
                                     "diagnostic": res.get("diagnostic", ""), "args": row.get("args", ""),
                                     "no_check_reason": row.get("no_check_reason", ""),
                                     "self_hosted_agrees": (res.get("sh") or {}).get("agrees")},
                }
            elif row["id"] in previous:
                record = previous[row["id"]]
            else:
                continue
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    passed = len([r for r in results.values() if r["ok"]])
    hard = [p for p in problems if ": WARN " not in p]
    print("{}: {} of {} checked rows ok, {} problem(s) ({} warning(s))".format(
        path, passed, len(todo), len(hard), len(problems) - len(hard)))
    for p in problems:
        print("- " + p)
    rtnval = 1 if len(hard) > 0 else 0
    return rtnval


ITEM_MODES = {"HS": "host.scripted", "HD": "host.dual", "HN": "host.native", "WS": "web.scripted",
              "WC": "web.compiled", "FS": "freestanding", "PT": "portable"}


def assemble() -> int:
    """
        Join rows/*/*.jsonl into data/<mode>.jsonl and write data/stats.json.

        :returns: The process exit code.
    """
    by_mode = {}
    for mode_dir in sorted(os.listdir(os.path.join(ROOT, "rows"))):
        folder = os.path.join(ROOT, "rows", mode_dir)
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".jsonl"):
                continue
            with open(os.path.join(folder, name)) as handle:
                for line in handle:
                    rec = json.loads(line)
                    if rec["verification"]["ok"]:
                        prefix = rec["item_id"].split("-")[0]
                        rec["entry_mode"] = rec["mode"]
                        rec["mode"] = ITEM_MODES.get(prefix, rec["mode"])
                        rec["section"] = mode_dir
                        by_mode.setdefault(mode_dir, []).append(rec)
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    stats = {}
    for mode_dir, recs in by_mode.items():
        with open(os.path.join(ROOT, "data", mode_dir + ".jsonl"), "w") as handle:
            for rec in recs:
                handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
        checks = {}
        for rec in recs:
            checks[rec["verification"]["check"]] = checks.get(rec["verification"]["check"], 0) + 1
        stats[mode_dir] = {"rows": len(recs), "items": len(set(r["item_id"] for r in recs)), "checks": checks}
    with open(os.path.join(ROOT, "data", "all.jsonl"), "w") as handle:
        for mode_dir in sorted(by_mode):
            for rec in by_mode[mode_dir]:
                handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
    every = [rec for recs in by_mode.values() for rec in recs]
    totals = {}
    for rec in every:
        totals[rec["verification"]["check"]] = totals.get(rec["verification"]["check"], 0) + 1
    stats["all"] = {"rows": len(every), "items": len(set(r["item_id"] for r in every)), "checks": totals}
    with open(os.path.join(ROOT, "data", "stats.json"), "w") as handle:
        json.dump(stats, handle, indent=1)
    print(json.dumps(stats, indent=1))
    rtnval = 0
    return rtnval


def main() -> int:
    """
        Entry point.

        :returns: The process exit code.
    """
    if len(sys.argv) >= 2 and sys.argv[1] == "--assemble":
        return assemble()
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    only = ""
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    rtnval = check_file(sys.argv[1], only)
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
