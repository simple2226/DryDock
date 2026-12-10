"""Finding construction, snippet cap, redaction and JSON contract (T013).

Covers REQ-ENG-010, REQ-ENG-011, REQ-ENG-012. Secret-shaped fixtures are assembled at runtime so
this file never contains a literal secret.
"""

from __future__ import annotations

import dataclasses
import json
import random
import re
import string
from pathlib import Path
from typing import Any, cast

import jsonschema
import pytest
from drydock_engine.findings import MAX_SNIPPET_LINES, cap_snippet, make_finding, to_json
from drydock_engine.fingerprint import fingerprint
from drydock_engine.redact import MASK
from drydock_engine.types import Evidence, Finding, Location

ROOT = Path(__file__).resolve().parents[4]
SCHEMA = json.loads((ROOT / "specs" / "02-contracts" / "finding.schema.json").read_text("utf-8"))
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)

STRIPE = "sk_" + "live_" + "Zz9Yy8Xx7Ww6Vv5Uu4Tt3Ss2"
CATALOG = (re.compile(r"(?P<prefix>sk_live_)[A-Za-z0-9]{24}"),)


def _finding(**overrides: Any) -> Finding:
    kwargs: dict[str, Any] = {
        "rule_id": "DD-IDOR",
        "title": "Object fetched by id without an owner check",
        "severity": "high",
        "confidence": "high",
        "location": Location("app/items.py", 10, 12, "GET", "/items/{item_id}"),
        "snippet": 'return db.items.find_one({"_id": item_id})',
        "owasp": "API1:2023",
        "cwe": "CWE-639",
        "remediation_hint": "Filter by owner_id as well as _id.",
        "catalog": CATALOG,
    }
    kwargs.update(overrides)
    return make_finding(**kwargs)


# --- REQ-ENG-011: snippet cap -----------------------------------------------------------------


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_snippet_is_capped_at_five_lines(newline: str) -> None:
    """REQ-ENG-011: snippets are capped at 5 lines, whatever the line ending."""
    text = newline.join(f"line {i}" for i in range(1, 11))
    capped = cap_snippet(text)
    assert MAX_SNIPPET_LINES == 5
    assert capped == "\n".join(f"line {i}" for i in range(1, 6))


@pytest.mark.parametrize(
    "text",
    ["", "one", "a\nb\nc\nd\ne", "a\nb\nc\nd\ne\n", "a\n\n\n\n\n\n\n", "x" * 5000],
)
def test_capped_snippet_satisfies_the_schema_pattern(text: str) -> None:
    """REQ-ENG-011, REQ-ENG-012: every capped snippet passes the schema's 5-line pattern."""
    finding = _finding(snippet=text)
    assert VALIDATOR.is_valid(to_json(finding))
    assert len(finding.evidence.snippet.split("\n")) <= MAX_SNIPPET_LINES


def test_finding_snippet_is_capped() -> None:
    """REQ-ENG-011: make_finding caps evidence.snippet at 5 lines."""
    finding = _finding(snippet="\n".join(str(i) for i in range(20)))
    assert finding.evidence.snippet == "0\n1\n2\n3\n4"


# --- REQ-ENG-011: no secret in finding JSON ---------------------------------------------------


def test_fixture_secret_never_appears_in_finding_json() -> None:
    """REQ-ENG-011: a catalog secret anywhere in the inputs never reaches the serialised JSON."""
    finding = _finding(
        title=f"Hardcoded key {STRIPE}",
        snippet=f'STRIPE_KEY = "{STRIPE}"',
        dataflow=[f"assigned {STRIPE}", "returned"],
        remediation_hint=f"Rotate {STRIPE} and load it from the environment.",
    )
    serialised = json.dumps(to_json(finding))
    assert STRIPE not in serialised
    assert f"sk_live_{MASK}" in serialised
    assert VALIDATOR.is_valid(to_json(finding))


def test_entropy_secret_values_are_masked() -> None:
    """REQ-ENG-011: a literal secret the rule found by entropy is masked via `secrets`."""
    value = "q7" + "Lw2!xN9#pR4tVb8Z"
    finding = _finding(snippet=f'JWT_SECRET = "{value}"', secrets=[value])
    assert value not in json.dumps(to_json(finding))


def test_to_json_redacts_findings_built_without_make_finding() -> None:
    """REQ-ENG-011: to_json re-applies redaction and caps, so a hand-built Finding cannot leak."""
    raw = Finding(
        rule_id="DD-SECRET",
        title="Hardcoded key",
        severity="critical",
        confidence="high",
        status="likely",
        location=Location("app/settings.py", 3, 3),
        evidence=Evidence(snippet="\n".join([f"K = '{STRIPE}'"] * 9), dataflow=(STRIPE,)),
        owasp="",
        cwe="CWE-798",
        remediation_hint="",
        fingerprint="0" * 64,
    )
    data = to_json(raw, catalog=CATALOG)
    assert STRIPE not in json.dumps(data)
    assert VALIDATOR.is_valid(data)


