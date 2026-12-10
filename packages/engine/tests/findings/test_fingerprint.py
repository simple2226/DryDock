"""Finding fingerprint (T013). Covers REQ-ENG-010."""

from __future__ import annotations

import hashlib
import json

import pytest
from drydock_engine.fingerprint import fingerprint, normalise_snippet

SNIPPET = (
    '@router.get("/items/{item_id}")\n'
    "async def get_item(item_id: str):\n"
    '    return db.items.find_one({"_id": item_id})\n'
)


def test_fingerprint_is_sha256_hex() -> None:
    """REQ-ENG-010: the fingerprint is a sha256 hex digest."""
    fp = fingerprint("DD-IDOR", "app/items.py", ("GET", "/items/{item_id}"), SNIPPET)
    assert len(fp) == 64
    assert all(c in "0123456789abcdef" for c in fp)


def test_fingerprint_hashes_rule_file_route_and_normalised_snippet() -> None:
    """REQ-ENG-010: the hash input is exactly rule id, file, route and normalised snippet."""
    fields = ["DD-IDOR", "app/items.py", "GET", "/items/{item_id}", normalise_snippet(SNIPPET)]
    payload = json.dumps(fields, ensure_ascii=False, separators=(",", ":"))
    expected = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    assert fingerprint("DD-IDOR", "app/items.py", ("GET", "/items/{item_id}"), SNIPPET) == expected


def test_fingerprint_is_deterministic_across_scans() -> None:
    """REQ-ENG-010: identical inputs (two scans of the same code) give the same fingerprint."""
    args = ("DD-AUTH", "app/main.py", ("POST", "/users"), SNIPPET)
    assert fingerprint(*args) == fingerprint(*args)


@pytest.mark.parametrize(
    "edited",
    [
        SNIPPET.replace("\n", "\r\n"),  # CRLF line endings
        SNIPPET.replace("    ", "\t"),  # re-indented with tabs
        SNIPPET.replace("    ", "        "),  # deeper indentation
        SNIPPET + "\n\n   \n",  # trailing blank lines
        "\n" + SNIPPET,  # leading blank line
        SNIPPET.replace("item_id: str", "item_id : str"),  # spaces around tokens
        SNIPPET.replace('{"_id": item_id}', '{ "_id" :  item_id }'),
        SNIPPET.replace("):\n", "):   \n"),  # trailing spaces
    ],
)
def test_whitespace_only_edits_keep_the_fingerprint(edited: str) -> None:
    """REQ-ENG-010: whitespace-only edits keep the fingerprint (golden test)."""
    route = ("GET", "/items/{item_id}")
    assert fingerprint("DD-IDOR", "app/items.py", route, edited) == fingerprint(
        "DD-IDOR", "app/items.py", route, SNIPPET
    )


def test_renaming_the_route_changes_the_fingerprint() -> None:
    """REQ-ENG-010: renaming the route changes the fingerprint (golden test)."""
    before = fingerprint("DD-IDOR", "app/items.py", ("GET", "/items/{item_id}"), SNIPPET)
    after = fingerprint("DD-IDOR", "app/items.py", ("GET", "/products/{item_id}"), SNIPPET)
    assert before != after


@pytest.mark.parametrize(
    ("rule_id", "file", "route", "snippet"),
    [
        ("DD-AUTH", "app/items.py", ("GET", "/items/{item_id}"), SNIPPET),  # rule
        ("DD-IDOR", "app/other.py", ("GET", "/items/{item_id}"), SNIPPET),  # file
        ("DD-IDOR", "app/items.py", ("DELETE", "/items/{item_id}"), SNIPPET),  # method
        ("DD-IDOR", "app/items.py", None, SNIPPET),  # no route
        ("DD-IDOR", "app/items.py", ("GET", "/items/{item_id}"), SNIPPET.replace("_id", "id")),
    ],
)
def test_each_field_changes_the_fingerprint(
    rule_id: str, file: str, route: tuple[str, str] | None, snippet: str
) -> None:
    """REQ-ENG-010: every hashed field contributes to the identity."""
    base = fingerprint("DD-IDOR", "app/items.py", ("GET", "/items/{item_id}"), SNIPPET)
    assert fingerprint(rule_id, file, route, snippet) != base


def test_field_boundaries_are_unambiguous() -> None:
    """REQ-ENG-010: moving text between fields cannot produce the same fingerprint."""
    a = fingerprint("DD-AUTH", "a/b.py", ("GET", "/x"), "y")
    b = fingerprint("DD-AUTH", "a/b.py", ("GET", "/xy"), "")
    assert a != b


def test_normalise_snippet_is_idempotent() -> None:
    """REQ-ENG-010: normalising twice is the same as once, so callers may pre-normalise."""
    once = normalise_snippet(SNIPPET)
    assert normalise_snippet(once) == once
    raw = fingerprint("DD-IDOR", "f.py", None, SNIPPET)
    assert fingerprint("DD-IDOR", "f.py", None, once) == raw
