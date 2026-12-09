"""Stop hook: run the fast gate; on failure print its output to stderr and exit 2.

Exit 2 makes Claude Code continue the turn with the stderr text as feedback.

The gate is `make check-fast`. If `make` is not on the hook process's PATH (it may predate a
PATH change, for example after installing make with winget), the same four commands run directly
through `uv`. Keep GATES in step with the check-fast recipe in the Makefile.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ["packages/engine", "packages/probe", "packages/common", "apps/api", "apps/worker"]

# Mirrors check-fast in the Makefile. pytest exit code 5 (no tests collected) is a pass.
GATES: list[list[str]] = [
    ["uv", "run", "ruff", "check", *PRODUCT],
    ["uv", "run", "ruff", "format", "--check", *PRODUCT],
    ["uv", "run", "pyright"],
    ["uv", "run", "pytest", "-q", "-m", "not slow"],
]


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)


def run_gate() -> subprocess.CompletedProcess[str] | None:
    """Run make check-fast when make is available; otherwise run GATES directly."""
    if shutil.which("make"):
        return run(["make", "check-fast"])
    print("stop hook: make not on PATH; running the check-fast gates directly", file=sys.stderr)
    for cmd in GATES:
        result = run(cmd)
        if cmd[-2:] == ["-m", "not slow"] and result.returncode == 5:
            continue
        if result.returncode != 0:
            return result
    return None


def main() -> int:
    try:
        result = run_gate()
    except OSError as exc:
        print(f"stop hook: could not run the check-fast gate: {exc}", file=sys.stderr)
        return 2
    if result is None:
        return 0
    print("check-fast failed. Fix these before stopping:", file=sys.stderr)
    print(result.stdout[-4000:], file=sys.stderr)
    print(result.stderr[-4000:], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