def test_secret_in_route_path_is_redacted() -> None:
    """REQ-ENG-011: a token in a webhook route path never reaches the JSON."""
    finding = _finding(location=Location("app/hooks.py", 1, 1, "POST", f"/hooks/{STRIPE}"))
    data = to_json(finding)
    assert STRIPE not in json.dumps(data)
    assert data["location"]["route"]["path"] == f"/hooks/sk_live_{MASK}"
    VALIDATOR.validate(data)


def test_route_path_that_is_all_secret_keeps_its_leading_slash() -> None:
    """REQ-ENG-011, REQ-ENG-012: a redacted route path still satisfies the schema's `^/`."""
    value = "Tq9" + "zW4!mK7#rP2xLc5V"
    finding = _finding(location=Location("a.py", 1, 1, "GET", "/" + value), secrets=[value])
    data = to_json(finding)
    assert value not in json.dumps(data)
    assert data["location"]["route"]["path"].startswith("/")
    VALIDATOR.validate(data)


def test_secret_in_file_path_is_redacted() -> None:
    """REQ-ENG-011: the location file is redacted like every other text field."""
    finding = _finding(location=Location(f"keys/{STRIPE}.txt", 1, 1))
    assert STRIPE not in json.dumps(to_json(finding))


def test_hand_built_finding_with_secret_in_location_is_redacted_by_to_json() -> None:
    """REQ-ENG-011: to_json redacts location even for a Finding not built by make_finding."""
    raw = dataclasses.replace(
        _finding(), location=Location(f"k/{STRIPE}", 1, 1, "POST", f"/hooks/{STRIPE}")
    )
    assert STRIPE not in json.dumps(to_json(raw, catalog=CATALOG))


def test_property_random_secret_placement_never_leaks() -> None:
    """REQ-ENG-011: property test: a secret at a random spot in any text field never leaks."""
    rng = random.Random(20261210)
    alphabet = string.ascii_letters + string.digits
    for _ in range(300):
        secret = "sk_live_" + "".join(rng.choice(alphabet) for _ in range(24))
        noise = "".join(rng.choice(alphabet + " \n\t=:'\"(){}") for _ in range(rng.randint(0, 400)))
        cut = rng.randint(0, len(noise))
        carrier = noise[:cut] + secret + noise[cut:]
        fields: dict[str, Any] = {
            "snippet": "x",
            "title": "t",
            "remediation_hint": "",
            "dataflow": ["d"],
        }
        target = rng.choice([*fields, "file", "route_path"])
        if target == "file":
            fields["location"] = Location(carrier.replace("\n", "")[:400] or "f", 1, 1)
            if secret not in fields["location"].file:
                continue  # the cut dropped the secret; nothing to prove
        elif target == "route_path":
            path = "/" + carrier.replace("\n", "")
            fields["location"] = Location("app.py", 1, 1, "GET", path)
        elif target == "dataflow":
            fields["dataflow"] = [carrier]
        else:
            fields[target] = carrier
        finding = _finding(**fields)
        data = to_json(finding)
        assert secret not in json.dumps(data), target
        assert VALIDATOR.is_valid(data), list(VALIDATOR.iter_errors(data))


# --- REQ-ENG-010: fingerprint wiring ----------------------------------------------------------


def test_finding_fingerprint_is_recomputable_from_its_json() -> None:
    """REQ-ENG-010: the fingerprint covers rule id, file, route and the (redacted) snippet."""
    data = to_json(_finding(snippet=f"key = '{STRIPE}'"))
    route = data["location"]["route"]
    expected = fingerprint(
        data["rule_id"],
        data["location"]["file"],
        (route["method"], route["path"]),
        data["evidence"]["snippet"],
    )
    assert data["fingerprint"] == expected


def test_finding_fingerprint_ignores_line_numbers_and_whitespace() -> None:
    """REQ-ENG-010: moving code down a few lines or re-indenting keeps the fingerprint."""
    a = _finding(snippet="return  x")
    b = _finding(
        snippet="    return x\n",
        location=Location("app/items.py", 40, 42, "GET", "/items/{item_id}"),
    )
    assert a.fingerprint == b.fingerprint


def test_finding_fingerprint_survives_whitespace_edits_that_cross_the_cap() -> None:
    """REQ-ENG-010: blank lines or a call split over lines keep the fingerprint.

    Such edits push text past the 5-line display cap, so the hash must cover the full snippet.
    """
    original = "a = 1\nb = 2\nc = 3\nd = 4\ne = find_one({'_id': x, 'owner': y})"
    blank_line = "a = 1\n\nb = 2\nc = 3\nd = 4\ne = find_one({'_id': x, 'owner': y})"
    split_call = "a = 1\nb = 2\nc = 3\nd = 4\ne = find_one(\n    {'_id': x, 'owner': y}\n)"
    base = _finding(snippet=original)
    assert _finding(snippet=blank_line).fingerprint == base.fingerprint
    assert _finding(snippet=split_call).fingerprint == base.fingerprint
    assert _finding(snippet=original.replace("owner", "user")).fingerprint != base.fingerprint


