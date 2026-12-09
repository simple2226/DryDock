"""Route indexer tests (T010): router forms, parameters and inherited dependencies."""

from textwrap import dedent

from drydock_engine.indexer import index_routes
from drydock_engine.types import BodyParam, HandlerRef, Route, RouteIndex, SourceFile


def _files(**sources: str) -> list[SourceFile]:
    """`backend__app__main_py="..."` -> SourceFile("backend/app/main.py", ...)."""
    return [
        SourceFile(name.replace("__", "/").removesuffix("_py") + ".py", dedent(text))
        for name, text in sources.items()
    ]


def _index(**sources: str) -> RouteIndex:
    return index_routes(_files(**sources))


def _by_path(index: RouteIndex) -> dict[str, Route]:
    return {r.full_path: r for r in index.routes}


# --- one fixture per form (REQ-ENG-004) ---------------------------------------------------------

FASTAPI_APP = """
    from fastapi import FastAPI

    app = FastAPI()

    @app.get("/health")
    def health():
        return {"ok": True}
"""

APIROUTER_PREFIX_DEPS = """
    from fastapi import APIRouter, Depends
    from .auth import get_current_user

    router = APIRouter(prefix="/items", dependencies=[Depends(get_current_user)])

    @router.get("/{item_id}")
    async def read_item(item_id: str):
        return {}
"""

INCLUDE_ROUTER_MAIN = """
    from fastapi import FastAPI, Depends
    from app.routers import users
    from app.deps import verify_api_key

    app = FastAPI()
    app.include_router(users.router, prefix="/api/users", dependencies=[Depends(verify_api_key)])
"""

INCLUDE_ROUTER_USERS = """
    from fastapi import APIRouter

    router = APIRouter()

    @router.get("/me")
    def me():
        return {}
"""

METHOD_DECORATORS = """
    from fastapi import FastAPI

    app = FastAPI()

    @app.get("/r")
    def do_get(): ...

    @app.post("/r")
    def do_post(): ...

    @app.put("/r")
    def do_put(): ...

    @app.patch("/r")
    def do_patch(): ...

    @app.delete("/r")
    def do_delete(): ...

    @app.api_route("/multi", methods=["GET", "post"])
    def do_multi(): ...

    @app.api_route("/default")
    def do_default(): ...
"""

DEPENDS_DEFAULT = """
    from fastapi import FastAPI, Depends

    app = FastAPI()

    @app.delete("/orders/{order_id}")
    def delete_order(order_id: str, user=Depends(get_current_user)):
        return {}
"""

SECURITY_DEFAULT = """
    from fastapi import FastAPI, Security
    from fastapi.security import SecurityScopes

    app = FastAPI()

    @app.get("/admin")
    def admin(scopes: SecurityScopes, user: dict = Security(require_admin, scopes=["admin"])):
        return {}
"""

ANNOTATED_DEPENDS = """
    from typing import Annotated
    from fastapi import FastAPI, Depends

    app = FastAPI()

    @app.get("/profile")
    def profile(user: Annotated[dict, Depends(get_current_active_user)]):
        return user
"""


def test_fastapi_app_route() -> None:
    """REQ-ENG-004: routes on a `FastAPI()` instance are indexed with their handler."""
    index = _index(main_py=FASTAPI_APP)
    assert index.routes == (
        Route(
            methods=("GET",),
            full_path="/health",
            handler=HandlerRef("main.py", 7, "health"),
            dependencies=(),
            path_params=(),
            body_params=(),
            decorator_kwargs={},
            auth_detected=False,
            auth_confidence="high",
        ),
    )
    assert index.diagnostics == ()


def test_apirouter_prefix_and_dependencies() -> None:
    """REQ-ENG-004, REQ-ENG-005: `APIRouter(prefix=, dependencies=)` prefixes the path and
    its dependencies are inherited by the route."""
    index = _index(app__items_py=APIROUTER_PREFIX_DEPS)
    (route,) = index.routes
    assert route.full_path == "/items/{item_id}"
    assert route.dependencies == ("get_current_user",)
    assert route.path_params == ("item_id",)
    assert route.handler == HandlerRef("app/items.py", 8, "read_item")


def test_include_router_prefix_and_dependencies_across_files() -> None:
    """REQ-ENG-004, REQ-ENG-005: `include_router(r, prefix=, dependencies=)` on a router imported
    from another module applies the include prefix and dependencies."""
    index = _index(app__main_py=INCLUDE_ROUTER_MAIN, app__routers__users_py=INCLUDE_ROUTER_USERS)
    (route,) = index.routes
    assert route.full_path == "/api/users/me"
    assert route.dependencies == ("verify_api_key",)
    assert route.handler.file == "app/routers/users.py"


