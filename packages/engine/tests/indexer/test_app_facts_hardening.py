"""App facts regressions from the T011 review: scoping, unknown values, missed shapes, false
collections, and adversarial input that must stay fast."""

import time
from textwrap import dedent

from drydock_engine.indexer import index_routes
from drydock_engine.types import CorsConfig, RouteIndex, SourceFile

CORS_IMPORT = "from fastapi.middleware.cors import CORSMiddleware\n"


def _index(files: dict[str, str]) -> RouteIndex:
    return index_routes([SourceFile(path, dedent(text)) for path, text in files.items()])


def test_app_facts_parameter_is_not_resolved_from_another_functions_local() -> None:
    """REQ-ENG-006: `origins` that is a parameter of the enclosing function is unknown; another
    function's local `origins = ['*']` must not leak in (false `high` for DD-CORS)."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + dedent(
                """
                def helper():
                    origins = ['*']

                def create_app(app, origins: list[str]):
                    app.add_middleware(
                        CORSMiddleware, allow_origins=origins, allow_credentials=True
                    )
                """
            )
        }
    )
    (cors,) = index.cors
    assert cors.allow_origins is None
    assert cors.allow_credentials is True


def test_app_facts_spread_kwargs_make_omitted_values_unknown() -> None:
    """REQ-ENG-006: with `**cfg`, an omitted `allow_credentials` is None (unknown), not
    Starlette's default False."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + "cfg = dict(allow_origins=['*'], allow_credentials=True)\n"
            + "app.add_middleware(CORSMiddleware, **cfg)\n"
        }
    )
    (cors,) = index.cors
    assert (cors.allow_origins, cors.allow_credentials) == (None, None)


def test_app_facts_env_getters_via_from_import_and_alias() -> None:
    """REQ-ENG-006, REQ-ENG-017: `from os import getenv` and `import os as o` env defaults are
    captured."""
    index = _index(
        {
            "a.py": CORS_IMPORT
            + "from os import getenv\n"
            + "app.add_middleware(CORSMiddleware,"
            + " allow_origins=getenv('CORS_ORIGINS', '*').split(','))\n",
            "b.py": CORS_IMPORT
            + "import os as o\n"
            + "app.add_middleware(CORSMiddleware,"
            + " allow_origins=o.environ.get('X', 'https://a.example,*').split(','))\n",
        }
    )
    assert [(c.allow_origins, c.origins_from_env) for c in index.cors] == [
        (("*",), True),
        (("https://a.example", "*"), True),
    ]


def test_app_facts_bare_string_origins_is_a_one_item_list() -> None:
    """REQ-ENG-006, REQ-ENG-017: `allow_origins=os.environ.get('CORS_ORIGINS', '*')` without
    `.split` still allows every origin in Starlette (`"*" in "*"`), so it is captured as ("*",)."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + "import os\n"
            + "app.add_middleware(CORSMiddleware,"
            + " allow_origins=os.environ.get('CORS_ORIGINS', '*'))\n"
        }
    )
    assert index.cors[0].allow_origins == ("*",)
    assert index.cors[0].origins_from_env is True


def test_app_facts_settings_factory_and_field_default() -> None:
    """REQ-ENG-006: `settings = get_settings()` (an lru_cache factory returning `Settings()`)
    and `Field(default=[...])` class defaults resolve."""
    index = _index(
        {
            "app/config.py": """
                from functools import lru_cache
                from pydantic import Field
                from pydantic_settings import BaseSettings

                class Settings(BaseSettings):
                    origins: list[str] = Field(default=["https://shop.example"])
                    credentials: bool = Field(True, description="cookies")

                @lru_cache
                def get_settings() -> Settings:
                    return Settings()

                settings = get_settings()
            """,
            "app/main.py": CORS_IMPORT
            + "from app.config import settings\n"
            + "app.add_middleware(CORSMiddleware, allow_origins=settings.origins,"
            + " allow_credentials=settings.credentials)\n",
        }
    )
    assert index.cors == (CorsConfig("app/main.py", 3, ("https://shop.example",), None, True),)


def test_app_facts_only_cors_registration_calls_are_configs() -> None:
    """REQ-ENG-006: `issubclass(CORSMiddleware, ...)` is not a CORS configuration."""
    index = _index({"main.py": CORS_IMPORT + "ok = issubclass(CORSMiddleware, object)\n"})
    assert index.cors == ()


def test_app_facts_in_memory_dict_named_db_is_not_mongo() -> None:
    """REQ-ENG-006: `db = {}` used as a dict does not produce collection names."""
    index = _index({"main.py": "db = {}\ndb['alice'] = 1\nprint(db['bob'])\n"})
    assert index.collections == ()


def test_app_facts_motor_database_attributes_are_not_collections() -> None:
    """REQ-ENG-006: Motor's `get_io_loop` and `delegate` are Database attributes."""
    index = _index(
        {
            "main.py": """
                from motor.motor_asyncio import AsyncIOMotorClient
                db = AsyncIOMotorClient().shop
                loop = db.get_io_loop()
                raw = db.delegate
                users = db.users
            """
        }
    )
    assert index.collections == ("users",)


