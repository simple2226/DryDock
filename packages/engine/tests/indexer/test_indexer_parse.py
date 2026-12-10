"""Indexer robustness and purity tests (T010)."""

import ast
from pathlib import Path

import drydock_engine.indexer as indexer_package
from drydock_engine.indexer import index_routes
from drydock_engine.types import SourceFile

GOOD = """from fastapi import FastAPI
app = FastAPI()

@app.get("/ok")
def ok(): ...
"""

BROKEN = """from fastapi import FastAPI
app = FastAPI()

@app.get("/broken")
def broken(:
    pass
"""


def test_syntax_error_yields_no_routes_and_one_diagnostic() -> None:
    """REQ-ENG-002: a file that fails to parse gives zero routes and exactly one info diagnostic,
    with no exception, and other files are still indexed."""
    index = index_routes([SourceFile("app/broken.py", BROKEN), SourceFile("app/good.py", GOOD)])
    assert [r.handler.file for r in index.routes] == ["app/good.py"]
    assert len(index.diagnostics) == 1
    assert index.diagnostics[0].startswith("info: app/broken.py:5:")


def test_null_bytes_and_bom_do_not_raise() -> None:
    """REQ-ENG-002: source `ast.parse` rejects with ValueError is a diagnostic; a leading BOM is
    tolerated."""
    index = index_routes([SourceFile("nul.py", "x = 1\x00\n"), SourceFile("bom.py", "﻿" + GOOD)])
    assert [r.full_path for r in index.routes] == ["/ok"]
    assert len(index.diagnostics) == 1
    assert index.diagnostics[0].startswith("info: nul.py:")


def test_deeply_nested_source_does_not_raise() -> None:
    """REQ-ENG-002: source deep enough to exhaust the parser is a diagnostic, not a crash."""
    deep = "x = " + "(" * 5000 + "1" + ")" * 5000 + "\n"
    index = index_routes([SourceFile("deep.py", deep)])
    assert index.routes == ()
    assert len(index.diagnostics) == 1


def test_non_python_files_are_ignored() -> None:
    """REQ-ENG-002: only `.py` files are parsed; other inputs give no routes and no diagnostic."""
    index = index_routes([SourceFile("README.md", "@app.get('/x')"), SourceFile("bundle.js", "(")])
    assert index.routes == ()
    assert index.diagnostics == ()


ALLOWED_IMPORTS = {"ast", "bisect", "re", "collections", "collections.abc", "dataclasses", "typing"}


def test_indexer_imports_no_io_or_network_modules() -> None:
    """REQ-ENG-001: the indexer only reads its `SourceFile` input: it imports nothing beyond
    `ast`, `re`, typing helpers and the engine itself, and never calls `open`, `eval`, `exec`
    or `compile`."""
    package_dir = Path(indexer_package.__file__).parent
    sources = sorted(package_dir.glob("*.py"))
    assert sources
    for source in sources:
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                names = []
            for name in names:
                assert name in ALLOWED_IMPORTS or name.startswith("drydock_engine"), (
                    f"{source.name} imports {name}"
                )
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in {"open", "eval", "exec", "compile", "__import__"}, (
                    f"{source.name} calls {node.func.id}"
                )
