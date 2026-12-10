"""Secret redaction with a pluggable catalog (REQ-ENG-011).

A catalog is a sequence of compiled regexes, one per secret kind. Each match is replaced by a
prefix and asterisks: the text of the pattern's named group `prefix` when it has one (e.g.
`(?P<prefix>sk_live_)[A-Za-z0-9]{24}`), otherwise at most a quarter of the match, capped at four
characters. The mask is fixed-width, so the redacted form does not reveal the secret's length.

The shared catalog is owned by DD-SECRET (T020): `drydock_engine.secrets.catalog.CATALOG`, a
sequence of compiled patterns. It is loaded lazily, so the dependency points from this module to
the catalog and the catalog never needs to import this one. Until that module exists the default
catalog is empty; any other failure to import it is raised, never swallowed.

Pure: no IO. The import of the catalog module is of engine code, never of scanned code.
"""

import importlib
import re
from collections.abc import Iterable, Sequence
from functools import cache
from typing import Final

MASK: Final = "*" * 8
CATALOG_MODULE: Final = "drydock_engine.secrets.catalog"
CATALOG_ATTRIBUTE: Final = "CATALOG"
MAX_KEPT: Final = 4

_CATALOG_MODULE_PATHS: Final = frozenset({"drydock_engine.secrets", CATALOG_MODULE})

Catalog = Sequence[re.Pattern[str]]


@cache
def default_catalog() -> tuple[re.Pattern[str], ...]:
    """The shared DD-SECRET catalog, or `()` while `secrets/catalog.py` does not exist yet."""
    try:
        module = importlib.import_module(CATALOG_MODULE)
    except ModuleNotFoundError as exc:
        # Only "the catalog (or its package) is not built yet" falls back to empty. A missing
        # module imported *by* catalog.py is a real bug and must surface.
        if exc.name in _CATALOG_MODULE_PATHS:
            return ()
        raise
    return tuple(getattr(module, CATALOG_ATTRIBUTE))


def mask_secret(value: str) -> str:
    """Keep at most a quarter of `value` (never more than four characters), then asterisks."""
    return value[: min(MAX_KEPT, len(value) // 4)] + MASK


def redact(text: str, catalog: Catalog | None = None, *, values: Iterable[str] = ()) -> str:
    """Replace each catalog secret and each literal in `values` with prefix-and-asterisks.

    `catalog=None` uses the shared catalog. `values` are literal secrets a rule identified
    without a catalog pattern (e.g. a high-entropy `*_SECRET` assignment).

    Every match of every pattern and every occurrence of every value is located on the
    original text first; overlapping or touching spans are merged and each merged span is
    masked once. Masking one hit can therefore never hide another from its matcher and leave
    part of a secret visible.
    """
    patterns = default_catalog() if catalog is None else catalog
    spans: list[tuple[int, int, str | None]] = []  # (start, end, kept prefix)
    for pattern in patterns:
        for match in pattern.finditer(text):
            if match.end() > match.start():
                spans.append((match.start(), match.end(), _prefix(match)))
    for value in {v for v in values if v}:
        index = text.find(value)
        while index != -1:
            spans.append((index, index + len(value), None))
            index = text.find(value, index + 1)
    if not spans:
        return text

    spans.sort(key=lambda span: (span[0], -span[1]))
    merged: list[tuple[int, int, str | None]] = []
    for start, end, prefix in spans:
        if merged and start <= merged[-1][1]:
            m_start, m_end, m_prefix = merged[-1]
            if m_prefix is None and start == m_start:
                m_prefix = prefix
            merged[-1] = (m_start, max(m_end, end), m_prefix)
        else:
            merged.append((start, end, prefix))

    out: list[str] = []
    cursor = 0
    for start, end, prefix in merged:
        out.append(text[cursor:start])
        out.append(prefix + MASK if prefix else mask_secret(text[start:end]))
        cursor = end
    out.append(text[cursor:])
    return "".join(out)


def _prefix(match: re.Match[str]) -> str | None:
    """The pattern's `prefix` group, kept only when it starts the match (e.g. `sk_live_`)."""
    if "prefix" not in match.re.groupindex or match.group("prefix") is None:
        return None
    if match.start("prefix") != match.start():
        return None
    return match.group("prefix")
