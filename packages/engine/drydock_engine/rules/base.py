"""Rule protocol (contracts-v1). A rule is a pure check over the route index and source files."""

from collections.abc import Sequence
from typing import Protocol

from drydock_engine.types import Config, Finding, RouteIndex, Severity, SourceFile


class Rule(Protocol):
    id: str  # "DD-AUTH" or a custom id
    title: str
    severity_default: Severity
    owasp: str
    cwe: str

    def check(
        self, index: RouteIndex, files: Sequence[SourceFile], config: Config
    ) -> list[Finding]: ...
