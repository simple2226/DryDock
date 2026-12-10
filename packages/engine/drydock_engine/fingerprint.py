"""Finding identity (REQ-ENG-010).

A fingerprint is sha256 over rule id, file, route (method and path) and the whitespace-normalised
snippet. Line numbers are deliberately excluded, so a finding keeps its identity when code above
it moves; the route is included, so renaming the route gives a new identity.
"""

import hashlib
import json


def normalise_snippet(snippet: str) -> str:
    """Remove every whitespace character, so whitespace-only edits keep the fingerprint.

    Covers re-indentation, CRLF versus LF, blank lines and spacing around tokens. Idempotent.
    """
    return "".join(snippet.split())


def fingerprint(
    rule_id: str, file: str, route: tuple[str, str] | None, normalised_snippet: str
) -> str:
    """sha256 hex over the joined fields; whitespace-normalised snippet (REQ-ENG-010).

    The snippet is normalised here as well (idempotent), so raw and pre-normalised snippets give
    the same result. Fields are joined as a JSON array, so text cannot move across a boundary
    and collide. Callers pass the redacted snippet, so nothing hashed derives from a full secret.
    """
    method, path = route if route is not None else (None, None)
    fields = [rule_id, file, method, path, normalise_snippet(normalised_snippet)]
    payload = json.dumps(fields, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
