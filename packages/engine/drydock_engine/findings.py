"""Finding construction and serialisation (REQ-ENG-010, REQ-ENG-011, REQ-ENG-012).

Rules build findings with `make_finding`. It validates the inputs against the schema, redacts
every free-text field and the location (file and route path), caps the snippet at five lines,
clamps text to the schema's limits and computes the fingerprint.

The fingerprint is taken over the redacted but *uncapped* snippet. Capping counts lines, and a
whitespace-only edit such as splitting a call across two lines can push text past the cap;
hashing the capped text would break REQ-ENG-010. Normalisation removes all whitespace, so the
full snippet is stable under such edits.

`to_json` turns a `Finding` into a dict that validates against
`specs/02-contracts/finding.schema.json`. It re-applies redaction and the caps and checks the
fields, so a `Finding` built by hand either serialises redacted and schema-valid or raises
`ValueError`; it never returns invalid or leaking JSON.

`to_json` is a module function rather than a `Finding.to_json()` method because `Finding` lives
in the frozen contract module `types.py`.
"""

import dataclasses
import re
from collections.abc import Callable, Iterable
from typing import Any, Final

from drydock_engine.fingerprint import fingerprint
from drydock_engine.redact import Catalog, redact
from drydock_engine.types import Confidence, Evidence, Finding, Location, Severity, Status

MAX_SNIPPET_LINES: Final = 5
MAX_SNIPPET_CHARS: Final = 2000
MAX_TITLE_CHARS: Final = 200
MAX_HINT_CHARS: Final = 500
MAX_DATAFLOW_ITEMS: Final = 20
MAX_DATAFLOW_CHARS: Final = 300
MAX_FILE_CHARS: Final = 512

# Mirrors finding.schema.json.
_RULE_ID = re.compile(r"DD-[A-Z]+|[A-Z][A-Z0-9]*-[A-Z0-9-]+-[0-9]{3}")
_OWASP = re.compile(r"(API[0-9]{1,2}:2023)?")
_CWE = re.compile(r"(CWE-[0-9]+)?")
_FINGERPRINT = re.compile(r"[a-f0-9]{64}")
_NEWLINE = re.compile(r"\r\n|\r|\n")
_SEVERITIES: Final = ("critical", "high", "medium", "low", "info")
_CONFIDENCES: Final = ("high", "medium", "low")
_STATUSES: Final = ("likely", "confirmed", "dismissed")
_ENGINE_STATUSES: Final = ("likely", "confirmed")  # the API sets "dismissed" (ADR-016)
_METHODS: Final = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")


def cap_snippet(text: str, max_lines: int = MAX_SNIPPET_LINES) -> str:
    """At most `max_lines` lines joined by `\\n`, no trailing line break, at most 2000 chars.

    Splits on `\\r\\n`, `\\r` and `\\n`, the line breaks the schema counts.
    """
    lines = _NEWLINE.split(text)[:max_lines]
    while len(lines) > 1 and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)[:MAX_SNIPPET_CHARS]


def make_finding(
    *,
    rule_id: str,
    title: str,
    severity: Severity,
    location: Location,
    snippet: str,
    owasp: str,
    cwe: str,
    remediation_hint: str,
    confidence: Confidence = "high",
    status: Status = "likely",
    dataflow: Iterable[str] = (),
    secrets: Iterable[str] = (),
    catalog: Catalog | None = None,
) -> Finding:
    """Build a schema-valid, redacted `Finding` with its fingerprint.

    `secrets` are literal values the rule found without a catalog pattern; they are masked like
    catalog hits, everywhere. `catalog=None` uses the shared DD-SECRET catalog. Inputs the
    schema would reject, and an engine-set `dismissed`, raise `ValueError`.
    """
    _check_fields(rule_id, title, severity, confidence, status, owasp, cwe, location)
    if status not in _ENGINE_STATUSES:
        raise ValueError(f"status {status!r}: the engine sets only likely or confirmed")

    values = tuple(secrets)

    def clean(text: str) -> str:
        return redact(text, catalog, values=values)

    redacted_snippet = clean(snippet)
    loc = _redact_location(location, clean)
    route = (
        (loc.route_method, loc.route_path)
        if loc.route_method is not None and loc.route_path is not None
        else None
    )
    return Finding(
        rule_id=rule_id,
        title=clean(title)[:MAX_TITLE_CHARS],
        severity=severity,
        confidence=confidence,
        status=status,
        location=loc,
        evidence=Evidence(
            snippet=cap_snippet(redacted_snippet),
            dataflow=tuple(clean(step)[:MAX_DATAFLOW_CHARS] for step in dataflow)[
                :MAX_DATAFLOW_ITEMS
            ],
        ),
        owasp=owasp,
        cwe=cwe,
        remediation_hint=clean(remediation_hint)[:MAX_HINT_CHARS],
        fingerprint=fingerprint(rule_id, loc.file, route, redacted_snippet),
    )


