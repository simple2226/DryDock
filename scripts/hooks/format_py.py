"""PostToolUse hook (Edit|Write): format and lint-fix the edited Python file.

Reads the hook payload from stdin. Always exits 0 so a formatting problem never blocks an edit.
Runs through `uv run` so it works on Windows without jq or bash.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def edited_path(payload: dict) -> Path | None:
    tool_input = payload.get("tool_input") or {}
    file_path = tool_input.get("file_path")
    return Path(file_path) if file_path else None


def main() -> int:
    # Hooks inherit the session's shell cwd, which may be any subfolder: anchor to the repo root
    # so ruff picks up the root pyproject config. The payload's file_path is absolute.
    os.chdir(ROOT)
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    path = edited_path(payload)
    if path is None or path.suffix != ".py" or not path.is_file():
        return 0
    # Lint fixes first: removing imports can leave blank lines that only the formatter cleans up.
    for args in (["ruff", "check", "--fix", str(path)], ["ruff", "format", str(path)]):
        try:
            subprocess.run(["uv", "run", *args], capture_output=True, text=True, check=False)
        except OSError:
            # uv missing: nothing to do, and an edit must never be blocked.
            return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
