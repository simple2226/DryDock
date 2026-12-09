"""OpenAPI contract tests for T003.

Covers REQ-API-001 to REQ-API-011. The operation list and the $ref resolver come from
apps/api/tests/conftest.py, so later API tests can reuse them.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from openapi_spec_validator import validate

# Every endpoint in specs/_seed.md section 11, as (method, path relative to the /api server).
SEED_SECTION_11 = [
    ("GET", "/auth/github/login"),
    ("GET", "/auth/github/callback"),
    ("POST", "/auth/logout"),
    ("GET", "/me"),
    ("POST", "/projects"),
    ("GET", "/projects"),
    ("GET", "/projects/{id}"),
    ("PATCH", "/projects/{id}"),
    ("DELETE", "/projects/{id}"),
    ("POST", "/projects/{id}/verify-domain"),
    ("POST", "/projects/{id}/scans"),
    ("GET", "/scans/{id}"),
    ("GET", "/scans/{id}/findings"),
    ("POST", "/findings/{id}/fix"),
    ("POST", "/findings/{id}/dismiss"),
    ("POST", "/findings/{id}/verify-live"),
    ("GET", "/fix-jobs/{id}"),
    ("GET", "/fix-jobs/{id}/patch"),
    ("POST", "/scans/{id}/share"),
    ("GET", "/r/{share_token}"),
    ("GET", "/evals/latest"),
    ("GET", "/healthz"),
    ("GET", "/readyz"),
]

# Seed section 11 says "revocable" without naming the route; the revoke route is required here.
REVOKE_SHARE = ("DELETE", "/scans/{id}/share")

PUBLIC_OPERATION_IDS = {"getSharedReport", "getLatestEvals", "healthz", "readyz"}
UNAUTHENTICATED_OPERATION_IDS = PUBLIC_OPERATION_IDS | {"authGithubLogin", "authGithubCallback"}

CONTRACTS_DIR = Path(__file__).resolve().parents[4] / "specs" / "02-contracts"


def test_openapi_document_is_valid_3_1(spec: dict[str, Any]) -> None:
    """REQ-API-001: openapi.yaml validates as OpenAPI 3.1.0 with no errors.
    The base URI lets the sibling $refs (finding.schema.json) resolve from the contracts folder."""
    assert spec["openapi"] == "3.1.0"
    validate(spec, base_uri=CONTRACTS_DIR.as_uri() + "/")


def test_operation_ids_are_unique_and_public_ones_are_exported(operations: list[Any]) -> None:
    """REQ-API-011: every operationId is unique, and the exported public set (x-public: true)
    is exactly the four public operations. getMe is not public."""
    ids = [op.operation_id for op in operations]
    assert len(ids) == len(set(ids)), "duplicate operationId"
    public = {op.operation_id for op in operations if op.public}
    assert public == PUBLIC_OPERATION_IDS
    assert "getMe" not in public


def test_unauthenticated_operations_are_exported_separately(operations: list[Any]) -> None:
    """REQ-API-011: operations with `security: []` (the OAuth routes and the public surface) are
    exported as unauthenticated, so the owner-scoping test can skip them. getMe needs a session."""
    unauthenticated = {op.operation_id for op in operations if op.unauthenticated}
    assert unauthenticated == UNAUTHENTICATED_OPERATION_IDS
    assert PUBLIC_OPERATION_IDS <= unauthenticated
    assert "getMe" not in unauthenticated


def test_every_section_11_endpoint_is_declared(operations: list[Any]) -> None:
    """REQ-API-001, REQ-API-002, REQ-API-003, REQ-API-004, REQ-API-005, REQ-API-006,
    REQ-API-007, REQ-API-008: every endpoint in seed section 11 is declared with its method, and
    the revoke route for shared reports is declared too. This is a presence check only; each
    route's behaviour (status codes, headers, bodies) is tested in the task that implements it."""
    present = {(op.method, op.path) for op in operations}
    missing = [ep for ep in [*SEED_SECTION_11, REVOKE_SHARE] if ep not in present]
    assert not missing, f"endpoints missing from openapi.yaml: {missing}"


def test_error_responses_reference_problem_media_type(
    spec: dict[str, Any],
    operations: list[Any],
    resolve_ref: Callable[[dict[str, Any], Any], Any],
) -> None:
    """REQ-API-009: every 4xx and 5xx response uses application/problem+json with the Problem
    schema. Redirects (3xx) and success codes are not error responses and are not checked."""
    problem_ref = {"$ref": "#/components/schemas/Problem"}
    checked = 0
    for op in operations:
        for code, raw in op.responses.items():
            if code[0] not in "45":
                continue
            checked += 1
            content = resolve_ref(spec, raw).get("content", {})
            where = f"{op.method} {op.path} {code}"
            assert "application/problem+json" in content, f"{where} is not problem+json"
            assert content["application/problem+json"]["schema"] == problem_ref, where
    assert checked > 0, "no error responses found; the check would pass vacuously"


def test_page_size_parameter_maximum_is_100(
    spec: dict[str, Any],
    operations: list[Any],
    resolve_ref: Callable[[dict[str, Any], Any], Any],
) -> None:
    """REQ-API-010: the page size parameter has maximum 100, and every list operation
    (one that takes a cursor) uses it."""
    limit = resolve_ref(spec, spec["components"]["parameters"]["Limit"])
    assert limit["name"] == "limit"
    assert limit["schema"]["maximum"] == 100
    list_ops = []
    for op in operations:
        params = [resolve_ref(spec, p) for p in op.parameters]
        if any(p.get("name") == "cursor" for p in params):
            list_ops.append((op, [p for p in params if p.get("name") == "limit"]))
    assert list_ops, "no cursor-paginated list operations found"
    for op, limits in list_ops:
        assert limits, f"{op.operation_id} has a cursor but no limit parameter"
        assert all(p["schema"]["maximum"] == 100 for p in limits), op.operation_id