def test_app_facts_starred_list_explosion_is_capped_and_fast() -> None:
    """REQ-ENG-002, REQ-ENG-006: nested starred lists that would expand to millions of origins
    are cut off quickly instead of hanging."""
    width, depth = 60, 6
    lines = [f"A{i} = [{', '.join([f'*A{i + 1}'] * width)}]" for i in range(depth)]
    lines.append(f"A{depth} = ['*']")
    source = (
        CORS_IMPORT + "\n".join(lines) + "\napp.add_middleware(CORSMiddleware, allow_origins=A0)\n"
    )
    start = time.perf_counter()
    index = _index({"main.py": source})
    assert time.perf_counter() - start < 2.0
    assert index.cors[0].allow_origins is None


def test_app_facts_cross_module_lookups_are_fast() -> None:
    """REQ-ENG-002, REQ-ENG-006: many references into a large module stay linear."""
    big = "import os\n" + "\n".join(f"v{i} = {i}" for i in range(5000))
    big += "\nX = os.getenv('O', 'https://a.example')\n"
    source = CORS_IMPORT + "from big import X\n"
    source += f"app.add_middleware(CORSMiddleware, allow_origins=[{', '.join(['X'] * 200)}])\n"
    start = time.perf_counter()
    index = _index({"big.py": big, "main.py": source})
    assert time.perf_counter() - start < 2.0
    assert index.cors[0].allow_origins == ("https://a.example",) * 200


def test_app_facts_nested_fstring_collection_name_is_capped_and_fast() -> None:
    """REQ-ENG-002, REQ-ENG-006: a collection name built from nested f-strings that would be
    huge is dropped quickly instead of hanging."""
    width, depth = 10, 8
    lines = [f'S{i} = f"{"".join(["{S" + str(i + 1) + "}"] * width)}"' for i in range(depth)]
    lines.append(f"S{depth} = 'ab'")
    source = (
        "from pymongo import MongoClient\ndb = MongoClient().shop\n"
        + "\n".join(lines)
        + "\nrows = db[S0].find()\n"
    )
    start = time.perf_counter()
    index = _index({"main.py": source})
    assert time.perf_counter() - start < 2.0
    assert index.collections == ()


def test_app_facts_origins_from_env_is_origins_only_and_not_for_required_env() -> None:
    """REQ-ENG-017 (ADR-017): `origins_from_env` is set only when the origins themselves come
    from an env default. A literal `["*"]` next to an env-default regex is not from env, and
    `os.environ["X"]` (no default) is unknown, not from env."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + "import os\n"
            + "app.add_middleware(CORSMiddleware, allow_origins=['*'],"
            + " allow_origin_regex=os.getenv('R', '.*'), allow_credentials=True)\n"
            + "app.add_middleware(CORSMiddleware, allow_origins=os.environ['X'].split(','))\n"
        }
    )
    assert [(c.allow_origins, c.allow_origin_regex, c.origins_from_env) for c in index.cors] == [
        (("*",), ".*", False),
        (None, None, False),
    ]


def test_app_facts_env_flag_survives_the_value_cache() -> None:
    """REQ-ENG-017 (ADR-017): two CORS sites sharing one env-derived constant are both marked
    `origins_from_env`, even though the second evaluation is served from the cache."""
    index = _index(
        {
            "main.py": CORS_IMPORT
            + "import os\n"
            + "ORIGINS = os.environ.get('CORS_ORIGINS', '*').split(',')\n"
            + "app.add_middleware(CORSMiddleware, allow_origins=ORIGINS)\n"
            + "other.add_middleware(CORSMiddleware, allow_origins=ORIGINS)\n"
        }
    )
    assert [(c.allow_origins, c.origins_from_env) for c in index.cors] == [
        (("*",), True),
        (("*",), True),
    ]
