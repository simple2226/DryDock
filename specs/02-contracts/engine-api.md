# Engine API (frozen at contracts-v2)

Python signatures for `packages/engine`. Pure: no IO, no network, no LLM calls (CLAUDE.md hard rule). Targets Python 3.12 with `from __future__ import annotations` omitted (PEP 695 generics are not used).

```python
# packages/engine/drydock_engine/types.py
from dataclasses import dataclass, field
from typing import Literal, Protocol

Severity = Literal["critical", "high", "medium", "low", "info"]
Confidence = Literal["high", "medium", "low"]
Status = Literal["likely", "confirmed", "dismissed"]
HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]


@dataclass(frozen=True, slots=True)
class SourceFile:
    path: str          # repo-relative, forward slashes, no leading "/"
    text: str          # UTF-8 decoded; binaries never reach the engine


@dataclass(frozen=True, slots=True)
class Config:
    # Layer 1 (config.schema.json). Defaults applied by config loader, not here.
    rules: dict[str, dict[str, object]]
    auth_dependencies: tuple[str, ...]
    owner_fields: tuple[str, ...]
    public_routes: tuple[str, ...]
    sensitive_collections: tuple[str, ...]
    sensitive_fields: tuple[str, ...]
    custom_rules: tuple[object, ...] = ()   # compiled Rule objects, from compile_rules()


@dataclass(frozen=True, slots=True)
class HandlerRef:
    file: str
    lineno: int
    function: str


@dataclass(frozen=True, slots=True)
class BodyParam:
    name: str
    annotation: str | None       # source text of the annotation, or None if untyped


@dataclass(frozen=True, slots=True)
class Route:
    methods: tuple[HttpMethod, ...]
    full_path: str               # includes every prefix from routers and include_router
    handler: HandlerRef
    dependencies: tuple[str, ...]   # resolved dependency names, inherited
    path_params: tuple[str, ...]
    body_params: tuple[BodyParam, ...]
    decorator_kwargs: dict[str, str]   # e.g. {"response_model": "UserOut"}, values as source text
    auth_detected: bool
    auth_confidence: Literal["high", "low"]


@dataclass(frozen=True, slots=True)
class CorsConfig:
    file: str
    lineno: int
    allow_origins: tuple[str, ...] | None   # None when not a literal (unknown); () when not given
    allow_origin_regex: str | None
    allow_credentials: bool | None   # None when not a literal
    origins_from_env: bool = False   # origins came from an env-var default, e.g. os.environ.get('CORS_ORIGINS', '*')


@dataclass(frozen=True, slots=True)
class RouteIndex:
    routes: tuple[Route, ...]
    cors: tuple[CorsConfig, ...]
    routers: tuple[tuple[str, str], ...]     # (variable name, prefix)
    collections: tuple[str, ...]              # Mongo collection names referenced
    diagnostics: tuple[str, ...] = ()         # e.g. parse failures, one per file


@dataclass(frozen=True, slots=True)
class Location:
    file: str
    start_line: int
    end_line: int
    route_method: HttpMethod | None = None
    route_path: str | None = None


@dataclass(frozen=True, slots=True)
class Evidence:
    snippet: str                 # at most 5 lines, secrets redacted
    dataflow: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Finding:
    rule_id: str
    title: str
    severity: Severity
    confidence: Confidence
    status: Status
    location: Location
    evidence: Evidence
    owasp: str                   # "API5:2023" or ""
    cwe: str                     # "CWE-798" or ""
    remediation_hint: str
    fingerprint: str             # sha256 hex, see fingerprint() below
```

```python
# packages/engine/drydock_engine/api.py
from collections.abc import Sequence


def index_routes(files: Sequence[SourceFile]) -> RouteIndex:
    """Parse with ast; never raises on bad source (REQ-ENG-002)."""


def run_rules(index: RouteIndex, files: Sequence[SourceFile], config: Config) -> list[Finding]:
    """Run every enabled built-in and custom rule. Deterministic; order sorted by (file, start_line, rule_id)."""


def fingerprint(rule_id: str, file: str, route: tuple[str, str] | None, normalised_snippet: str) -> str:
    """sha256 over the joined fields; whitespace-normalised snippet (REQ-ENG-010)."""


def redact(text: str) -> str:
    """Replace any catalog secret with a prefix-and-asterisks form. Used before any Finding is built (REQ-ENG-011)."""
```

```python
# packages/engine/drydock_engine/rules/base.py
from typing import Protocol


class Rule(Protocol):
    id: str                        # "DD-AUTH" or a custom id
    title: str
    severity_default: Severity
    owasp: str
    cwe: str

    def check(self, index: RouteIndex, files: Sequence[SourceFile], config: Config) -> list[Finding]: ...
```

```python
# packages/engine/drydock_engine/dsl.py
def compile_rules(custom_rules: Sequence[object]) -> tuple[Rule, ...]:
    """Validate against config.schema.json and compile to Rule objects.

    Raises ConfigError(path: str, reason: str) with the exact JSON path of the first problem.
    Never executes or imports user code (REQ-DSL-010).
    """


class ConfigError(Exception):
    path: str
    reason: str
```

## Contract rules
- The types above are the frozen interface. Adding a field is a contract change: new ADR and a version bump in this file.
- `Finding` JSON, as written by `apps/worker`, must validate against `finding.schema.json` (REQ-ENG-012). `state` is not part of the engine output; the API adds it.
- The engine imports nothing from `apps/`, `packages/probe` or the agents.

## Versions
- contracts-v1: initial freeze (T004).
- contracts-v2: `CorsConfig.allow_origins` may be `None` (unknown) and `CorsConfig.origins_from_env` is added (ADR-017).
