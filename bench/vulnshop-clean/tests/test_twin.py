"""The clean twin keeps vulnshop's file layout and route list (REQ-EVAL-002).

Compared statically (ast), so neither app is imported twice. Skipped when ../vulnshop is absent,
as in an eval snapshot of a mutated variant."""

import ast
from pathlib import Path

import pytest
from vs_helpers import APP_ROOT

TWIN = APP_ROOT.parent / "vulnshop"
APP_PARTS = ("db.py", "backend", "frontend")
METHODS = {"get", "post", "put", "patch", "delete"}

pytestmark = pytest.mark.skipif(not TWIN.is_dir(), reason="../vulnshop is not present")


def app_files(root: Path) -> set[str]:
    return {
        p.relative_to(root).as_posix()
        for part in APP_PARTS
        for p in ([root / part] if (root / part).is_file() else (root / part).rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def routes(root: Path) -> set[tuple[str, str]]:
    found = set()
    for path in sorted((root / "backend").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        prefix = ""
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "APIRouter"
            ):
                for kw in node.keywords:
                    if kw.arg == "prefix" and isinstance(kw.value, ast.Constant):
                        prefix = kw.value.value
        for node in ast.walk(tree):
            if not isinstance(node, ast.AsyncFunctionDef | ast.FunctionDef):
                continue
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and dec.func.attr in METHODS
                    and dec.args
                    and isinstance(dec.args[0], ast.Constant)
                ):
                    owner = dec.func.value
                    base = prefix if isinstance(owner, ast.Name) and owner.id == "router" else ""
                    found.add((dec.func.attr.upper(), base + dec.args[0].value))
    return found


def test_same_file_layout():
    """REQ-EVAL-002: the clean twin has exactly vulnshop's app files (db.py, backend/,
    frontend/)."""
    assert app_files(APP_ROOT) == app_files(TWIN)


def test_same_route_list():
    """REQ-EVAL-002: the clean twin serves exactly vulnshop's routes (method and full path)."""
    clean = routes(APP_ROOT)
    assert len(clean) == 22
    assert clean == routes(TWIN)
