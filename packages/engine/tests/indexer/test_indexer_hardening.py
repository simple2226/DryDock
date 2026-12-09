"""Indexer hardening regressions from the T010 review: adversarial source parses but must not
crash the indexer or make it run for minutes, plus resolution gaps."""

import time
from textwrap import dedent

from drydock_engine.indexer import index_routes
from drydock_engine.types import BodyParam, SourceFile

ROUTE_HEADER = "from fastapi import FastAPI, Depends\napp = FastAPI()\n"


def test_huge_union_annotation_does_not_raise() -> None:
    """REQ-ENG-002: a parseable `int | int | ...` deeper than the recursion limit is analysed
    without RecursionError. 1500 members parses with `ast` (3000 does not), and exceeded the
    stack in the old recursive union flattening."""
    union = " | ".join(["int"] * 1500)
    source = ROUTE_HEADER + f"@app.get('/q')\ndef q(x: {union} = None): ...\n"
    index = index_routes([SourceFile("main.py", source)])
    assert index.diagnostics == ()
    (route,) = index.routes
    assert route.body_params == ()


def test_diamond_include_graph_is_fast() -> None:
    """REQ-ENG-002, REQ-ENG-005: a layered diamond include graph (two routers per layer, each
    included into both routers above) indexes in well under a second, not exponential time."""
    layers = 40
    lines = ["from fastapi import FastAPI, APIRouter", "app = FastAPI()"]
    for layer in range(layers):
        for side in "ab":
            lines.append(f"r{layer}{side} = APIRouter(prefix='/{layer}{side}')")
    lines += ["app.include_router(r0a)", "app.include_router(r0b)"]
    for layer in range(1, layers):
        for child in "ab":
            for parent in "ab":
                lines.append(f"r{layer - 1}{parent}.include_router(r{layer}{child})")
    lines += [f"@r{layers - 1}a.get('/leaf')", "def leaf(): ..."]
    start = time.perf_counter()
    index = index_routes([SourceFile("main.py", "\n".join(lines) + "\n")])
    assert time.perf_counter() - start < 2.0
    assert 1 <= len(index.routes) <= 64
    assert all(r.full_path.endswith("/39a/leaf") for r in index.routes)


def test_star_import_cycle_is_fast() -> None:
    """REQ-ENG-002: modules that star-import each other in a cycle do not cause exponential
    name resolution when a name is unresolvable."""
    files = []
    count = 6
    for i in range(count):
        others = "\n".join(f"from m{j} import *" for j in range(count) if j != i)
        files.append(SourceFile(f"m{i}.py", others + "\n"))
    files.append(
        SourceFile(
            "main.py",
            "from m0 import *\n" + ROUTE_HEADER + "@app.post('/x')\ndef x(q: Unknown): ...\n",
        )
    )
    start = time.perf_counter()
    index = index_routes(files)
    assert time.perf_counter() - start < 2.0
    (route,) = index.routes
    assert route.body_params == (BodyParam("q", "Unknown"),)


def test_long_include_chain_does_not_raise() -> None:
    """REQ-ENG-002: a very long chain of nested include_router calls is cut, not a crash."""
    n = 2000
    lines = ["from fastapi import APIRouter"]
    lines += [f"r{i} = APIRouter(prefix='/p')" for i in range(n)]
    lines += [f"r{i}.include_router(r{i + 1})" for i in range(n - 1)]
    lines += [f"@r{n - 1}.get('/leaf')", "def leaf(): ..."]
    index = index_routes([SourceFile("main.py", "\n".join(lines) + "\n")])
    assert len(index.routes) == 1


def test_depends_held_in_a_variable_is_a_dependency() -> None:
    """REQ-ENG-004: `auth = Depends(get_current_user)` used as a parameter default (directly or
    as `Annotated` metadata) is a dependency, not a body param."""
    source = dedent(
        """
        from typing import Annotated
        from fastapi import FastAPI, Depends

        app = FastAPI()
        auth = Depends(get_current_user)

        @app.get("/a")
        def a(user: dict = auth): ...

        @app.get("/b")
        def b(user: Annotated[dict, auth]): ...
        """
    )
    index = index_routes([SourceFile("main.py", source)])
    assert [(r.full_path, r.dependencies, r.body_params) for r in index.routes] == [
        ("/a", ("get_current_user",), ()),
        ("/b", ("get_current_user",), ()),
    ]


def test_call_form_scalar_annotation_is_not_body() -> None:
    """REQ-ENG-003: `constr(...)`/`conint(...)` annotations are scalars (query params)."""
    source = (
        ROUTE_HEADER
        + "@app.get('/s')\ndef s(q: constr(max_length=3) = 'a', n: conint(gt=0) = 1): ...\n"
    )
    (route,) = index_routes([SourceFile("main.py", source)]).routes
    assert route.body_params == ()


def test_module_import_wins_over_function_local_name() -> None:
    """REQ-ENG-004: a function-local `router = APIRouter()` does not shadow the module-level
    imported `router` for decorators at module level."""
    index = index_routes(
        [
            SourceFile(
                "app/x.py",
                "from fastapi import APIRouter\nrouter = APIRouter(prefix='/real')\n",
            ),
            SourceFile(
                "app/main.py",
                dedent(
                    """
                    from fastapi import APIRouter
                    from app.x import router

                    def build():
                        router = APIRouter(prefix='/local')
                        return router

                    @router.get("/r")
                    def r(): ...
                    """
                ),
            ),
        ]
    )
    assert [route.full_path for route in index.routes] == ["/real/r"]


def test_long_reexport_chain_keeps_unrelated_routes() -> None:
    """REQ-ENG-002: a 600-module re-export chain is cut by the resolution depth limit instead
    of raising, so routes elsewhere in the app are still indexed."""
    n = 600
    files = [SourceFile(f"m{i}.py", f"from m{i + 1} import thing\n") for i in range(n)]
    files.append(SourceFile(f"m{n}.py", "thing = 1\n"))
    files.append(
        SourceFile(
            "main.py",
            "from m0 import thing\n" + ROUTE_HEADER + "@app.get('/ok')\ndef ok(t: thing): ...\n",
        )
    )
    index = index_routes(files)
    assert [r.full_path for r in index.routes] == ["/ok"]
    assert index.diagnostics == ()
