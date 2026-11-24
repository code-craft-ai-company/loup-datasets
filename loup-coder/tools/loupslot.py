#!/usr/bin/env python3
"""
    A machine-wide cap on concurrent Loup toolchain runs for the loup-coder agents.

    Every `loup` run starts many shell subprocesses. With ten agents running unthrottled, the
    machine thrashes: a 0.2s run takes 45s or more. A run first takes one of SLOTS lock files
    (fcntl.flock), so at most SLOTS runs go at once across every agent and checker.

    Usage (one program, for experiments):
        python3 -I datasets/loup-coder/tools/loupslot.py run <file.lpscr>
        python3 -I datasets/loup-coder/tools/loupslot.py bootstrap-run <file.lpscr>
        python3 -I datasets/loup-coder/tools/loupslot.py test <dir>
"""

import fcntl
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))
LOUP_UNITS = os.path.join(REPO, "target", "loup-units")
LOUP = os.path.join(LOUP_UNITS, "loup")
LOUP_BOOTSTRAP = os.path.join(REPO, "target", "release", "loup-bootstrap")
SLOTS = 8
LOCK_DIR = os.path.join(ROOT, ".slots")


class LoupSlot:
    """
        A held run slot; use as a context manager.
    """

    def __init__(self) -> None:
        """
            Create an unacquired slot.
        """
        self.handle = None
        return

    def __enter__(self) -> "LoupSlot":
        """
            Block until one of the SLOTS lock files is free, then hold it.

            :returns: This slot.
        """
        os.makedirs(LOCK_DIR, exist_ok=True)
        while True:
            for index in range(0, SLOTS):
                path = os.path.join(LOCK_DIR, "slot{}.lock".format(index))
                handle = open(path, "w")
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    handle.close()
                    continue
                self.handle = handle
                return self
            time.sleep(0.2)

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> bool:
        """
            Release the slot.

            :returns: False, so exceptions propagate.
        """
        if self.handle is not None:
            fcntl.flock(self.handle, fcntl.LOCK_UN)
            self.handle.close()
            self.handle = None
        rtnval = False
        return rtnval


def command_for(mode: str, path: str) -> list:
    """
        The toolchain command line for a check mode.

        :param mode: run, bootstrap-run or test.
        :param path: The program file (run modes) or test directory (test).

        :returns: The argv list.
        :raises: ValueError
    """
    if mode == "run":
        rtnval = [LOUP, "run", path]
        return rtnval
    if mode == "bootstrap-run":
        rtnval = [LOUP_BOOTSTRAP, "run", path]
        return rtnval
    if mode == "test":
        rtnval = [LOUP, "test", "--strict", path]
        return rtnval
    err_msg = "unknown mode '{}'; expected run, bootstrap-run or test".format(mode)
    raise ValueError(err_msg)


def run_in_slot(command: list, cwd: str, timeout: int) -> subprocess.CompletedProcess:
    """
        Run a command while holding a slot.

        :param command: The argv list.
        :param cwd: The working directory.
        :param timeout: Seconds before subprocess.TimeoutExpired.

        :returns: The completed process.
        :raises: subprocess.TimeoutExpired
    """
    env = dict(os.environ)
    env["PATH"] = LOUP_UNITS + os.pathsep + env.get("PATH", "")
    with LoupSlot():
        rtnval = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return rtnval


def main() -> int:
    """
        Run one program in a slot and pass its output and exit code through.

        :returns: The program's exit code.
    """
    if len(sys.argv) != 3:
        print(__doc__)
        rtnval = 2
        return rtnval
    mode, path = sys.argv[1], os.path.abspath(sys.argv[2])
    command = command_for(mode=mode, path=path)
    cwd = path if os.path.isdir(path) else os.path.dirname(path)
    completed = run_in_slot(command=command, cwd=cwd, timeout=600)
    sys.stdout.write(completed.stdout)
    sys.stderr.write(completed.stderr)
    rtnval = completed.returncode
    return rtnval


if __name__ == "__main__":
    sys.exit(main())
