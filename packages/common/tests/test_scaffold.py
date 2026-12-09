"""Scaffold acceptance tests for T001.

Covers REQ-ARCH-012, REQ-OPS-001 and REQ-OPS-008 to REQ-OPS-013.
Target tests read the commands that `make -n` prints, so they check what each recipe runs.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]

MAKE_TARGETS = [
    "setup",
    "check-fast",
    "check",
    "test",
    "eval-detect",
    "eval-fix",
    "bench-labels",
    "up",
    "down",
]

REQUIRED_ENV = [
    "MONGO_URL",
    "SESSION_SECRET",
    "PUBLIC_BASE_URL",
    "GITHUB_CLIENT_ID",
    "GITHUB_CLIENT_SECRET",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "LLM_MODEL_FIX",
    "LLM_MODEL_TRIAGE",
    "LLM_ALLOW_FREE_TIER_FOR_USER_CODE",
    "DAILY_LLM_BUDGET_INR",
    "SENTRY_DSN",
    "HOLDOUT_SEED",
]


def locate_make() -> str:
    """Find GNU make on PATH. Skip when it is missing, but fail when CI=true so CI cannot skip."""
    make = shutil.which("make")
    if make is None:
        if os.environ.get("CI") == "true":
            pytest.fail("make not found on PATH (CI=true, so this must not be skipped)")
        pytest.skip("make not installed; install GNU make or restart the terminal")
    return make


def run_make(*args: str) -> subprocess.CompletedProcess[str]:
    # Inherit the full environment (SystemRoot, ComSpec, PATH...) so Windows child processes work.
    return subprocess.run(
        [locate_make(), *args],
        cwd=ROOT,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        check=False,
    )


def dry_run(target: str, *extra: str) -> str:
    """Return the commands `make -n <target>` would run."""
    result = run_make("-n", target, *extra)
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_python_is_pinned_to_312() -> None:
    """REQ-ARCH-012: Python 3.12 is pinned in .python-version and requires-python."""
    assert (ROOT / ".python-version").read_text().strip() == "3.12"
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert re.search(r'requires-python\s*=\s*">=3\.12', pyproject), pyproject


def test_env_example_lists_required_variables_as_placeholders() -> None:
    """REQ-OPS-001: .env.example names every required variable and holds placeholders only."""
    lines = (ROOT / ".env.example").read_text().splitlines()
    values: dict[str, str] = {}
    for line in lines:
        if "=" in line and not line.lstrip().startswith("#"):
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    missing = [name for name in REQUIRED_ENV if name not in values]
    assert not missing, f"missing variables: {missing}"
    secret_names = [name for name in REQUIRED_ENV if re.search(r"SECRET|KEY|DSN|HOLDOUT", name)]
    real_looking = [
        name for name in secret_names if values[name] and not values[name].startswith("<")
    ]
    assert not real_looking, f"secret-bearing variables with real-looking values: {real_looking}"


@pytest.mark.parametrize("target", MAKE_TARGETS)
def test_every_developer_target_is_declared(target: str) -> None:
    """REQ-OPS-008, REQ-OPS-009, REQ-OPS-010, REQ-OPS-011, REQ-OPS-012, REQ-OPS-013:
    every developer target is declared in the Makefile and has a recipe."""
    assert dry_run(target).strip(), f"no recipe for {target}"


def test_setup_runs_uv_sync() -> None:
    """REQ-OPS-008: make setup runs uv sync."""
    assert "uv sync" in dry_run("setup")


def test_check_fast_runs_the_four_gates() -> None:
    """REQ-OPS-008: check-fast runs ruff check, ruff format --check, pyright,
    and pytest -m "not slow"."""
    commands = dry_run("check-fast")
    assert "ruff check" in commands
    assert "ruff format --check" in commands
    assert "uv run pyright" in commands
    assert 'pytest -q -m "not slow"' in commands


def test_check_fast_treats_pytest_exit_5_as_success() -> None:
    """REQ-OPS-008, REQ-OPS-009: pytest exit code 5 (no tests collected) passes
    in check-fast and test."""
    assert "-eq 5" in dry_run("check-fast")
    assert "-eq 5" in dry_run("test")


def test_check_runs_check_fast_and_every_existing_suite() -> None:
    """REQ-OPS-009: check runs check-fast plus test, test-contracts, test-openapi, test-engine,
    bench-count and ci-local."""
    commands = dry_run("check")
    assert "ruff check" in commands, "check must include check-fast"
    suites = ["test", "test-contracts", "test-openapi", "test-engine", "bench-count", "ci-local"]
    for suite in suites:
        # Whole-word match, so "test" does not match inside "test-contracts" or "pytest".
        assert re.search(rf"(?<![\w-]){re.escape(suite)}(?![\w-])", commands), (
            f"check does not run {suite}"
        )


def test_test_target_runs_full_pytest() -> None:
    """REQ-OPS-009: make test runs pytest with no marker filter."""
    commands = dry_run("test")
    assert "uv run pytest -q" in commands
    assert "not slow" not in commands


def test_bench_labels_is_declared_for_t035() -> None:
    """REQ-OPS-012: make bench-labels exists and points at its implementing task."""
    assert "T035" in dry_run("bench-labels")


def test_eval_detect_forwards_rule_filter() -> None:
    """REQ-OPS-010: make eval-detect RULE=<id> names that rule in the command it prints."""
    assert "RULE=DD-AUTH" in dry_run("eval-detect", "RULE=DD-AUTH")


def test_eval_detect_runs_all_rules_without_rule_filter() -> None:
    """REQ-OPS-010: without RULE, eval-detect runs all rules (no RULE= in the output)."""
    assert "RULE=" not in dry_run("eval-detect")


def test_eval_fix_with_no_arguments_exits_2_and_says_suite() -> None:
    """REQ-OPS-011: eval-fix with no arguments exits 2, names SUITE, and starts nothing."""
    result = run_make("eval-fix")
    assert result.returncode == 2, result.stdout + result.stderr
    assert "SUITE must be smoke or full" in result.stderr


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("eval-fix", "SUITE=tiny", "MODEL=gemini"), "SUITE must be smoke or full"),
        (("eval-fix", "SUITE=smoke", "MODEL=gpt"), "MODEL must be gemini or claude"),
    ],
)
def test_eval_fix_rejects_other_values_with_message(args: tuple[str, ...], message: str) -> None:
    """REQ-OPS-011: SUITE and MODEL accept only the listed values; others exit 2 with a message."""
    result = run_make(*args)
    assert result.returncode == 2, result.stdout + result.stderr
    assert message in result.stderr


def test_eval_fix_accepts_listed_values() -> None:
    """REQ-OPS-011: SUITE=smoke MODEL=gemini passes validation and reaches the T082 stub."""
    result = run_make("eval-fix", "SUITE=smoke", "MODEL=gemini")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "T082" in result.stdout


def test_up_and_down_run_docker_compose_for_mongo() -> None:
    """REQ-OPS-013: make up starts the mongo service and make down stops the stack."""
    assert "docker compose up -d mongo" in dry_run("up")
    assert "docker compose down" in dry_run("down")


@pytest.mark.slow
def test_compose_defines_one_mongo_service_with_named_volume() -> None:
    """REQ-OPS-013: docker-compose.yml defines one mongo service and a named volume.

    Marked slow because it needs the docker CLI, so it is excluded from check-fast.
    """
    result = subprocess.run(
        ["docker", "compose", "-f", str(ROOT / "docker-compose.yml"), "config", "--format", "json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    config = json.loads(result.stdout)
    assert list(config["services"]) == ["mongo"]
    assert config["volumes"], "no named volume declared"
