"""Layer 1 policy validation and public_routes globs (T024).

Covers REQ-DSL-001, REQ-DSL-002, REQ-DSL-004, REQ-DSL-005. The scan-level half of REQ-DSL-005
(scan status `failed`, no `stages` entries) is asserted by the pipeline in T062; here we prove the
engine side: validation raises before any `Config` exists, with the exact path and reason, and the
error maps to a `config_invalid` Problem.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, cast

import jsonschema
import pytest
from drydock_engine.config import layer1
from drydock_engine.config.layer1 import (
    BUILTIN_RULE_IDS,
    CONFIG_INVALID,
    LAYER1_KEYS,
    config_invalid_problem,
    is_public_route,
    route_matches,
    validate_layer1,
)
from drydock_engine.dsl import ConfigError

ROOT = Path(__file__).resolve().parents[4]
SCHEMA = json.loads((ROOT / "specs" / "02-contracts" / "config.schema.json").read_text("utf-8"))
OPENAPI_PROBLEM_REQUIRED = ("type", "title", "status")


def _error(data: object) -> ConfigError:
    with pytest.raises(ConfigError) as info:
        validate_layer1(data)
    return info.value


# --- REQ-DSL-001: top-level keys -------------------------------------------------------------


def test_layer1_keys_are_exactly_the_seven_from_the_schema() -> None:
    """REQ-DSL-001: the accepted top-level keys are the seven listed in config.schema.json."""
    assert set(LAYER1_KEYS) == set(SCHEMA["properties"])
    assert len(LAYER1_KEYS) == 7


def test_empty_document_is_valid_and_sets_nothing() -> None:
    """REQ-DSL-001: an empty drydock.yaml (or one that is only `null`) sets no keys."""
    assert validate_layer1({}) == {}
    assert validate_layer1(None) == {}


def test_all_seven_keys_are_accepted() -> None:
    """REQ-DSL-001, REQ-DSL-002: a document using every allowed key validates and normalises."""
    doc = {
        "rules": {"DD-AUTH": {"enabled": False}, "DD-CORS": {"severity": "low"}},
        "auth_dependencies": ["get_current_user", "deps.require_admin"],
        "owner_fields": ["owner_id", "user_id"],
        "public_routes": ["/health", "/api/auth/*"],
        "sensitive_collections": ["users"],
        "sensitive_fields": ["password_hash"],
        "custom_rules": [{"id": "ACME-ADMIN-001"}],
    }
    policy = validate_layer1(doc)
    assert policy == {
        "rules": {"DD-AUTH": {"enabled": False}, "DD-CORS": {"severity": "low"}},
        "auth_dependencies": ("get_current_user", "deps.require_admin"),
        "owner_fields": ("owner_id", "user_id"),
        "public_routes": ("/health", "/api/auth/*"),
        "sensitive_collections": ("users",),
        "sensitive_fields": ("password_hash",),
        "custom_rules": ({"id": "ACME-ADMIN-001"},),
    }


def test_only_keys_that_are_set_appear_in_the_policy() -> None:
    """REQ-DSL-001: unset keys are absent, so precedence (T026) can let them inherit."""
    assert validate_layer1({"owner_fields": ["tenant_id"]}) == {"owner_fields": ("tenant_id",)}


@pytest.mark.parametrize("key", ["rule", "ignore", "Rules", "public-routes", "version"])
def test_unknown_top_level_key_fails_with_the_key_path(key: str) -> None:
    """REQ-DSL-001: any other top-level key is a validation error naming the key path."""
    err = _error({"rules": {}, key: True})
    assert err.path == key
    assert "unknown key" in err.reason


@pytest.mark.parametrize("doc", [[], "rules: {}", 3, True])
def test_document_must_be_a_mapping(doc: object) -> None:
    """REQ-DSL-001, REQ-DSL-005: a non-mapping document fails at the root path."""
    err = _error(doc)
    assert err.path == "$"
    assert "mapping" in err.reason


# --- REQ-DSL-002: rules.<ID> ------------------------------------------------------------------


def test_builtin_rule_ids_cover_the_engine_catalog() -> None:
    """REQ-DSL-002: known rule IDs are the 13 built-ins of 03-engine.md (REQ-ENG-013..024)."""
    assert BUILTIN_RULE_IDS == frozenset(
        {
            "DD-AUTH", "DD-IDOR", "DD-NOSQLI", "DD-MASS", "DD-CORS", "DD-SECRET", "DD-BUNDLE",
            "DD-LEAK", "DD-PAGE", "DD-JWT", "DD-RATE", "DD-HEADERS", "DD-DOCS",
        }
    )  # fmt: skip


@pytest.mark.parametrize("rule_id", sorted(BUILTIN_RULE_IDS))
@pytest.mark.parametrize("enabled", [True, False])
def test_enabled_accepts_a_bool_for_every_builtin(rule_id: str, enabled: bool) -> None:
    """REQ-DSL-002: `rules.<ID>.enabled` accepts a bool for every built-in rule."""
    assert validate_layer1({"rules": {rule_id: {"enabled": enabled}}}) == {
        "rules": {rule_id: {"enabled": enabled}}
    }


@pytest.mark.parametrize("severity", ["critical", "high", "medium", "low", "info"])
def test_severity_accepts_each_level(severity: str) -> None:
    """REQ-DSL-002: `rules.<ID>.severity` accepts critical|high|medium|low|info."""
    policy = validate_layer1({"rules": {"DD-IDOR": {"severity": severity, "enabled": True}}})
    assert policy.get("rules") == {"DD-IDOR": {"severity": severity, "enabled": True}}


def test_rule_entry_may_be_empty() -> None:
    """REQ-DSL-002: both fields are optional, as in the schema."""
    assert validate_layer1({"rules": {"DD-AUTH": {}}}) == {"rules": {"DD-AUTH": {}}}


@pytest.mark.parametrize("rule_id", ["DD-NOPE", "DD-auth", "dd-AUTH", "ACME-ADMIN-001", "DD-"])
def test_unknown_rule_id_fails(rule_id: str) -> None:
    """REQ-DSL-002: an unknown rule ID (e.g. DD-NOPE) is a validation error at rules.<ID>."""
    err = _error({"rules": {rule_id: {"enabled": False}}})
    assert err.path == f"rules.{rule_id}"
    assert "unknown rule id" in err.reason


@pytest.mark.parametrize(
    ("entry", "path", "fragment"),
    [
        ({"enabled": "yes"}, "rules.DD-AUTH.enabled", "boolean"),
        ({"enabled": 1}, "rules.DD-AUTH.enabled", "boolean"),
        ({"enabled": None}, "rules.DD-AUTH.enabled", "boolean"),
        ({"severity": "urgent"}, "rules.DD-AUTH.severity", "one of"),
        ({"severity": "HIGH"}, "rules.DD-AUTH.severity", "one of"),
        ({"severity": 3}, "rules.DD-AUTH.severity", "one of"),
        ({"disabled": True}, "rules.DD-AUTH.disabled", "unknown key"),
    ],
)
def test_bad_rule_fields_fail_with_exact_path(
    entry: dict[str, object], path: str, fragment: str
) -> None:
    """REQ-DSL-002, REQ-DSL-005: each bad field fails at rules.<ID>.<field> with a reason."""
    err = _error({"rules": {"DD-AUTH": entry}})
    assert err.path == path
    assert fragment in err.reason


@pytest.mark.parametrize(
    ("rules", "path"),
    [([], "rules"), ("DD-AUTH", "rules"), ({"DD-AUTH": False}, "rules.DD-AUTH")],
)
def test_rules_wrong_shape_fails(rules: object, path: str) -> None:
    """REQ-DSL-002, REQ-DSL-005: `rules` and each entry must be mappings."""
    err = _error({"rules": rules})
    assert err.path == path
    assert "mapping" in err.reason


# --- list keys --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("doc", "path", "fragment"),
    [
        ({"auth_dependencies": "get_user"}, "auth_dependencies", "list"),
        ({"auth_dependencies": ["get user"]}, "auth_dependencies[0]", "pattern"),
        ({"auth_dependencies": ["ok", "1bad"]}, "auth_dependencies[1]", "pattern"),
        ({"owner_fields": [7]}, "owner_fields[0]", "string"),
        ({"owner_fields": ["a", "b", "a"]}, "owner_fields[2]", "duplicate"),
        ({"public_routes": ["health"]}, "public_routes[0]", "must start with '/'"),
        ({"public_routes": ["/a", "/a"]}, "public_routes[1]", "duplicate"),
        ({"public_routes": None}, "public_routes", "list"),
        ({"sensitive_collections": [None]}, "sensitive_collections[0]", "string"),
        ({"sensitive_fields": {"password": True}}, "sensitive_fields", "list"),
        ({"custom_rules": {"id": "X-001"}}, "custom_rules", "list"),
    ],
)
def test_list_keys_fail_with_exact_path(doc: dict[str, object], path: str, fragment: str) -> None:
    """REQ-DSL-001, REQ-DSL-005: list-valued keys report the exact item path and the reason."""
    err = _error(doc)
    assert err.path == path
    assert fragment in err.reason


def test_first_problem_in_document_order_is_reported() -> None:
    """REQ-DSL-005: the error carries the path of the first problem, deterministically."""
    err = _error({"owner_fields": [1], "public_routes": ["x"]})
    assert err.path == "owner_fields[0]"


def test_input_is_not_mutated() -> None:
    """REQ-DSL-001: validation is pure; the parsed document is left untouched."""
    doc: dict[str, Any] = {"rules": {"DD-AUTH": {"enabled": False}}, "owner_fields": ["a"]}
    snapshot = json.dumps(doc, sort_keys=True)
    policy = validate_layer1(doc)
    policy.get("rules", {})["DD-AUTH"]["enabled"] = True
    assert json.dumps(doc, sort_keys=True) == snapshot


# --- REQ-DSL-004: public_routes globs ---------------------------------------------------------


@pytest.mark.parametrize(
    ("pattern", "path", "expected"),
    [
        # The spec's fixture cases.
        ("/api/auth/*", "/api/auth/login", True),
        ("/api/auth/*", "/api/auth/a/b", False),
        # `*` is exactly one segment.
        ("/api/auth/*", "/api/auth", False),
        ("/api/auth/*", "/api/auth/", False),
        ("/api/*/items", "/api/v1/items", True),
        ("/api/*/items", "/api/v1/v2/items", False),
        ("/items/*", "/items/{item_id}", True),
        # `*` inside a segment stays within the segment.
        ("/api/user*", "/api/users", True),
        ("/api/user*", "/api/users/me", False),
        # `**` is any number of segments, including none.
        ("/api/**", "/api/auth/a/b", True),
        ("/api/**", "/api/x", True),
        ("/api/**", "/api", True),
        ("/api/**", "/apis/x", False),
        ("/api/**/login", "/api/login", True),
        ("/api/**/login", "/api/v1/auth/login", True),
        ("/api/**/login", "/api/v1/auth/logout", False),
        ("/**", "/", True),
        ("/**", "/anything/at/all", True),
        # Literals.
        ("/health", "/health", True),
        ("/health", "/healthz", False),
        ("/health", "/health/", True),
        ("/", "/", True),
        ("/", "/x", False),
        # Regex metacharacters are literal.
        ("/a.b", "/axb", False),
        ("/a.b", "/a.b", True),
        ("/a+?", "/a+?", True),
    ],
)
def test_route_matches(pattern: str, path: str, expected: bool) -> None:
    """REQ-DSL-004: `*` matches one path segment, `**` matches any number of segments."""
    assert route_matches(pattern, path) is expected


def test_is_public_route_checks_every_pattern() -> None:
    """REQ-DSL-004: a route is public when any public_routes pattern matches it."""
    patterns = validate_layer1({"public_routes": ["/health", "/api/auth/*"]}).get(
        "public_routes", ()
    )
    assert is_public_route("/api/auth/login", patterns)
    assert is_public_route("/health", patterns)
    assert not is_public_route("/api/auth/a/b", patterns)
    assert not is_public_route("/api/users", ())


@pytest.mark.parametrize(
    ("pattern", "path", "expected"),
    [
        ("/*a*b", "/xaxb", True),
        ("/*a*b", "/xaxbx", False),
        ("/a*", "/a", True),
        ("/*a", "/a", True),
        ("/a**b", "/ab", True),
        ("/a**b", "/a/b", False),
        ("/v*.json", "/v1.json", True),
        ("/v*.json", "/v1xjson", False),
    ],
)
def test_in_segment_wildcards(pattern: str, path: str, expected: bool) -> None:
    """REQ-DSL-004: `*` inside a segment matches any run of characters within that segment."""
    assert route_matches(pattern, path) is expected


def test_in_segment_stars_do_not_backtrack_exponentially() -> None:
    """REQ-DSL-004: `*a*a…*b` (catastrophic for a regex) fails fast on a long `a…a` segment.

    Patterns come from the scanned repository's drydock.yaml, so they are hostile input.
    """
    pattern = "/" + "*a" * 40 + "*b"
    path = "/" + "a" * 500
    assert not route_matches(pattern, path)
    assert route_matches(pattern, path + "b")


def test_unknown_top_level_keys_are_reported_before_values() -> None:
    """REQ-DSL-001, REQ-DSL-005: an unknown key is reported before an earlier bad value."""
    err = _error({"owner_fields": [1], "bogus": 1})
    assert err.path == "bogus"


def test_many_double_stars_do_not_blow_up() -> None:
    """REQ-DSL-004: matching is polynomial, so a hostile pattern cannot stall a scan."""
    pattern = "/" + "/".join(["**"] * 30) + "/z"
    assert not route_matches(pattern, "/" + "/".join(["a"] * 40))


# --- REQ-DSL-005: config_invalid --------------------------------------------------------------


def test_config_invalid_problem_carries_path_and_reason() -> None:
    """REQ-DSL-005: an invalid config maps to a `config_invalid` Problem with path and reason."""
    err = _error({"rules": {"DD-NOPE": {}}})
    problem = config_invalid_problem(err)
    assert CONFIG_INVALID == "config_invalid"
    assert problem["code"] == "config_invalid"
    for key in OPENAPI_PROBLEM_REQUIRED:
        assert key in problem
    assert isinstance(problem["status"], int)
    assert problem["path"] == "rules.DD-NOPE"
    assert problem["reason"] == err.reason
    assert "rules.DD-NOPE" in str(problem["detail"])


def test_problem_matches_the_openapi_problem_schema() -> None:
    """REQ-DSL-005: the Problem object validates against openapi.yaml's Problem schema."""
    import yaml

    spec = yaml.safe_load((ROOT / "specs" / "02-contracts" / "openapi.yaml").read_text("utf-8"))
    problem_schema = spec["components"]["schemas"]["Problem"]
    problem = config_invalid_problem(ConfigError("public_routes[0]", "must start with '/'"))
    jsonschema.validate(problem, problem_schema)


