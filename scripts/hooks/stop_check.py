"""Stop hook: run `make check-fast`; on failure print its output to stderr and exit 2.

Exit 2 makes Claude Code continue the turn with the stderr text as feedback.
The child process inherits os.environ (Windows needs SystemRoot and ComSpec). If GNU make is not
on PATH, print one line and exit 2: install make or restart the terminal.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    # Hooks inherit the session's shell cwd, which may be any subfolder: anchor to the repo root.
    os.chdir(ROOT)
    make = shutil.which("make")
    if make is None:
        print("make not found on PATH: install GNU make or restart the terminal", file=sys.stderr)
        return 2
    result = subprocess.run(
        [make, "check-fast"],
        cwd=ROOT,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return 0
    print("make check-fast failed. Fix these before stopping:", file=sys.stderr)
    print(result.stdout[-4000:], file=sys.stderr)
    print(result.stderr[-4000:], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
