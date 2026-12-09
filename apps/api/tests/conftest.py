"""Shared API test fixtures (T003), visible to every test under apps/api/tests/.

`operations` is the exported route list. Each entry has its operationId, method, path and two flags:
- `unauthenticated`: the operation declares `security: []` (no session needed). This covers the
  OAuth routes as well as the public ones.
- `public`: the operation is marked `x-public: true` (the read-only public surface).
Later owner-scoping tests (REQ-SEC-006) must skip `unauthenticated` operations (REQ-API-011).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import yaml

SPEC_PATH = Path(__file__).resolve().parents[3] / "specs" / "02-contracts" / "openapi.yaml"
HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options")


@dataclass(frozen=True)
class Operation:
    method: str
    path: str
    operation_id: str
    public: bool
    unauthenticated: bool
    responses: dict[str, Any]
    parameters: list[Any]


def resolve(spec: dict[str, Any], node: Any) -> Any:
    """Follow local $ref pointers (#/components/...) until a concrete node is reached."""
    while isinstance(node, dict) and "$ref" in node:
        ref = node["$ref"]
        assert ref.startswith("#/"), f"only local refs are supported: {ref}"
        target: Any = spec
        for part in ref[2:].split("/"):
            target = target[part]
        node = target
    return node


@pytest.fixture(scope="session")
def resolve_ref() -> Callable[[dict[str, Any], Any], Any]:
    """Fixture form of resolve(), for tests that cannot import this module."""
    return resolve


@pytest.fixture(scope="session")
def spec() -> dict[str, Any]:
    return yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def operations(spec: dict[str, Any]) -> list[Operation]:
    found: list[Operation] = []
    for path, item in spec["paths"].items():
        for method in HTTP_METHODS:
            if method not in item:
                continue
            op = item[method]
            found.append(
                Operation(
                    method=method.upper(),
                    path=path,
                    operation_id=op["operationId"],
                    public=op.get("x-public") is True,
                    unauthenticated=op.get("security") == [],
                    responses={str(code): resp for code, resp in op.get("responses", {}).items()},
                    parameters=list(item.get("parameters", [])) + list(op.get("parameters", [])),
                )
            )
    return found