def to_json(finding: Finding, catalog: Catalog | None = None) -> dict[str, Any]:
    """Serialise to the `finding.schema.json` shape (REQ-ENG-012), redacted (REQ-ENG-011).

    Redaction and caps are re-applied as a last line of defence (a no-op for findings built by
    `make_finding`), and fields the schema constrains are checked: invalid input raises
    `ValueError`. `state` is not emitted: the API adds lifecycle state.
    """
    f = finding
    _check_fields(
        f.rule_id, f.title, f.severity, f.confidence, f.status, f.owasp, f.cwe, f.location
    )
    if not _FINGERPRINT.fullmatch(f.fingerprint):
        raise ValueError("fingerprint must be 64 lowercase hex characters")

    def clean(text: str) -> str:
        return redact(text, catalog)

    loc = _redact_location(f.location, clean)
    location: dict[str, Any] = {
        "file": loc.file,
        "start_line": loc.start_line,
        "end_line": loc.end_line,
    }
    if loc.route_method is not None and loc.route_path is not None:
        location["route"] = {"method": loc.route_method, "path": loc.route_path}

    return {
        "rule_id": f.rule_id,
        "title": clean(f.title)[:MAX_TITLE_CHARS],
        "severity": f.severity,
        "confidence": f.confidence,
        "status": f.status,
        "location": location,
        "evidence": {
            "snippet": cap_snippet(clean(f.evidence.snippet)),
            "dataflow": [
                clean(step)[:MAX_DATAFLOW_CHARS]
                for step in f.evidence.dataflow[:MAX_DATAFLOW_ITEMS]
            ],
        },
        "owasp": f.owasp,
        "cwe": f.cwe,
        "remediation_hint": clean(f.remediation_hint)[:MAX_HINT_CHARS],
        "fingerprint": f.fingerprint,
    }


def _redact_location(loc: Location, clean: Callable[[str], str]) -> Location:
    """Redact the file and route path: a token in a webhook path is a secret like any other."""
    route_path = loc.route_path
    if route_path is not None:
        route_path = clean(route_path)
        if not route_path.startswith("/"):
            route_path = "/" + route_path
    return dataclasses.replace(loc, file=clean(loc.file)[:MAX_FILE_CHARS], route_path=route_path)


def _check_fields(
    rule_id: str,
    title: str,
    severity: str,
    confidence: str,
    status: str,
    owasp: str,
    cwe: str,
    loc: Location,
) -> None:
    if _RULE_ID.fullmatch(rule_id) is None:
        raise ValueError(f"rule_id {rule_id!r} is not a DD-* or custom rule id")
    if not title.strip():
        raise ValueError("title must not be empty")
    if severity not in _SEVERITIES:
        raise ValueError(f"severity {severity!r} must be one of {', '.join(_SEVERITIES)}")
    if confidence not in _CONFIDENCES:
        raise ValueError(f"confidence {confidence!r} must be one of {', '.join(_CONFIDENCES)}")
    if status not in _STATUSES:
        raise ValueError(f"status {status!r} must be one of {', '.join(_STATUSES)}")
    if _OWASP.fullmatch(owasp) is None:
        raise ValueError(f"owasp {owasp!r} must look like 'API1:2023' or be empty")
    if _CWE.fullmatch(cwe) is None:
        raise ValueError(f"cwe {cwe!r} must look like 'CWE-639' or be empty")
    if not loc.file or len(loc.file) > MAX_FILE_CHARS:
        raise ValueError(f"location file must be 1..{MAX_FILE_CHARS} characters")
    if loc.start_line < 1:
        raise ValueError("location start_line must be >= 1")
    if loc.end_line < loc.start_line:
        raise ValueError("location end_line must be >= start_line")
    if (loc.route_method is None) != (loc.route_path is None):
        raise ValueError("location route needs both route_method and route_path")
    if loc.route_method is not None and loc.route_method not in _METHODS:
        raise ValueError(f"location route_method {loc.route_method!r} is not an HTTP method")
    if loc.route_path is not None and not loc.route_path.startswith("/"):
        raise ValueError("location route path must start with '/'")
