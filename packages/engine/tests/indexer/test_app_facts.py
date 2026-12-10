"""App-level facts tests (T011): CORS configuration, routers and prefixes, Mongo collections."""

from textwrap import dedent

from drydock_engine.indexer import index_routes
from drydock_engine.types import CorsConfig, RouteIndex, SourceFile


def _index(files: dict[str, str]) -> RouteIndex:
    return index_routes([SourceFile(path, dedent(text)) for path, text in files.items()])


# --- one app file per shape (snapshot) --------------------------------------------------------

EMERGENT_SERVER = """
    from fastapi import FastAPI, APIRouter
    from starlette.middleware.cors import CORSMiddleware
    from motor.motor_asyncio import AsyncIOMotorClient
    import os

    mongo_url = os.environ['MONGO_URL']
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.environ['DB_NAME']]

    app = FastAPI()
    api_router = APIRouter(prefix="/api")

    @api_router.get("/status")
    async def get_status_checks():
        return await db.status_checks.find().to_list(1000)

    @api_router.post("/orders")
    async def create_order(order: dict):
        await db["orders"].insert_one(order)
        user = await db.users.find_one({"id": order["user_id"]})
        return user

    app.include_router(api_router)

    app.add_middleware(
        CORSMiddleware,
        allow_credentials=True,
        allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
        allow_methods=["*"],
        allow_headers=["*"],
    )
"""


def test_emergent_server_snapshot() -> None:
    """REQ-ENG-006, REQ-ENG-017: the Emergent `server.py` shape: env-default CORS with
    credentials, a prefixed `api_router`, and Motor collections via `db.x` and `db["x"]`."""
    index = _index({"backend/server.py": EMERGENT_SERVER})
    assert index.cors == (
        CorsConfig(
            file="backend/server.py",
            lineno=26,
            allow_origins=("*",),
            allow_origin_regex=None,
            allow_credentials=True,
            origins_from_env=True,
        ),
    )
    assert index.routers == (("api_router", "/api"),)
    assert index.collections == ("orders", "status_checks", "users")


def test_literal_origin_list_snapshot() -> None:
    """REQ-ENG-006, REQ-ENG-017: a literal origin list with literal credentials, via
    `add_middleware`; literal origins are not `origins_from_env`."""
    index = _index(
        {
            "main.py": """
                from fastapi import FastAPI
                from fastapi.middleware.cors import CORSMiddleware

                origins = ["https://app.example.com", "http://localhost:3000"]
                app = FastAPI()
                app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False)
            """
        }
    )
    assert index.cors == (
        CorsConfig("main.py", 7, ("https://app.example.com", "http://localhost:3000"), None, False),
    )


def test_middleware_list_with_regex_snapshot() -> None:
    """REQ-ENG-006: `FastAPI(middleware=[Middleware(CORSMiddleware, ...)])` with a regex and
    defaults: no `allow_origins` gives `()`, no `allow_credentials` gives Starlette's False."""
    index = _index(
        {
            "app/main.py": """
                from fastapi import FastAPI
                from starlette.middleware import Middleware
                from starlette.middleware.cors import CORSMiddleware

                app = FastAPI(
                    middleware=[Middleware(CORSMiddleware, allow_origin_regex=".*")]
                )
            """
        }
    )
    assert index.cors == (CorsConfig("app/main.py", 7, (), ".*", False),)


def test_non_literal_values_snapshot() -> None:
    """REQ-ENG-006 (contracts-v2): non-literal credentials and origins are None (unknown); a
    function-local origin list and an env var without a default are handled."""
    index = _index(
        {
            "app/factory.py": """
                import os
                from fastapi import FastAPI
                from fastapi.middleware.cors import CORSMiddleware

                def create_app() -> FastAPI:
                    app = FastAPI()
                    allowed = [o.strip() for o in os.environ["ORIGINS"].split(",")]
                    app.add_middleware(
                        CORSMiddleware,
                        allow_origins=allowed,
                        allow_credentials=os.getenv("CREDS") == "1",
                    )
                    local = ["https://a.example"]
                    app.add_middleware(CORSMiddleware, allow_origins=local)
                    return app
            """
        }
    )
    assert index.cors == (
        CorsConfig("app/factory.py", 9, None, None, None),
        CorsConfig("app/factory.py", 15, ("https://a.example",), None, False),
    )