def test_validation_raises_before_any_config_is_built() -> None:
    """REQ-DSL-005: invalid input never yields a policy, so no stage can receive one."""
    with pytest.raises(ConfigError):
        validate_layer1({"public_routes": ["/ok"], "bogus": 1})


# --- agreement with config.schema.json --------------------------------------------------------

AGREEMENT_CASES: list[object] = [
    {},
    {"rules": {"DD-AUTH": {"enabled": True, "severity": "high"}}},
    {"rules": {"DD-AUTH": {"enabled": "true"}}},
    {"rules": {"DD-AUTH": {"severity": "urgent"}}},
    {"rules": {"DD-AUTH": {"mute": True}}},
    {"rules": {"dd-auth": {}}},
    {"rules": []},
    {"auth_dependencies": ["get_user", "x.y_z"]},
    {"auth_dependencies": ["get user"]},
    {"auth_dependencies": ["a", "a"]},
    {"owner_fields": ["owner_id"]},
    {"owner_fields": "owner_id"},
    {"public_routes": ["/a/*", "/b/**"]},
    {"public_routes": ["a"]},
    {"sensitive_collections": ["users", "users"]},
    {"sensitive_fields": [1]},
    {"custom_rules": []},
    {"custom_rules": "x"},
    {"extra": 1},
    [],
]


@pytest.mark.parametrize("doc", AGREEMENT_CASES)
def test_validator_agrees_with_json_schema(doc: object) -> None:
    """REQ-DSL-001, REQ-DSL-002: on Layer 1 keys the validator accepts what the schema accepts.

    `custom_rules` entries are Layer 2 (T025), so only cases with a valid or absent list are
    compared. DD-NOPE is the one deliberate difference: the schema's pattern admits it, the
    validator rejects it as an unknown rule ID (covered above).
    """
    schema_ok = jsonschema.Draft202012Validator(SCHEMA).is_valid(cast(Any, doc))
    try:
        validate_layer1(doc)
        ours_ok = True
    except ConfigError:
        ours_ok = False
    assert ours_ok is schema_ok


# --- purity -----------------------------------------------------------------------------------


def test_layer1_module_does_no_io_and_runs_no_code() -> None:
    """REQ-DSL-001: the engine is pure; the loader imports no IO modules and never execs."""
    source = Path(layer1.__file__).read_text("utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"open", "exec", "eval", "compile", "__import__"}
    assert imported <= {"collections", "dataclasses", "drydock_engine", "functools", "re", "typing"}
