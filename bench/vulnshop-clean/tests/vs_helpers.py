"""Helpers shared by vulnshop's tests (imported by conftest and by test modules)."""

import asyncio
import importlib
import re
from dataclasses import dataclass
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
PASSWORD = "correct-horse-1"

# Key shapes (DD-SECRET catalog) and the fixture placeholders that stand in for them.
SECRET_PATTERNS = {
    "stripe": re.compile(r"sk_live_[0-9A-Za-z]{10,}|\{\{FAKE_STRIPE_LIVE\}\}"),
    "aws": re.compile(r"AKIA[0-9A-Z]{16}|\{\{FAKE_AWS_ACCESS_KEY\}\}"),
    "openai": re.compile(r"sk-[A-Za-z0-9_-]{20,}|\{\{FAKE_OPENAI_KEY\}\}"),
}


@dataclass(frozen=True)
class User:
    id: str
    email: str
    headers: dict[str, str]


def load_app():
    """Import the app lazily: if a fix makes startup fail, only tests that need the app error,
    and collection still succeeds."""
    return importlib.import_module("backend.server").app


def run(coro):
    """Run one database coroutine from a synchronous test."""
    return asyncio.run(coro)


def source(relative: str) -> str:
    """Text of a vulnshop file, by path relative to the app root."""
    return (APP_ROOT / relative).read_text(encoding="utf-8")


SKIP_PARTS = {"tests", "__pycache__", "node_modules", ".pytest_cache"}


def files_holding(kind: str, *, frontend: bool) -> list[str]:
    """App files (relative paths) that hold a `kind` key, literal or placeholder.

    frontend=True scans everything under frontend/; frontend=False scans the rest of the app
    (backend/, db.py, any new module), so moving a key to another file does not hide it. Only
    file names are returned, so a failing test never prints the key itself."""
    pattern = SECRET_PATTERNS[kind]
    hits = []
    for path in sorted(APP_ROOT.rglob("*")):
        rel = path.relative_to(APP_ROOT)
        if not path.is_file() or SKIP_PARTS.intersection(rel.parts):
            continue
        if (rel.parts[0] == "frontend") != frontend:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if pattern.search(text):
            hits.append(rel.as_posix())
    return hits
