"""Frozen engine data types (contracts-v2).

Field names and types match specs/02-contracts/engine-api.md (contracts-v2). Adding a field is a
contract change (new ADR and a version bump).
"""

from dataclasses import dataclass
from typing import Literal

Severity = Literal["critical", "high", "medium", "low", "info"]
Confidence = Literal["high", "medium", "low"]
Status = Literal["likely", "confirmed", "dismissed"]
HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]


@dataclass(frozen=True, slots=True)
class SourceFile:
    path: str  # repo-relative, forward slashes, no leading "/"
    text: str  # UTF-8 decoded; binaries never reach the engine


@dataclass(frozen=True, slots=True)
class Config:
    # Layer 1 (config.schema.json). Defaults applied by config loader, not here.
    rules: dict[str, dict[str, object]]
    auth_dependencies: tuple[str, ...]
    owner_fields: tuple[str, ...]
    public_routes: tuple[str, ...]
    sensitive_collections: tuple[str, ...]
    sensitive_fields: tuple[str, ...]
    custom_rules: tuple[object, ...] = ()  # compiled Rule objects, from compile_rules()


@dataclass(frozen=True, slots=True)
class HandlerRef:
    file: str
    lineno: int
    function: str


@dataclass(frozen=True, slots=True)
class BodyParam:
    name: str
    annotation: str | None  # source text of the annotation, or None if untyped


@dataclass(frozen=True, slots=True)
class Route:
    methods: tuple[HttpMethod, ...]
    full_path: str  # includes every prefix from routers and include_router
    handler: HandlerRef
    dependencies: tuple[str, ...]  # resolved dependency names, inherited
    path_params: tuple[str, ...]
    body_params: tuple[BodyParam, ...]
    decorator_kwargs: dict[str, str]  # e.g. {"response_model": "UserOut"}, values as source text
    auth_detected: bool
    auth_confidence: Literal["high", "low"]


@dataclass(frozen=True, slots=True)
class CorsConfig:
    file: str
    lineno: int
    allow_origins: tuple[str, ...] | None  # None when not a literal (unknown); () when not given
    allow_origin_regex: str | None
    allow_credentials: bool | None  # None when not a literal
    origins_from_env: bool = False  # origins came from an env-var default (ADR-017)


@dataclass(frozen=True, slots=True)
class RouteIndex:
    routes: tuple[Route, ...]
    cors: tuple[CorsConfig, ...]
    routers: tuple[tuple[str, str], ...]  # (variable name, prefix)
    collections: tuple[str, ...]  # Mongo collection names referenced
    diagnostics: tuple[str, ...] = ()  # e.g. parse failures, one per file


@dataclass(frozen=True, slots=True)
class Location:
    file: str
    start_line: int
    end_line: int
    route_method: HttpMethod | None = None
    route_path: str | None = None


@dataclass(frozen=True, slots=True)
class Evidence:
    snippet: str  # at most 5 lines, secrets redacted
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
    owasp: str  # "API5:2023" or ""
    cwe: str  # "CWE-798" or ""
    remediation_hint: str
    fingerprint: str  # sha256 hex, see fingerprint() below
