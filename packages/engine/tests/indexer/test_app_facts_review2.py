"""App facts regressions from the second T011 review: linear-time scope lookups, per-fact
budgets, local in-memory `db`, positional and filtered origins, untraceable locals."""

import time

from drydock_engine.indexer import index_routes
from drydock_engine.types import RouteIndex, SourceFile

CORS_IMPORT = "from fastapi.middleware.cors import CORSMiddleware\n"


def _index(files: dict[str, str]) -> RouteIndex:
    return index_routes([SourceFile(path, text) for path, text in files.items()])


def test_app_facts_many_local_reassignments_stay_fast() -> None:
    """REQ-ENG-002, REQ-ENG-006: thousands of `o = [...]` / CORS pairs in one function index in
    linear time (bisect over assignment lines), each site seeing its own latest `o`."""
    pairs = 5000
    body = "".join(
        f"    o = ['https://h{i}.example']\n"
        "    app.add_middleware(CORSMiddleware, allow_origins=o)\n"
        for i in range(pairs)
    )
    start = time.perf_counter()
    index = _index({"main.py": CORS_IMPORT + "def build(app):\n" + body})
    assert time.perf_counter() - start < 4.0
    assert len(index.cors) == pairs
    assert index.cors[-1].allow_origins == (f"https://h{pairs - 1}.example",)


def test_app_facts_many_functions_stay_fast() -> None:
    """REQ-ENG-002, REQ-ENG-006: finding the enclosing function is O(1) per lookup, so a module
    with thousands of functions is not quadratic."""
    functions = "".join(f"def f{i}(db):\n    return db['c{i}'].find()\n" for i in range(8000))
    start = time.perf_counter()
    index = _index({"main.py": functions})
    assert time.perf_counter() - start < 4.0
    assert len(index.collections) == 8000


def test_app_facts_many_empty_fstring_parts_are_fast() -> None:
    """REQ-ENG-002, REQ-ENG-006: an f-string of 20,000 empty parts is cut by the per-fact step
    budget, not summed quadratically. (Larger inputs are dominated by CPython's own parser.)"""
    parts = "{a}" * 20000
    source = CORS_IMPORT + 'a = ""\n'
    source += f'app.add_middleware(CORSMiddleware, allow_origins=[f"{parts}"])\n'
    start = time.perf_counter()
    index = _index({"main.py": source})
    assert time.perf_counter() - start < 4.0
    assert index.cors[0].allow_origins is None


def test_app_facts_budget_is_per_fact() -> None:
    """REQ-ENG-006, REQ-ENG-017: an expensive earlier CORS site does not make a later, simple
    `["*"]` with credentials unknown."""
    literals = ", ".join(f"'https://h{i}.example'" for i in range(250))
    heavy = CORS_IMPORT + "".join(
        f"app.add_middleware(CORSMiddleware, allow_origins=[{literals}])\n" for _ in range(1000)
    )
    light = CORS_IMPORT + (
        "app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True)\n"
    )
    index = _index({"a.py": heavy, "z.py": light})
    last = index.cors[-1]
    assert (last.file, last.allow_origins, last.allow_credentials) == ("z.py", ("*",), True)


def test_app_facts_function_local_in_memory_db_is_not_mongo() -> None:
    """REQ-ENG-006: `db = {}` inside a function and a parameter `db: dict` are not Mongo
    databases; a parameter `db: AsyncIOMotorDatabase` is."""
    index = _index(
        {
            "main.py": (
                "def f():\n"
                "    db = {}\n"
                "    db['alice'] = 1\n"
                "    return db['bob']\n"
                "def g(db: dict):\n"
                "    return db['carol']\n"
                "def h(db: AsyncIOMotorDatabase):\n"
                "    return db.orders\n"
            )
        }
    )
    assert index.collections == ("orders",)


def test_app_facts_positional_and_star_args_origins() -> None:
    """REQ-ENG-006: positional origins and credentials follow Starlette's parameter order, and
    `*args` makes omitted values unknown."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + "a = CORSMiddleware(app, ['*'], ['GET'], ['*'], True)\n"
            + "app.add_middleware(CORSMiddleware, *opts)\n"
        }
    )
    assert [(c.allow_origins, c.allow_credentials) for c in index.cors] == [
        (("*",), True),
        (None, None),
    ]


def test_app_facts_filtered_comprehension_is_unknown() -> None:
    """REQ-ENG-006: `[o for o in O if o != "*"]` changes the items, so origins are unknown
    rather than reported as containing "*"."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + "O = ['*', 'https://a.example']\n"
            + "app.add_middleware(CORSMiddleware, allow_origins=[o for o in O if o != '*'])\n"
        }
    )
    assert index.cors[0].allow_origins is None


def test_app_facts_tuple_unpacked_local_does_not_fall_back_to_global() -> None:
    """REQ-ENG-006: a local `o, x = ...` shadows the module-level `o`; it is unknown, not the
    global value."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + "o = ['https://global.example']\n"
            + "def build(app):\n"
            + "    o, x = ['*'], 1\n"
            + "    app.add_middleware(CORSMiddleware, allow_origins=o)\n"
        }
    )
    assert index.cors[0].allow_origins is None
