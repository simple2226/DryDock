"""Public engine functions (contracts-v1). Stubs: they raise NotImplementedError until the
engine tracks (T010 onward) implement them. Signatures match specs/02-contracts/engine-api.md."""

from collections.abc import Sequence

from drydock_engine.types import Config, Finding, RouteIndex, SourceFile


def index_routes(files: Sequence[SourceFile]) -> RouteIndex:
    """Parse with ast; never raises on bad source (REQ-ENG-002)."""
    raise NotImplementedError("index_routes: implemented in T010 onward")


def run_rules(index: RouteIndex, files: Sequence[SourceFile], config: Config) -> list[Finding]:
    """Run every enabled built-in and custom rule.

    Deterministic; the result is sorted by (file, start_line, rule_id).
    """
    raise NotImplementedError("run_rules: implemented in T010 onward")


def fingerprint(
    rule_id: str, file: str, route: tuple[str, str] | None, normalised_snippet: str
) -> str:
    """sha256 over the joined fields; whitespace-normalised snippet (REQ-ENG-010)."""
    raise NotImplementedError("fingerprint: implemented in T010 onward")


def redact(text: str) -> str:
    """Replace any catalog secret with a prefix-and-asterisks form.

    Used before any Finding is built (REQ-ENG-011).
    """
    raise NotImplementedError("redact: implemented in T010 onward")
