"""Tests for scripts/guards.py and the CI boundary wiring (T005).

Covers REQ-ARCH-001, REQ-ARCH-002, REQ-ARCH-013, REQ-EVAL-004, REQ-EVAL-009, REQ-OPS-001,
REQ-OPS-005 and REQ-SEC-013. Each guard has a passing case on the real repository and a failing
case on a temporary tree, so a guard that never fires is caught.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
GUARDS_PATH = ROOT / "scripts" / "guards.py"

_spec = importlib.util.spec_from_file_location("guards", GUARDS_PATH)
assert _spec and _spec.loader
guards = importlib.util.module_from_spec(_spec)
sys.modules["guards"] = guards
_spec.loader.exec_module(guards)


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)


def test_repository_passes_every_guard() -> None:
    """REQ-ARCH-013, REQ-EVAL-004, REQ-EVAL-009, REQ-OPS-001: the real tree has no violation."""
    assert guards.all_checks(ROOT) == []


# REQ-EVAL-004: no bench reference from product code.


def test_bench_reference_in_python_fails(tmp_path: Path) -> None:
    """REQ-EVAL-004: a product .py file that names bench/ is a violation at its line."""
    module = tmp_path / "packages" / "engine" / "drydock_engine" / "leak.py"
    module.parent.mkdir(parents=True)
    module.write_text('LABELS = "bench/labels/vs.yaml"\n', encoding="utf-8")
    assert guards.check_no_bench_references_from_product_code(tmp_path) == [
        "packages/engine/drydock_engine/leak.py:1 references bench/ (REQ-EVAL-004)"
    ]


@pytest.mark.parametrize("name", ["setup.cfg", "Dockerfile", "run.sh", "notes.txt"])
def test_bench_reference_in_any_product_file_fails(tmp_path: Path, name: str) -> None:
    """REQ-EVAL-004: the grep covers every file under packages/ and apps/, not only source
    suffixes, so a reference in a config, script or Dockerfile is caught too."""
    target = tmp_path / "apps" / "api" / name
    target.parent.mkdir(parents=True)
    target.write_text("COPY bench/labels /labels\n", encoding="utf-8")
    violations = guards.check_no_bench_references_from_product_code(tmp_path)
    assert len(violations) == 1 and name in violations[0]


def test_clean_product_tree_has_no_bench_violation(tmp_path: Path) -> None:
    """REQ-EVAL-004: product code without a bench/ reference passes."""
    module = tmp_path / "apps" / "api" / "main.py"
    module.parent.mkdir(parents=True)
    module.write_text("print('no bench here')\n", encoding="utf-8")
    assert guards.check_no_bench_references_from_product_code(tmp_path) == []


# REQ-ARCH-013: no motor in product dependency trees.


def test_motor_in_a_product_tree_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-ARCH-013: when a product package's tree contains motor, the guard reports it."""

    def fake_run(cmd: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        stdout = "drydock-api\n└── motor v3.5.0\n" if "drydock-api" in cmd else "drydock-x\n"
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

    monkeypatch.setattr(guards.subprocess, "run", fake_run)
    violations = guards.check_no_motor_in_product_packages(ROOT)
    assert violations == ["drydock-api depends on motor (REQ-ARCH-013)"]


@pytest.mark.parametrize(
    "package",
    ["drydock-api", "drydock-worker", "drydock-engine", "drydock-probe", "drydock-common"],
)
def test_product_package_has_no_motor(package: str) -> None:
    """REQ-ARCH-013: each product package's dependency tree excludes motor on the real repo."""
    result = subprocess.run(
        ["uv", "tree", "--package", package], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert "motor" not in result.stdout


# REQ-ARCH-001, REQ-ARCH-002: the API never imports engine, probe or worker.


def _lint_imports_exe() -> Path:
    name = "lint-imports.exe" if os.name == "nt" else "lint-imports"
    exe = Path(sys.executable).parent / name
    if not exe.exists():
        pytest.skip("lint-imports is not installed in this environment")
    return exe


def _write_api_project(root: Path, api_source: str) -> None:
    """A tiny project with the same contract as the real one, plus the api source under test."""
    (root / "drydock_api").mkdir()
    (root / "drydock_engine").mkdir()
    (root / "drydock_api" / "__init__.py").write_text(api_source, encoding="utf-8")
    (root / "drydock_engine" / "__init__.py").write_text("", encoding="utf-8")
    (root / "pyproject.toml").write_text(
        "[tool.importlinter]\n"
        'root_packages = ["drydock_api", "drydock_engine"]\n\n'
        "[[tool.importlinter.contracts]]\n"
        'name = "API must not import engine (REQ-ARCH-001)"\n'
        'type = "forbidden"\n'
        'source_modules = ["drydock_api"]\n'
        'forbidden_modules = ["drydock_engine"]\n',
        encoding="utf-8",
    )


def _run_lint_imports(project: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(project)}
    # import-linter prints box-drawing characters, so decode the output as UTF-8 explicitly.
    return subprocess.run(
        [str(_lint_imports_exe())],
        cwd=project,
        env=env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def test_api_importing_engine_breaks_the_contract(tmp_path: Path) -> None:
    """REQ-ARCH-001, REQ-ARCH-002: an apps/api import of the engine is reported as BROKEN."""
    _write_api_project(tmp_path, "import drydock_engine\n")
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout


def test_api_without_engine_import_keeps_the_contract(tmp_path: Path) -> None:
    """REQ-ARCH-001, REQ-ARCH-002: without the forbidden import, the contract is KEPT."""
    _write_api_project(tmp_path, "")
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "KEPT" in result.stdout


def test_real_import_contract_is_declared() -> None:
    """REQ-ARCH-001, REQ-ARCH-002: the repository's pyproject declares the API forbidden contract."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.importlinter]" in text
    for module in ("drydock_engine", "drydock_probe", "drydock_worker"):
        assert f'"{module}"' in text.split("[[tool.importlinter.contracts]]")[1]


# REQ-EVAL-009: holdout is ignored by git and denied to Claude Code.


def test_holdout_directory_is_git_ignored_in_the_repo() -> None:
    """REQ-EVAL-009: bench/holdout/ is ignored by git in the real repository."""
    result = subprocess.run(
        ["git", "check-ignore", "bench/holdout/x"], cwd=ROOT, capture_output=True, check=False
    )
    assert result.returncode == 0
    assert guards.check_holdout_is_git_ignored(ROOT) == []


def test_holdout_not_ignored_is_reported(tmp_path: Path) -> None:
    """REQ-EVAL-009: a repository without the ignore rule is reported as a violation."""
    _git_init(tmp_path)
    violations = guards.check_holdout_is_git_ignored(tmp_path)
    assert violations == ["bench/holdout/ is not git-ignored (REQ-EVAL-009)"]


def test_holdout_deny_rule_is_required(tmp_path: Path) -> None:
    """REQ-EVAL-009: settings without Read(./bench/holdout/**) are a violation."""
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(
        json.dumps({"permissions": {"deny": ["Read(./.env)"]}}), encoding="utf-8"
    )
    violations = guards.check_holdout_read_is_denied(tmp_path)
    assert len(violations) == 1 and "bench/holdout" in violations[0]


def test_holdout_deny_rule_present_passes(tmp_path: Path) -> None:
    """REQ-EVAL-009: the deny rule for holdout reads is accepted."""
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(
        json.dumps({"permissions": {"deny": [guards.HOLDOUT_DENY]}}), encoding="utf-8"
    )
    assert guards.check_holdout_read_is_denied(tmp_path) == []


# REQ-OPS-001, REQ-EVAL-009: HOLDOUT_SEED is a placeholder only.


def test_holdout_seed_placeholder_in_example_passes() -> None:
    """REQ-OPS-001, REQ-EVAL-009: .env.example lists HOLDOUT_SEED as a placeholder and the
    repository has no real seed value anywhere else."""
    assert guards.check_holdout_seed_is_placeholder_only(ROOT) == []


@pytest.mark.parametrize(
    "line",
    [
        "HOLDOUT_SEED=12345",
        "HOLDOUT_SEED: 12345",
        'HOLDOUT_SEED: "12345"',
        "HOLDOUT_SEED='12345'",
        'export HOLDOUT_SEED="98765"',
        'os.environ["HOLDOUT_SEED"] = "12345"',
    ],
)
def test_holdout_seed_real_value_outside_example_fails(tmp_path: Path, line: str) -> None:
    """REQ-EVAL-009: a real seed value, plain or quoted, in `=`, `:`, shell or Python-index form,
    outside .env.example fails."""
    _git_init(tmp_path)
    (tmp_path / ".env.example").write_text("HOLDOUT_SEED=<placeholder>\n", encoding="utf-8")
    (tmp_path / "ci.yml").write_text(f"env:\n  {line}\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    violations = guards.check_holdout_seed_is_placeholder_only(tmp_path)
    assert len(violations) == 1 and "ci.yml" in violations[0]


def test_real_seed_in_env_example_fails(tmp_path: Path) -> None:
    """REQ-OPS-001: .env.example may hold only placeholders, so a real value in it fails even
    when a placeholder line follows it."""
    _git_init(tmp_path)
    (tmp_path / ".env.example").write_text(
        "HOLDOUT_SEED=12345\nHOLDOUT_SEED=<eval-only-seed>\n", encoding="utf-8"
    )
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    violations = guards.check_holdout_seed_is_placeholder_only(tmp_path)
    assert any(".env.example:1" in v for v in violations), violations


def test_real_seed_in_non_ascii_path_fails(tmp_path: Path) -> None:
    """REQ-EVAL-009: a tracked file with a non-ASCII name is still scanned."""
    _git_init(tmp_path)
    (tmp_path / ".env.example").write_text("HOLDOUT_SEED=<placeholder>\n", encoding="utf-8")
    (tmp_path / "dócs").mkdir()
    (tmp_path / "dócs" / "ñ.md").write_text("HOLDOUT_SEED=123\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    violations = guards.check_holdout_seed_is_placeholder_only(tmp_path)
    assert len(violations) == 1 and "ñ.md" in violations[0], violations


def test_secret_reference_is_not_a_seed_value(tmp_path: Path) -> None:
    """REQ-EVAL-009: a CI secret reference (`${{ secrets.X }}`) names no value and passes."""
    _git_init(tmp_path)
    (tmp_path / ".env.example").write_text("HOLDOUT_SEED=<placeholder>\n", encoding="utf-8")
    (tmp_path / "ci.yml").write_text(
        "env:\n  HOLDOUT_SEED: ${{ secrets.HOLDOUT_SEED }}\n", encoding="utf-8"
    )
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    assert guards.check_holdout_seed_is_placeholder_only(tmp_path) == []


@pytest.mark.parametrize(
    "line",
    [
        "Set HOLDOUT_SEED=<your-seed> locally.",
        'HOLDOUT_SEED: "<your-seed>"',
        'env: { HOLDOUT_SEED: "" }',
    ],
)
def test_holdout_seed_placeholder_outside_example_is_not_a_violation(
    tmp_path: Path, line: str
) -> None:
    """REQ-EVAL-009: naming the variable with a placeholder (`<...>`, plain or quoted) or an empty
    value is allowed anywhere."""
    _git_init(tmp_path)
    (tmp_path / ".env.example").write_text("HOLDOUT_SEED=<placeholder>\n", encoding="utf-8")
    (tmp_path / "doc.md").write_text(line + "\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    assert guards.check_holdout_seed_is_placeholder_only(tmp_path) == []


# REQ-OPS-005, REQ-SEC-013: CI runs the gates in the required order.


def _load_ci() -> dict[str, Any]:
    return yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))


def test_ci_jobs_form_the_required_chain() -> None:
    """REQ-OPS-005, REQ-SEC-013: each job's `needs` points at the one before it, so the order is
    lint and types, unit tests, eval-detect gate, dogfood, pip-audit, npm audit, gitleaks."""
    jobs = _load_ci()["jobs"]
    order = [
        "lint-and-types",
        "unit-tests",
        "eval-detect",
        "dogfood",
        "pip-audit",
        "npm-audit",
        "gitleaks",
    ]
    assert list(jobs) == order
    assert "needs" not in jobs["lint-and-types"]
    for previous, job in zip(order, order[1:], strict=False):
        assert jobs[job].get("needs") == previous, f"{job} must need {previous}"


def test_ci_lint_job_runs_the_boundary_and_guard_checks() -> None:
    """REQ-ARCH-001, REQ-ARCH-002, REQ-ARCH-013, REQ-EVAL-004, REQ-EVAL-009: lint-and-types runs
    make ci-local, which holds the import contract and the guards, so CI enforces them."""
    steps = [str(step.get("run", "")) for step in _load_ci()["jobs"]["lint-and-types"]["steps"]]
    assert any("make ci-local" in step for step in steps)


def test_ci_lint_job_sets_ci_true() -> None:
    """REQ-OPS-005: the lint job runs with CI=true, so a missing make fails tests rather than
    skipping them, and the guards run on the GitHub runner, not only locally."""
    lint = _load_ci()["jobs"]["lint-and-types"]
    assert lint["runs-on"] == "ubuntu-latest"
    assert str(lint.get("env", {}).get("CI")) == "true"


def test_ci_pip_audit_audits_the_locked_dependencies() -> None:
    """REQ-SEC-013: pip-audit reads the project's locked dependencies, not its own environment."""
    steps = [str(step.get("run", "")) for step in _load_ci()["jobs"]["pip-audit"]["steps"]]
    export = [i for i, s in enumerate(steps) if "uv export" in s]
    audit = [i for i, s in enumerate(steps) if "pip-audit -r" in s]
    assert export and audit and export[0] < audit[0], steps
