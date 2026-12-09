"""Stop hook: run `make check-fast`; on failure print its output to stderr and exit 2.

Exit 2 makes Claude Code continue the turn with the stderr text as feedback.
Requires GNU make on PATH (see the Makefile header).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    try:
        result = subprocess.run(
            ["make", "check-fast"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        print(f"stop hook: could not run make check-fast: {exc}", file=sys.stderr)
        return 2
    if result.returncode == 0:
        return 0
    print("make check-fast failed. Fix these before stopping:", file=sys.stderr)
    print(result.stdout[-4000:], file=sys.stderr)
    print(result.stderr[-4000:], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