def test_method_decorators_and_api_route() -> None:
    """REQ-ENG-004: `@x.get/post/put/patch/delete` and `@x.api_route(methods=...)`."""
    index = _index(main_py=METHOD_DECORATORS)
    got = {(r.handler.function, r.methods, r.full_path) for r in index.routes}
    assert got == {
        ("do_get", ("GET",), "/r"),
        ("do_post", ("POST",), "/r"),
        ("do_put", ("PUT",), "/r"),
        ("do_patch", ("PATCH",), "/r"),
        ("do_delete", ("DELETE",), "/r"),
        ("do_multi", ("GET", "POST"), "/multi"),
        ("do_default", ("GET",), "/default"),
    }
    multi = next(r for r in index.routes if r.handler.function == "do_multi")
    assert multi.decorator_kwargs == {"methods": "['GET', 'post']"}


def test_depends_default() -> None:
    """REQ-ENG-004: a `Depends(x)` default is a resolved dependency, not a body param."""
    (route,) = _index(main_py=DEPENDS_DEFAULT).routes
    assert route.dependencies == ("get_current_user",)
    assert route.body_params == ()
    assert route.path_params == ("order_id",)


def test_security_default() -> None:
    """REQ-ENG-004: a `Security(x, scopes=...)` default is a dependency; `SecurityScopes` is
    injected by FastAPI and is not a body param."""
    (route,) = _index(main_py=SECURITY_DEFAULT).routes
    assert route.dependencies == ("require_admin",)
    assert route.body_params == ()


def test_annotated_depends() -> None:
    """REQ-ENG-004: `Annotated[T, Depends(x)]` is a dependency."""
    (route,) = _index(main_py=ANNOTATED_DEPENDS).routes
    assert route.dependencies == ("get_current_active_user",)
    assert route.body_params == ()


def test_annotated_alias_from_another_module() -> None:
    """REQ-ENG-004: an `Annotated[..., Depends(x)]` alias defined in another module resolves."""
    index = _index(
        app__api__deps_py="""
            from typing import Annotated
            from fastapi import Depends
            from app.core.security import get_current_user

            CurrentUser = Annotated[dict, Depends(get_current_user)]
        """,
        app__api__routes__items_py="""
            from fastapi import APIRouter
            from app.api.deps import CurrentUser

            router = APIRouter(prefix="/items")

            @router.get("/")
            def list_items(current_user: CurrentUser, skip: int = 0):
                return []
        """,
    )
    (route,) = index.routes
    assert route.dependencies == ("get_current_user",)
    assert route.body_params == ()


def test_class_dependency_without_argument() -> None:
    """REQ-ENG-004: `svc: Service = Depends()` depends on the annotated class."""
    (route,) = _index(
        main_py="""
            from fastapi import FastAPI, Depends
            app = FastAPI()

            @app.get("/x")
            def x(svc: ItemService = Depends()):
                return {}
        """
    ).routes
    assert route.dependencies == ("ItemService",)


# --- REQ-ENG-005: nested inheritance ---------------------------------------------------------


def test_nested_dependency_inheritance_is_the_union_in_fastapi_order() -> None:
    """REQ-ENG-005: dependencies from the app, every include_router, every router, the decorator
    and the handler signature all appear, outermost first, without duplicates."""
    index = _index(
        backend__server_py="""
            from fastapi import FastAPI, Depends
            from routes.api import api_router

            app = FastAPI(dependencies=[Depends(app_dep)])
            app.include_router(api_router, prefix="/v1", dependencies=[Depends(include_api_dep)])
        """,
        backend__routes__api_py="""
            from fastapi import APIRouter, Depends
            from .orders import router as orders_router

            api_router = APIRouter(prefix="/api", dependencies=[Depends(api_dep)])
            api_router.include_router(
                orders_router, prefix="/orders", dependencies=[Depends(include_orders_dep)]
            )
        """,
        backend__routes__orders_py="""
            from fastapi import APIRouter, Depends, Security

            router = APIRouter(prefix="/o", dependencies=[Security(orders_dep)])

            @router.put("/{order_id}", dependencies=[Depends(decorator_dep)])
            async def update_order(order_id: str, user=Depends(get_current_user)):
                return {}
        """,
    )
    (route,) = index.routes
    assert route.full_path == "/v1/api/orders/o/{order_id}"
    assert route.dependencies == (
        "app_dep",
        "include_api_dep",
        "api_dep",
        "include_orders_dep",
        "orders_dep",
        "decorator_dep",
        "get_current_user",
    )
    assert index.diagnostics == ()