def test_settings_derived_cors_snapshot() -> None:
    """REQ-ENG-006: origins and credentials read from a settings class default, across
    modules, and `CORSMiddleware(app, ...)` wrapping."""
    index = _index(
        {
            "app/config.py": """
                import os
                from pydantic_settings import BaseSettings

                class Settings(BaseSettings):
                    CORS_ORIGINS: list[str] = ["https://shop.example"]
                    CORS_REGEX: str = os.getenv("CORS_REGEX", "https://.*\\\\.example")

                settings = Settings()
            """,
            "app/main.py": """
                from fastapi import FastAPI
                from starlette.middleware.cors import CORSMiddleware
                from app.config import settings

                app = FastAPI()
                asgi = CORSMiddleware(
                    app,
                    allow_origins=settings.CORS_ORIGINS,
                    allow_origin_regex=settings.CORS_REGEX,
                    allow_credentials=True,
                )
            """,
        }
    )
    assert index.cors == (
        CorsConfig("app/main.py", 7, ("https://shop.example",), "https://.*\\.example", True),
    )


# --- routers ---------------------------------------------------------------------------------


def test_routers_and_prefixes_across_modules() -> None:
    """REQ-ENG-006: every `APIRouter` is listed with its own prefix, in file order; apps are
    not routers."""
    index = _index(
        {
            "app/main.py": """
                from fastapi import FastAPI
                from app.routers import items, users
                app = FastAPI()
                app.include_router(items.router)
                app.include_router(users.router, prefix="/api")
            """,
            "app/routers/items.py": """
                from fastapi import APIRouter
                router = APIRouter(prefix="/items")
                admin = APIRouter()
            """,
            "app/routers/users.py": """
                from fastapi import APIRouter
                PREFIX = "/users"
                router = APIRouter(prefix=PREFIX, tags=["users"])
            """,
        }
    )
    assert index.routers == (("router", "/items"), ("admin", ""), ("router", "/users"))


# --- collections -----------------------------------------------------------------------------


def test_collections_from_imported_db_and_constants() -> None:
    """REQ-ENG-006: `db["name"]`, `db.name`, `db.get_collection("name")` and a collection-name
    constant are recorded when `db` is imported from the module that builds it."""
    index = _index(
        {
            "app/database.py": """
                from pymongo import MongoClient
                client = MongoClient("mongodb://localhost")
                db = client.get_database("shop")
                PAYMENTS = "payments"
            """,
            "app/repo.py": """
                from app.database import db, PAYMENTS

                users = db.users
                carts = db["carts"]
                invoices = db.get_collection("invoices")

                def pay(doc):
                    return db[PAYMENTS].insert_one(doc)

                def name():
                    return db.name
            """,
        }
    )
    assert index.collections == ("carts", "invoices", "payments", "users")


def test_collections_via_client_chain_and_request_state() -> None:
    """REQ-ENG-006: `client.shop.orders` and `request.app.mongodb["x"]` / `app.state.db.x.find()`
    are collection references."""
    index = _index(
        {
            "main.py": """
                from motor.motor_asyncio import AsyncIOMotorClient
                client = AsyncIOMotorClient()

                async def a():
                    return await client.shop.orders.find_one({})

                async def b(request):
                    return await request.app.mongodb["sessions"].find_one({})

                async def c(app):
                    return await app.state.db.audit.insert_one({})

                async def d():
                    return await client["shop"]["tokens"].delete_one({})
            """
        }
    )
    assert index.collections == ("audit", "orders", "sessions", "tokens")


def test_sqlalchemy_session_named_db_is_not_a_collection_source() -> None:
    """REQ-ENG-006: a `db` that is a SQL session (`db.query`, `db.add`, `db.commit`) does not
    produce collection names; only Mongo-shaped access does."""
    index = _index(
        {
            "main.py": """
                from fastapi import Depends
                from sqlalchemy.orm import Session

                def list_users(db: Session = Depends(get_db)):
                    items = db.query(User).all()
                    db.add(User())
                    db.commit()
                    return items
            """
        }
    )
    assert index.collections == ()


def test_app_facts_are_deterministic() -> None:
    """REQ-ENG-006: the same files in any order give identical facts."""
    files = [
        SourceFile("backend/server.py", dedent(EMERGENT_SERVER)),
        SourceFile("backend/other.py", "from server import db\nx = db.zeta.find()\n"),
    ]
    first, second = index_routes(files), index_routes(list(reversed(files)))
    assert (first.cors, first.routers, first.collections) == (
        second.cors,
        second.routers,
        second.collections,
    )
    assert "zeta" in first.collections