def test_finding_fingerprint_hashes_the_redacted_route_path() -> None:
    """REQ-ENG-010, REQ-ENG-011: the fingerprint uses the redacted path, never the secret."""
    finding = _finding(location=Location("a.py", 1, 1, "POST", f"/hooks/{STRIPE}"))
    expected = fingerprint(
        "DD-IDOR", "a.py", ("POST", f"/hooks/sk_live_{MASK}"), finding.evidence.snippet
    )
    assert finding.fingerprint == expected


def test_finding_fingerprint_changes_with_the_route() -> None:
    """REQ-ENG-010: renaming the route changes the finding's fingerprint."""
    a = _finding()
    b = _finding(location=Location("app/items.py", 10, 12, "GET", "/products/{item_id}"))
    assert a.fingerprint != b.fingerprint


# --- REQ-ENG-012: JSON contract ---------------------------------------------------------------


def test_to_json_validates_against_the_finding_schema() -> None:
    """REQ-ENG-012: Finding JSON validates against finding.schema.json."""
    data = to_json(_finding(dataflow=["item_id from path", "find_one filter"]))
    VALIDATOR.validate(data)
    assert data["location"]["route"] == {"method": "GET", "path": "/items/{item_id}"}
    assert data["status"] == "likely"
    assert "state" not in data  # the API adds lifecycle state, not the engine


def test_to_json_omits_route_when_the_finding_has_none() -> None:
    """REQ-ENG-012: a file-level finding (e.g. a committed .env) has no route object."""
    data = to_json(_finding(location=Location(".env", 1, 1), owasp="", cwe="CWE-798"))
    VALIDATOR.validate(data)
    assert "route" not in data["location"]


def test_to_json_is_plain_json() -> None:
    """REQ-ENG-012: the output round-trips through json with no custom types."""
    data = to_json(_finding())
    assert json.loads(json.dumps(data)) == data


def test_overlong_text_fields_are_clamped_to_schema_limits() -> None:
    """REQ-ENG-012: titles, hints and dataflow are clamped so output always validates."""
    finding = _finding(
        title="T" * 500,
        remediation_hint="h" * 900,
        dataflow=["s" * 400] * 30,
        snippet="y" * 3000,
    )
    VALIDATOR.validate(to_json(finding))


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"rule_id": "dd-auth"}, "rule_id"),
        ({"title": ""}, "title"),
        ({"owasp": "A01:2021"}, "owasp"),
        ({"cwe": "639"}, "cwe"),
        ({"status": "dismissed"}, "status"),
        ({"location": Location("", 1, 1)}, "file"),
        ({"location": Location("a.py", 0, 1)}, "start_line"),
        ({"location": Location("a.py", 5, 4)}, "end_line"),
        ({"location": Location("a.py", 1, 1, "GET", None)}, "route"),
        ({"location": Location("a.py", 1, 1, "GET", "items")}, "route"),
        ({"location": Location("a.py", 1, 1, cast(Any, "get"), "/x")}, "route_method"),
        ({"severity": "HIGH"}, "severity"),
        ({"confidence": "certain"}, "confidence"),
    ],
)
def test_make_finding_rejects_inputs_the_schema_would_reject(
    override: dict[str, Any], message: str
) -> None:
    """REQ-ENG-012: a rule bug surfaces at construction, not as invalid JSON downstream."""
    with pytest.raises(ValueError, match=message):
        _finding(**override)


@pytest.mark.parametrize(
    "change",
    [
        {"title": ""},
        {"rule_id": "nope"},
        {"severity": "HIGH"},
        {"location": Location("a.py", 0, 1)},
        {"fingerprint": "abc"},
        {"owasp": "A01:2021"},
    ],
)
def test_to_json_raises_rather_than_emit_schema_invalid_json(change: dict[str, Any]) -> None:
    """REQ-ENG-012: a hand-built invalid Finding raises instead of serialising invalid JSON."""
    raw = dataclasses.replace(_finding(), **change)
    with pytest.raises(ValueError):
        to_json(raw, catalog=CATALOG)


def test_to_json_accepts_api_dismissed_status() -> None:
    """REQ-ENG-012: `dismissed` is schema-valid (set by the API), so to_json serialises it."""
    VALIDATOR.validate(to_json(dataclasses.replace(_finding(), status="dismissed")))


def test_custom_rule_ids_are_accepted() -> None:
    """REQ-ENG-012: custom rule ids such as ACME-ADMIN-001 are valid finding ids."""
    VALIDATOR.validate(to_json(_finding(rule_id="ACME-ADMIN-001")))
