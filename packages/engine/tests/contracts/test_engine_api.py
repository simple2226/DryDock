"""Engine API contract tests (T004).

Covers REQ-ENG-001. The signatures in specs/02-contracts/engine-api.md are compared with the stub
modules by AST, so a changed name, parameter, annotation or default fails. Stubs raise
NotImplementedError until the implementing tasks land.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import re
from pathlib import Path
from typing import Any

import pytest
from drydock_engine import api, dsl, types
from drydock_engine.rules import base

ROOT = Path(__file__).resolve().parents[4]
ENGINE_API = ROOT / "specs" / "02-contracts" / "engine-api.md"
STUB_MODULES = {
    "packages/engine/drydock_engine/types.py": types,
    "packages/engine/drydock_engine/api.py": api,
    "packages/engine/drydock_engine/rules/base.py": base,
    "packages/engine/drydock_engine/dsl.py": dsl,
}


def _contract_blocks() -> dict[str, ast.Module]:
    """Return {module path: parsed block} for each ```python block in engine-api.md."""
    text = ENGINE_API.read_text(encoding="utf-8")
    blocks: dict[str, ast.Module] = {}
    for body in re.findall(r"```python\n(.*?)```", text, re.S):
        first = body.splitlines()[0]
        assert first.startswith("# packages/engine/"), f"unlabelled block: {first}"
        blocks[first.removeprefix("# ").strip()] = ast.parse(body)
    return blocks


def _is_docstring(node: ast.stmt) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _members(body: list[ast.stmt]) -> dict[str, ast.stmt]:
    """Named members of a module or class body. Imports and docstrings are not members."""
    found: dict[str, ast.stmt] = {}
    for node in body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) or _is_docstring(node):
            continue
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            found[node.name] = node
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            found[node.target.id] = node
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            found[node.targets[0].id] = node
    return found


def _signature(node: ast.stmt) -> tuple[Any, ...]:
    """The part of a member that the contract fixes."""
    if isinstance(node, ast.FunctionDef):
        return ("def", ast.dump(node.args), ast.dump(node.returns) if node.returns else None)
    if isinstance(node, ast.ClassDef):
        return (
            "class",
            tuple(ast.dump(b) for b in node.bases),
            tuple(ast.dump(d) for d in node.decorator_list),
        )
    if isinstance(node, ast.AnnAssign):
        value = ast.dump(node.value) if node.value else None
        return ("field", ast.dump(node.annotation), value)
    assert isinstance(node, ast.Assign)
    return ("alias", ast.dump(node.value))


def _compare_body(where: str, contract: list[ast.stmt], stub: list[ast.stmt]) -> list[str]:
    """Return a list of mismatches between a contract body and a stub body."""
    problems: list[str] = []
    want = _members(contract)
    have = _members(stub)
    for name, node in want.items():
        if name not in have:
            problems.append(f"{where}.{name} is missing from the stub")
            continue
        if _signature(node) != _signature(have[name]):
            problems.append(f"{where}.{name} differs from engine-api.md")
        stub_node = have[name]
        if isinstance(node, ast.ClassDef) and isinstance(stub_node, ast.ClassDef):
            problems.extend(_compare_body(f"{where}.{name}", node.body, stub_node.body))
    for name in have:
        # Underscore names (private helpers and dunders such as __init__) are not contract.
        if name in want or name.startswith("_"):
            continue
        problems.append(f"{where}.{name} is public but not in engine-api.md")
    return problems


def test_stub_names_and_signatures_match_engine_api_md() -> None:
    """REQ-ENG-001: every type and function in engine-api.md exists in the stub with the same
    name and signature, and the stub exports no public name the contract does not list."""
    problems: list[str] = []
    blocks = _contract_blocks()
    assert set(blocks) == set(STUB_MODULES), "engine-api.md and the stub list differ"
    for path, contract in blocks.items():
        stub_source = (ROOT / path).read_text(encoding="utf-8")
        stub = ast.parse(stub_source)
        problems.extend(_compare_body(path, contract.body, stub.body))
    assert problems == [], "\n".join(problems)


def test_comparison_catches_a_changed_signature_and_an_extra_public_name() -> None:
    """REQ-ENG-001: the comparison itself fails on drift, so the passing test is meaningful.
    A list annotation where the contract has Sequence, and an unlisted public function, must be
    reported."""
    contract = _contract_blocks()["packages/engine/drydock_engine/api.py"]
    drifted = ast.parse(
        (ROOT / "packages/engine/drydock_engine/api.py")
        .read_text(encoding="utf-8")
        .replace(
            "files: Sequence[SourceFile]) -> RouteIndex", "files: list[SourceFile]) -> RouteIndex"
        )
        + "\n\ndef sneaky_public() -> None:\n    pass\n"
    )
    problems = _compare_body("api.py", contract.body, drifted.body)
    assert any("index_routes differs" in p for p in problems), problems
    assert any("sneaky_public is public" in p for p in problems), problems


def test_index_routes_and_run_rules_take_only_contract_inputs() -> None:
    """REQ-ENG-001: run_rules and index_routes accept only SourceFile, Config and the index."""
    assert list(inspect.signature(api.index_routes).parameters) == ["files"]
    assert list(inspect.signature(api.run_rules).parameters) == ["index", "files", "config"]


@pytest.mark.parametrize(
    "call",
    [
        lambda: api.index_routes(()),
        lambda: api.run_rules(None, (), None),  # type: ignore[arg-type]
        lambda: api.fingerprint("DD-AUTH", "a.py", None, "x"),
        lambda: api.redact("secret"),
        lambda: dsl.compile_rules(()),
    ],
)
def test_stubs_raise_not_implemented(call: Any) -> None:
    """REQ-ENG-001: the stubs are explicit placeholders, not silent no-ops."""
    with pytest.raises(NotImplementedError):
        call()


def test_config_error_carries_path_and_reason() -> None:
    """REQ-ENG-001: ConfigError(path, reason) exposes the JSON path and reason of the problem."""
    error = dsl.ConfigError("custom_rules[0].id", "must not start with DD-")
    assert error.path == "custom_rules[0].id"
    assert error.reason == "must not start with DD-"


@pytest.mark.parametrize("cls", [types.SourceFile, types.Config, types.RouteIndex, types.Finding])
def test_contract_dataclasses_are_frozen(cls: type) -> None:
    """REQ-ENG-001: the contract types are frozen dataclasses, so they cannot change after build."""
    assert dataclasses.is_dataclass(cls)
    assert cls.__dataclass_params__.frozen  # type: ignore[attr-defined]


def test_cors_config_is_contracts_v2() -> None:
    """REQ-ENG-006, REQ-ENG-017 (ADR-017, contracts-v2): `allow_origins` may be None (unknown),
    and `origins_from_env` (default False) records an env-var default as the origin source."""
    fields = {f.name: f for f in dataclasses.fields(types.CorsConfig)}
    assert list(fields) == [
        "file",
        "lineno",
        "allow_origins",
        "allow_origin_regex",
        "allow_credentials",
        "origins_from_env",
    ]
    assert fields["allow_origins"].type == tuple[str, ...] | None
    assert fields["origins_from_env"].default is False
    unknown = types.CorsConfig("a.py", 1, None, None, None)
    assert unknown.allow_origins is None and unknown.origins_from_env is False
    assert "contracts-v2" in ENGINE_API.read_text(encoding="utf-8").splitlines()[0]
