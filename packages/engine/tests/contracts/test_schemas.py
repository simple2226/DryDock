"""Contract tests for specs/02-contracts (T002).

Covers REQ-DSL-001, REQ-DSL-007, REQ-DSL-011, REQ-DSL-012 (config schema),
REQ-ENG-011 and REQ-ENG-012 (finding schema), REQ-EVAL-003 (label schema),
REQ-EVAL-014 (eval-task schema) and REQ-AGT-012 (fix output schema).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
import yaml

CONTRACTS = Path(__file__).resolve().parents[4] / "specs" / "02-contracts"

SCHEMA_FILES = [
    "finding.schema.json",
    "config.schema.json",
    "label.schema.json",
    "eval-task.schema.json",
    "fix_output.schema.json",
]


def load_schema(name: str) -> dict[str, Any]:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def errors_for(name: str, instance: Any) -> list[jsonschema.ValidationError]:
    validator = jsonschema.Draft202012Validator(load_schema(name))
    return list(validator.iter_errors(instance))


def error_paths(errors: list[jsonschema.ValidationError]) -> set[str]:
    return {"/".join(str(part) for part in err.absolute_path) for err in errors}


def finding(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "rule_id": "DD-AUTH",
        "title": "Route without auth",
        "severity": "high",
        "confidence": "high",
        "status": "likely",
        "location": {
            "file": "app/routes.py",
            "start_line": 10,
            "end_line": 12,
            "route": {"method": "GET", "path": "/api/orders/{id}"},
        },
        "evidence": {
            "snippet": "@router.get('/x')\ndef x():\n    return 1",
            "dataflow": [],
        },
        "owasp": "API5:2023",
        "cwe": "CWE-306",
        "remediation_hint": "Add an auth dependency.",
        "fingerprint": "a" * 64,
    }
    base.update(overrides)
    return base


def config_with_rule(match: dict[str, Any]) -> dict[str, Any]:
    return {
        "custom_rules": [
            {
                "id": "ACME-ADMIN-001",
                "title": "Admin routes require admin role",
                "severity": "critical",
                "match": match,
                "require": {"dependency_any": ["require_admin"]},
            }
        ]
    }


@pytest.mark.parametrize("name", SCHEMA_FILES)
def test_every_schema_is_a_valid_2020_12_schema(name: str) -> None:
    """REQ-DSL-011: each contract schema passes the JSON Schema 2020-12 meta-schema check."""
    jsonschema.Draft202012Validator.check_schema(load_schema(name))


def test_acme_example_validates_against_config_schema() -> None:
    """REQ-DSL-012: the ACME-ADMIN-001 example is a valid Layer 2 config."""
    example = yaml.safe_load((CONTRACTS / "examples" / "acme-admin.yaml").read_text())
    assert errors_for("config.schema.json", example) == []


def test_config_rejects_unknown_top_level_key_and_names_it() -> None:
    """REQ-DSL-001: an unknown top-level key is an error, and the message names the key."""
    errs = errors_for("config.schema.json", {"rulez": {}})
    assert errs, "unknown top-level key was accepted"
    assert any("'rulez'" in err.message for err in errs)


def test_config_rejects_dd_prefix_on_custom_rule_id_at_its_path() -> None:
    """REQ-DSL-007: a custom rule id with the DD- prefix fails at custom_rules/0/id."""
    instance = config_with_rule({"path": "/api/admin/**"})
    instance["custom_rules"][0]["id"] = "DD-ACME-001"
    assert "custom_rules/0/id" in error_paths(errors_for("config.schema.json", instance))


def test_config_rejects_empty_match_block() -> None:
    """REQ-DSL-011: a match block with no keys is rejected at custom_rules/0/match."""
    assert "custom_rules/0/match" in error_paths(
        errors_for("config.schema.json", config_with_rule({}))
    )


def test_finding_valid_example_has_no_errors() -> None:
    """REQ-ENG-012: a well-formed finding validates against finding.schema.json."""
    assert errors_for("finding.schema.json", finding()) == []


LINE_ENDINGS = ["\n", "\r\n", "\r"]


def snippet_errors(snippet: str) -> list[jsonschema.ValidationError]:
    return errors_for("finding.schema.json", finding(evidence={"snippet": snippet, "dataflow": []}))


@pytest.mark.parametrize("sep", LINE_ENDINGS)
@pytest.mark.parametrize("trailing_break", [False, True])
def test_finding_accepts_five_line_snippet_in_every_line_ending(
    sep: str, trailing_break: bool
) -> None:
    """REQ-ENG-011: a five-line snippet is within the limit for LF, CRLF and CR endings,
    with or without one trailing line break."""
    snippet = sep.join(f"line {i}" for i in range(5)) + (sep if trailing_break else "")
    assert snippet_errors(snippet) == []


@pytest.mark.parametrize("sep", LINE_ENDINGS)
@pytest.mark.parametrize("trailing_break", [False, True])
def test_finding_rejects_six_line_snippet_in_every_line_ending(
    sep: str, trailing_break: bool
) -> None:
    """REQ-ENG-011: a six-line snippet is rejected at evidence/snippet for LF, CRLF and CR
    endings, with or without a trailing line break."""
    snippet = sep.join(f"line {i}" for i in range(6)) + (sep if trailing_break else "")
    assert "evidence/snippet" in error_paths(snippet_errors(snippet))


def test_finding_rejects_cwe_value_in_owasp_field() -> None:
    """REQ-ENG-012: the owasp field holds an OWASP API id (API5:2023) or is empty.
    CWE ids are rejected."""
    assert "owasp" in error_paths(errors_for("finding.schema.json", finding(owasp="CWE-306")))


def test_finding_rejects_owasp_and_fingerprint_with_trailing_newline() -> None:
    """REQ-ENG-012: owasp and fingerprint are exact values; a trailing newline is rejected."""
    assert "owasp" in error_paths(errors_for("finding.schema.json", finding(owasp="API5:2023\n")))
    assert "fingerprint" in error_paths(
        errors_for("finding.schema.json", finding(fingerprint="a" * 64 + "\n"))
    )


def test_label_accepts_seed_example() -> None:
    """REQ-EVAL-003: the VS-007 label from seed §9.1 validates."""
    label = {
        "id": "VS-007",
        "rule": "DD-IDOR",
        "file": "backend/routers/orders.py",
        "route": "GET /api/orders/{order_id}",
        "lines": [41, 47],
        "severity": "high",
        "exploit_test": "tests/exploits/test_vs007.py::test_cross_user_read_blocked",
    }
    assert errors_for("label.schema.json", label) == []


def test_label_rejects_single_line_range() -> None:
    """REQ-EVAL-003: lines must be a [start, end] pair."""
    label = {
        "id": "VS-007",
        "rule": "DD-IDOR",
        "file": "backend/routers/orders.py",
        "route": "GET /api/orders/{order_id}",
        "lines": [41],
        "severity": "high",
        "exploit_test": "tests/exploits/test_vs007.py::test_cross_user_read_blocked",
    }
    assert "lines" in error_paths(errors_for("label.schema.json", label))


def test_eval_task_requires_at_least_one_f2p_test() -> None:
    """REQ-EVAL-014: a fix task needs at least one fail-to-pass exploit test."""
    task = {
        "task_id": "vs-007-idor",
        "suite": "smoke",
        "snapshot_ref": "sha256:abc",
        "finding": {"label_id": "VS-007", "rule_id": "DD-IDOR", "fingerprint": "b" * 64},
        "f2p_tests": [],
        "p2p_tests": ["tests/test_orders.py::test_list"],
        "k": 1,
        "budget": {"max_iterations": 3, "max_tokens": 60000, "wall_clock_s": 120},
    }
    assert "f2p_tests" in error_paths(errors_for("eval-task.schema.json", task))


def test_fix_output_accepts_strategy_diff_rationale() -> None:
    """REQ-AGT-012: the LLM output shape {strategy, diff, rationale} validates."""
    output = {"strategy": "add owner filter", "diff": "--- a\n+++ b\n", "rationale": "IDOR"}
    assert errors_for("fix_output.schema.json", output) == []


def test_fix_output_rejects_extra_key() -> None:
    """REQ-AGT-012: an extra key in the LLM output is a schema error."""
    output = {
        "strategy": "add owner filter",
        "diff": "--- a\n+++ b\n",
        "rationale": "IDOR",
        "confidence": "high",
    }
    assert errors_for("fix_output.schema.json", output), "extra key was accepted"
