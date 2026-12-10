"""Secret redaction with a pluggable catalog (T013). Covers REQ-ENG-011.

Secret-shaped fixtures are assembled at runtime so this file never contains a literal secret
(DryDock scans its own repository).
"""

from __future__ import annotations

import re

import pytest
from drydock_engine import redact as redact_module
from drydock_engine.redact import MASK, default_catalog, mask_secret, redact

STRIPE = "sk_" + "live_" + "a1B2c3D4" * 3
AWS = "AK" + "IA" + "Q7XW3MZP" * 2
PEM = (
    "-----BEGIN " + "PRIVATE KEY-----\n"
    "MIIEvQIBADANBgkqhkiG9w0BAQEFAASC\n"
    "BKcwggSjAgEAAoIBAQC7\n"
    "-----END " + "PRIVATE KEY-----"
)

CATALOG = (
    re.compile(r"(?P<prefix>sk_live_)[A-Za-z0-9]{24}"),
    re.compile(r"(?P<prefix>AKIA)[A-Z0-9]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),  # no prefix group
)


def test_catalog_secret_is_replaced_by_prefix_and_asterisks() -> None:
    """REQ-ENG-011: a catalog secret becomes its prefix followed by asterisks."""
    out = redact(f'STRIPE_KEY = "{STRIPE}"', CATALOG)
    assert out == f'STRIPE_KEY = "sk_live_{MASK}"'
    assert STRIPE not in out


def test_every_occurrence_and_every_pattern_is_redacted() -> None:
    """REQ-ENG-011: all matches of all catalog patterns are redacted in one pass."""
    text = f"a={STRIPE}\nb={AWS}\nc={STRIPE}"
    out = redact(text, CATALOG)
    assert STRIPE not in out and AWS not in out
    assert out == f"a=sk_live_{MASK}\nb=AKIA{MASK}\nc=sk_live_{MASK}"


def test_multiline_pem_key_is_redacted_whole() -> None:
    """REQ-ENG-011: a multi-line PEM block is removed entirely, not line by line."""
    out = redact(f'KEY = """{PEM}"""', CATALOG)
    assert "MIIEvQIBADANBgkqhkiG9w0BAQEFAASC" not in out
    assert "BKcwggSjAgEAAoIBAQC7" not in out
    assert MASK in out


def test_pattern_without_prefix_group_keeps_a_short_prefix() -> None:
    """REQ-ENG-011: without a `prefix` group, at most 4 leading characters survive."""
    slack = "xo" + "xb-" + "123456789012-abcdefghij"
    out = redact(slack, CATALOG)
    assert out == "xoxb" + MASK


def test_text_without_secrets_is_unchanged() -> None:
    """REQ-ENG-011: redaction leaves ordinary text untouched."""
    text = "def handler():\n    return {'ok': True}  # sk_live_ prefix alone is fine"
    assert redact(text, CATALOG) == text


def test_redaction_is_idempotent() -> None:
    """REQ-ENG-011: the redacted form never matches again, so redacting twice changes nothing."""
    once = redact(f"{STRIPE} {AWS} {PEM}", CATALOG)
    assert redact(once, CATALOG) == once


def test_literal_values_are_masked_without_a_catalog_entry() -> None:
    """REQ-ENG-011: entropy-detected values (no catalog pattern) are masked via `values`."""
    value = "Zq8" + "x!Lr0pT4vNw2#Yk9"
    out = redact(f'JWT_SECRET = "{value}"\nprint("{value}")', (), values=[value])
    assert value not in out
    assert out.count(value[:4] + MASK) == 2


def test_overlapping_values_are_all_masked() -> None:
    """REQ-ENG-011: longer values are masked first, so a value containing another is not leaked."""
    short, long = "abcd1234efgh5678", "abcd1234efgh5678ZZZZ"
    out = redact(f"{long} {short}", (), values=[short, long])
    assert short not in out and long not in out


def test_value_overlapping_a_catalog_match_is_fully_masked() -> None:
    """REQ-ENG-011: a literal value longer than its catalog match leaves no tail visible.

    Real Stripe keys run past the 24 characters the pattern needs; the rule passes the full value.
    """
    tail = "TAIL" + "abcdefghijklmnopqrstuvwxyz0123456789"
    value = STRIPE + tail
    out = redact(f'STRIPE_SECRET_KEY = "{value}"', CATALOG, values=[value])
    assert tail not in out
    assert out == f'STRIPE_SECRET_KEY = "sk_live_{MASK}"'


def test_overlapping_catalog_patterns_leave_nothing_visible() -> None:
    """REQ-ENG-011: when one pattern's match sits inside another's, the union is masked."""
    catalog = (
        re.compile(r"(?P<prefix>AKIA)[A-Z0-9]{16}"),
        re.compile(r"(?P<prefix>secret_)[A-Za-z0-9]{40}"),
    )
    tail = "q" * 20
    secret = "secret_" + AWS + tail
    out = redact(secret, catalog)
    assert tail not in out and AWS not in out
    assert out == "secret_" + MASK


def test_adjacent_secrets_are_both_masked() -> None:
    """REQ-ENG-011: two secrets back to back are masked as one span, neither leaks."""
    out = redact(STRIPE + AWS, CATALOG)
    assert STRIPE not in out and AWS[4:] not in out


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("abcdefghijklmnop", "abcd" + MASK),
        ("abcdefgh", "ab" + MASK),
        ("abc", MASK),
        ("", MASK),
    ],
)
def test_mask_secret_keeps_at_most_a_quarter(value: str, expected: str) -> None:
    """REQ-ENG-011: short secrets keep proportionally less, so most of the value is hidden."""
    assert mask_secret(value) == expected