def test_router_included_twice_yields_both_paths() -> None:
    """REQ-ENG-005: a router mounted twice gives one route per mount, each with its own deps."""
    index = _index(
        main_py="""
            from fastapi import FastAPI, Depends, APIRouter

            app = FastAPI()
            router = APIRouter()

            @router.get("/ping")
            def ping(): ...

            app.include_router(router, prefix="/v1")
            app.include_router(router, prefix="/v2", dependencies=[Depends(get_current_user)])
        """
    )
    routes = _by_path(index)
    assert set(routes) == {"/v1/ping", "/v2/ping"}
    assert routes["/v1/ping"].dependencies == ()
    assert routes["/v2/ping"].dependencies == ("get_current_user",)


def test_unresolved_include_receiver_still_applies_prefix_and_dependencies() -> None:
    """REQ-ENG-005: `app.include_router` inside a factory taking `app` as an argument still
    applies the include's prefix and dependencies."""
    index = _index(
        app__routes_py="""
            from fastapi import APIRouter
            router = APIRouter(prefix="/things")

            @router.post("")
            def create(): ...
        """,
        app__setup_py="""
            from fastapi import Depends
            from app.routes import router

            def register(app):
                app.include_router(router, prefix="/api", dependencies=[Depends(require_user)])
        """,
    )
    (route,) = index.routes
    assert route.full_path == "/api/things"
    assert route.dependencies == ("require_user",)


def test_dependency_list_constant_and_depends_variable() -> None:
    """REQ-ENG-005: `dependencies=AUTH` where AUTH is a module-level list, and a list element that
    is a module-level `Depends(...)` variable, both resolve to the dependency name."""
    (route,) = _index(
        main_py="""
            from fastapi import APIRouter, Depends

            auth = Depends(verify_token)
            AUTH = [auth]
            router = APIRouter(dependencies=AUTH)

            @router.get("/secret")
            def secret(): ...
        """
    ).routes
    assert route.dependencies == ("verify_token",)


# --- REQ-ENG-003: full route record ----------------------------------------------------------


def test_route_records_params_and_decorator_kwargs() -> None:
    """REQ-ENG-003: methods, full path, handler, dependencies, path params, body params with
    annotations and decorator kwargs are all recorded."""
    index = _index(
        server_py="""
            from typing import Any, Annotated, Optional
            from fastapi import FastAPI, APIRouter, Body, Depends, Query, Request, BackgroundTasks
            from pydantic import BaseModel

            class Status(str, Enum):
                open = "open"

            class OrderIn(BaseModel):
                note: str

            app = FastAPI()
            api_router = APIRouter(prefix="/api")

            @api_router.post(
                "/users/{user_id}/orders/{order_id}",
                response_model=OrderOut,
                status_code=201,
            )
            async def create_order(
                user_id: str,
                order_id: int,
                request: Request,
                tasks: BackgroundTasks,
                order: OrderIn,
                filters: dict,
                raw=Body(...),
                embedded: Annotated[Optional[OrderIn], Body(embed=True)] = None,
                items: list[str] = [],
                q: Optional[str] = None,
                status: Status = Status.open,
                anything: Any = None,
                untyped=None,
                limit: Annotated[int, Query(le=100)] = 10,
                user: dict = Depends(get_current_user),
            ):
                return {}

            app.include_router(api_router)
        """
    )
    (route,) = index.routes
    assert route == Route(
        methods=("POST",),
        full_path="/api/users/{user_id}/orders/{order_id}",
        handler=HandlerRef("server.py", 20, "create_order"),
        dependencies=("get_current_user",),
        path_params=("user_id", "order_id"),
        body_params=(
            BodyParam("order", "OrderIn"),
            BodyParam("filters", "dict"),
            BodyParam("raw", None),
            BodyParam("embedded", "Annotated[Optional[OrderIn], Body(embed=True)]"),
            BodyParam("items", "list[str]"),
        ),
        decorator_kwargs={"response_model": "OrderOut", "status_code": "201"},
        auth_detected=False,
        auth_confidence="high",
    )


