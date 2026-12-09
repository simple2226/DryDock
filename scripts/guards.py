"""Repository guards run by `make ci-local` and CI (T005).

Each check returns a list of violation strings. An empty list passes. `main()` prints every
violation and exits 1 if there is any. The checks are plain functions so scripts/tests can call them
against temporary trees.

Covers REQ-ARCH-013 (no motor in product packages), REQ-EVAL-004 (no bench references from product
code), REQ-EVAL-009 (holdout structure) and REQ-OPS-001 (HOLDOUT_SEED placeholder only).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PRODUCT_PACKAGES = [
    "drydock-api",
    "drydock-worker",
    "drydock-engine",
    "drydock-probe",
    "drydock-common",
]
PRODUCT_DIRS = ["packages", "apps"]
# Directories that hold generated or third-party files, not product source.
SKIP_DIR_NAMES = {"node_modules", "__pycache__", ".venv", "dist", ".pytest_cache"}
HOLDOUT_DENY = "Read(./bench/holdout/**)"
# The guard's own files name the patterns they check for, so the seed check skips them.
SEED_CHECK_EXCLUDES = {"scripts/guards.py", "scripts/tests/test_guards.py"}
# A real seed value, plain or quoted, in `=`, `:`, shell or Python-index form:
# `HOLDOUT_SEED=1234`, `HOLDOUT_SEED: "1234"`, `os.environ["HOLDOUT_SEED"] = "1234"`.
# A placeholder (`<...>`) or an empty value does not match.
SEED_VALUE_PATTERN = r"HOLDOUT_SEED[\"']?\]?\s*[=:]\s*[\"'`]?[^\s<\"'`$]"


def check_no_motor_in_product_packages(root: Path = ROOT) -> list[str]:
    """REQ-ARCH-013: no product package depends (directly or transitively) on motor.
    The bench group is not part of these trees, so it is exempt."""
    violations: list[str] = []
    for package in PRODUCT_PACKAGES:
        result = subprocess.run(
            ["uv", "tree", "--package", package],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            violations.append(f"uv tree --package {package} failed: {result.stderr.strip()}")
            continue
        if re.search(r"\bmotor\b", result.stdout):
            violations.append(f"{package} depends on motor (REQ-ARCH-013)")
    return violations


def _product_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for directory in PRODUCT_DIRS:
        base = root / directory
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if SKIP_DIR_NAMES & set(path.relative_to(base).parts):
                continue
            files.append(path)
    return files


def check_no_bench_references_from_product_code(root: Path = ROOT) -> list[str]:
    """REQ-EVAL-004: engine, agents and apps never reference `bench/`. Every file under
    packages/ and apps/ is searched, whatever its suffix (config, scripts and Dockerfiles too)."""
    violations: list[str] = []
    for path in _product_files(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if "bench/" in line:
                rel = path.relative_to(root).as_posix()
                violations.append(f"{rel}:{number} references bench/ (REQ-EVAL-004)")
    return violations


def check_holdout_is_git_ignored(root: Path = ROOT) -> list[str]:
    """REQ-EVAL-009: bench/holdout/ is git-ignored, so holdout files can never be committed."""
    result = subprocess.run(
        ["git", "check-ignore", "-q", "bench/holdout/x"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return ["bench/holdout/ is not git-ignored (REQ-EVAL-009)"]
    return []


def check_holdout_read_is_denied(root: Path = ROOT) -> list[str]:
    """REQ-EVAL-009: .claude/settings.json denies Read(./bench/holdout/**) as defence in depth.
    No Grep or Glob rule is required: those tools are covered by Read deny rules."""
    settings_path = root / ".claude" / "settings.json"
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f".claude/settings.json cannot be read: {exc}"]
    deny = settings.get("permissions", {}).get("deny", [])
    if HOLDOUT_DENY not in deny:
        return [f".claude/settings.json does not deny {HOLDOUT_DENY} (REQ-EVAL-009)"]
    return []


def check_holdout_seed_is_placeholder_only(root: Path = ROOT) -> list[str]:
    """REQ-EVAL-009, REQ-OPS-001: HOLDOUT_SEED has a value only as a placeholder in .env.example.
    Any tracked file with a real `HOLDOUT_SEED=<value>` or `HOLDOUT_SEED: <value>` is a violation,
    except the guard's own files, which name the pattern."""
    env_example = root / ".env.example"
    violations: list[str] = []
    example_value = None
    if env_example.exists():
        for line in env_example.read_text(encoding="utf-8").splitlines():
            if line.startswith("HOLDOUT_SEED="):
                example_value = line.partition("=")[2].strip()
    if example_value is None:
        violations.append(".env.example does not list HOLDOUT_SEED (REQ-OPS-001)")
    elif not example_value.startswith("<"):
        violations.append(".env.example HOLDOUT_SEED is not a placeholder (REQ-EVAL-009)")

    # Matching is done in Python, not `git grep -E`: POSIX bracket expressions treat backslashes
    # literally, so the same pattern would behave differently on each side.
    # -z: NUL-separated, so non-ASCII paths come through unquoted and are not silently skipped.
    listed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if listed.returncode != 0:
        return [*violations, f"git ls-files failed: {listed.stderr.strip()}"]
    pattern = re.compile(SEED_VALUE_PATTERN)
    # .env.example is scanned too: a real value there is as bad as anywhere else (REQ-OPS-001).
    for rel in filter(None, listed.stdout.split("\0")):
        if rel in SEED_CHECK_EXCLUDES:
            continue
        path = root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                violations.append(
                    f"HOLDOUT_SEED value outside .env.example: {rel}:{number} (REQ-EVAL-009)"
                )
    return violations


def all_checks(root: Path = ROOT) -> list[str]:
    return [
        *check_no_motor_in_product_packages(root),
        *check_no_bench_references_from_product_code(root),
        *check_holdout_is_git_ignored(root),
        *check_holdout_read_is_denied(root),
        *check_holdout_seed_is_placeholder_only(root),
    ]


def main() -> int:
    violations = all_checks(ROOT)
    for violation in violations:
        print(f"guard failed: {violation}", file=sys.stderr)
    if violations:
        return 1
    print("guards: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