@pytest.mark.parametrize("missing", ["drydock_engine.secrets", "drydock_engine.secrets.catalog"])
def test_default_catalog_is_empty_while_the_catalog_module_is_missing(
    monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    """REQ-ENG-011: before T020 lands, the shared catalog is empty rather than an error."""

    def not_found(name: str) -> object:
        raise ModuleNotFoundError(f"No module named {missing!r}", name=missing)

    monkeypatch.setattr(redact_module.importlib, "import_module", not_found)
    default_catalog.cache_clear()
    try:
        assert default_catalog() == ()
    finally:
        default_catalog.cache_clear()


def test_a_missing_import_inside_the_catalog_module_propagates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-ENG-011: catalog.py importing a missing module is a bug, not "no catalog yet"."""

    def not_found(name: str) -> object:
        raise ModuleNotFoundError("No module named 'regex'", name="regex")

    monkeypatch.setattr(redact_module.importlib, "import_module", not_found)
    default_catalog.cache_clear()
    try:
        with pytest.raises(ModuleNotFoundError):
            default_catalog()
    finally:
        default_catalog.cache_clear()


def test_default_catalog_is_a_tuple_of_patterns() -> None:
    """REQ-ENG-011: `redact(text)` uses the DD-SECRET catalog module when present (T020)."""
    default_catalog.cache_clear()
    try:
        catalog = default_catalog()
        assert isinstance(catalog, tuple)
        assert all(isinstance(p, re.Pattern) for p in catalog)
    finally:
        default_catalog.cache_clear()


def test_redact_uses_the_default_catalog_when_none_is_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-ENG-011: with no catalog argument, the shared catalog is applied."""
    monkeypatch.setattr(redact_module, "default_catalog", lambda: CATALOG)
    assert redact(f"key={STRIPE}") == f"key=sk_live_{MASK}"


def test_a_broken_catalog_module_is_not_silently_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-ENG-011: only a missing catalog module falls back to empty; other errors propagate."""

    def boom(name: str) -> object:
        raise ImportError("catalog.py has a bug")

    monkeypatch.setattr(redact_module.importlib, "import_module", boom)
    default_catalog.cache_clear()
    try:
        with pytest.raises(ImportError, match="has a bug"):
            default_catalog()
    finally:
        default_catalog.cache_clear()