def test_five_router_styles_snapshot() -> None:
    """REQ-ENG-003, REQ-ENG-004: snapshot over five router styles (bare app, prefixed router,
    cross-module include, settings-derived prefix, nested routers)."""
    index = _index(
        app__main_py="""
            from fastapi import FastAPI
            from app.core.config import settings
            from app.api.main import api_router
            from app.routers import reports

            app = FastAPI(title="shop")

            @app.get("/")
            def root(): ...

            app.include_router(api_router, prefix=settings.API_V1_STR)
            app.include_router(reports.router)
        """,
        app__core__config_py="""
            from pydantic_settings import BaseSettings

            class Settings(BaseSettings):
                API_V1_STR: str = "/api/v1"

            settings = Settings()
        """,
        app__api__main_py="""
            from fastapi import APIRouter
            from app.api.routes import items, login

            api_router = APIRouter()
            api_router.include_router(login.router, tags=["login"])
            api_router.include_router(items.router, prefix="/items")
        """,
        app__api__routes__items_py="""
            from fastapi import APIRouter, Depends
            from app.api.deps import get_current_active_user

            router = APIRouter(dependencies=[Depends(get_current_active_user)])

            @router.get("/")
            def read_items(): ...

            @router.patch("/{id}")
            def update_item(id: int, item_in: ItemUpdate): ...
        """,
        app__api__routes__login_py="""
            from fastapi import APIRouter
            router = APIRouter()

            @router.post("/login/access-token")
            def login_access_token(form_data: OAuth2PasswordRequestForm = Depends()): ...
        """,
        app__routers__reports_py="""
            from fastapi import APIRouter
            PREFIX = "/reports"
            router = APIRouter(prefix=PREFIX)

            @router.get(f"{PREFIX}-summary")
            def summary(): ...
        """,
    )
    snapshot = [
        (r.handler.file, r.handler.function, r.methods, r.full_path, r.dependencies)
        for r in index.routes
    ]
    assert snapshot == [
        (
            "app/api/routes/items.py",
            "read_items",
            ("GET",),
            "/api/v1/items/",
            ("get_current_active_user",),
        ),
        (
            "app/api/routes/items.py",
            "update_item",
            ("PATCH",),
            "/api/v1/items/{id}",
            ("get_current_active_user",),
        ),
        (
            "app/api/routes/login.py",
            "login_access_token",
            ("POST",),
            "/api/v1/login/access-token",
            ("OAuth2PasswordRequestForm",),
        ),
        ("app/main.py", "root", ("GET",), "/", ()),
        ("app/routers/reports.py", "summary", ("GET",), "/reports/reports-summary", ()),
    ]
    update = next(r for r in index.routes if r.handler.function == "update_item")
    assert update.body_params == (BodyParam("item_in", "ItemUpdate"),)
    assert index.diagnostics == ()


def test_relative_imports_and_suffix_module_resolution() -> None:
    """REQ-ENG-004: `from .routers import users` and imports rooted below the repo root
    (`backend/` as the import root) both resolve."""
    index = _index(
        backend__server_py="""
            from fastapi import FastAPI
            from routers import users
            from .routers.admin import router as admin_router

            app = FastAPI()
            app.include_router(users.router, prefix="/u")
            app.include_router(admin_router, prefix="/a")
        """,
        backend__routers__users_py="""
            from fastapi import APIRouter
            router = APIRouter()

            @router.get("/list")
            def list_users(): ...
        """,
        backend__routers__admin_py="""
            from fastapi import APIRouter
            router = APIRouter()

            @router.get("/panel")
            def panel(): ...
        """,
    )
    assert set(_by_path(index)) == {"/u/list", "/a/panel"}


def test_include_cycle_terminates() -> None:
    """REQ-ENG-002: an include cycle does not hang or raise."""
    index = _index(
        main_py="""
            from fastapi import APIRouter
            a = APIRouter(prefix="/a")
            b = APIRouter(prefix="/b")
            a.include_router(b)
            b.include_router(a)

            @a.get("/x")
            def x(): ...
        """
    )
    assert [r.full_path for r in index.routes]  # indexed, no exception


def test_non_literal_prefix_is_a_diagnostic() -> None:
    """REQ-ENG-002: a prefix that is not a literal is reported, not raised."""
    index = _index(
        main_py="""
            import os
            from fastapi import APIRouter
            router = APIRouter(prefix=os.environ["PREFIX"])

            @router.get("/x")
            def x(): ...
        """
    )
    assert [r.full_path for r in index.routes] == ["/x"]
    assert len(index.diagnostics) == 1
    assert "main.py:4" in index.diagnostics[0]


def test_unknown_receiver_decorator_is_not_a_route() -> None:
    """REQ-ENG-004: only decorators on resolved FastAPI/APIRouter objects are routes."""
    index = _index(
        main_py="""
            from functools import lru_cache
            cache = make_cache()

            @cache.get("/not-a-route")
            def f(): ...
        """
    )
    assert index.routes == ()


def test_index_is_deterministic_and_order_independent() -> None:
    """REQ-ENG-001: the same files in any order give an identical index."""
    files = _files(app__main_py=INCLUDE_ROUTER_MAIN, app__routers__users_py=INCLUDE_ROUTER_USERS)
    assert index_routes(files) == index_routes(list(reversed(files)))
