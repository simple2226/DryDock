"""Auth dependency detection (T012). Covers REQ-ENG-007, REQ-ENG-008.

Fixtures are small FastAPI sources run through the real indexer, then `detect_auth`.
"""

from __future__ import annotations

from textwrap import dedent

import pytest
from drydock_engine.auth import (
    DEFAULT_AUTH_DEPENDENCIES,
    TOKEN_SCHEMES,
    AuthDetector,
    auth_dependency_names,
    detect_auth,
)
from drydock_engine.config.layer1 import validate_layer1
from drydock_engine.indexer import index_routes
from drydock_engine.types import Config, Route, SourceFile


def _config(*auth_dependencies: str) -> Config:
    return Config(
        rules={},
        auth_dependencies=auth_dependencies,
        owner_fields=(),
        public_routes=(),
        sensitive_collections=(),
        sensitive_fields=(),
    )


def _routes(config: Config | None = None, /, **files: str) -> dict[str, Route]:
    sources = [
        SourceFile(name.replace("__", "/").replace("_py", ".py"), dedent(text))
        for name, text in files.items()
    ]
    index = detect_auth(index_routes(sources), sources, config or _config())
    return {route.full_path: route for route in index.routes}


def _route(config: Config | None = None, /, **files: str) -> Route:
    (route,) = _routes(config, **files).values()
    return route


JWT_DEPS = """
    import jwt
    from fastapi import Depends, HTTPException
    from fastapi.security import OAuth2PasswordBearer

    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
    SECRET = "x"

    async def {name}(token: str = Depends(oauth2_scheme)):
        try:
            payload = jwt.decode(token, SECRET, algorithms=["HS256"])
        except jwt.PyJWTError:
            raise HTTPException(status_code=401)
        return payload["sub"]
"""

NAME_ONLY_DEP = """
    from fastapi import Header

    async def {name}(x_user: str = Header(default="anonymous")):
        return x_user
"""

ROUTE_USING = """
    from fastapi import APIRouter, Depends
    from app.deps import {name}

    router = APIRouter()

    @router.get("/items")
    async def list_items(user=Depends({name})):
        return []
"""

NO_DEP_ROUTE = """
    from fastapi import APIRouter

    router = APIRouter()

    @router.get("/health")
    async def health():
        return {"ok": True}
"""


# --- REQ-ENG-007: defaults and configured names ----------------------------------------------


def test_default_names_match_the_spec() -> None:
    """REQ-ENG-007: the six default auth dependency names."""
    assert DEFAULT_AUTH_DEPENDENCIES == (
        "get_current_user",
        "get_current_active_user",
        "require_user",
        "require_admin",
        "verify_token",
        "current_user",
    )


@pytest.mark.parametrize("name", DEFAULT_AUTH_DEPENDENCIES)
def test_each_default_name_is_auth_with_high_confidence_when_it_decodes(name: str) -> None:
    """REQ-ENG-007: each default name is detected as auth; with token logic, confidence high."""
    route = _route(
        app__deps_py=JWT_DEPS.format(name=name), app__items_py=ROUTE_USING.format(name=name)
    )
    assert route.auth_detected is True
    assert route.auth_confidence == "high"


@pytest.mark.parametrize("name", DEFAULT_AUTH_DEPENDENCIES)
def test_each_default_name_is_auth_even_without_token_logic(name: str) -> None:
    """REQ-ENG-007, REQ-ENG-008: a default name alone is auth, but with confidence low."""
    route = _route(
        app__deps_py=NAME_ONLY_DEP.format(name=name), app__items_py=ROUTE_USING.format(name=name)
    )
    assert route.auth_detected is True
    assert route.auth_confidence == "low"


def test_configured_names_are_added_to_the_defaults() -> None:
    """REQ-ENG-007, REQ-DSL-001: names from config.auth_dependencies are added to defaults."""
    names = auth_dependency_names(_config("check_session", "deps.require_staff"))
    assert set(DEFAULT_AUTH_DEPENDENCIES) <= names
    assert {"check_session", "require_staff"} <= names


def test_configured_name_makes_an_unknown_dependency_auth() -> None:
    """REQ-ENG-007, REQ-DSL-001: a dependency named in config.auth_dependencies is auth."""
    files = {
        "app__deps_py": NAME_ONLY_DEP.format(name="check_session"),
        "app__items_py": ROUTE_USING.format(name="check_session"),
    }
    assert _route(**files).auth_detected is False
    route = _route(_config("check_session"), **files)
    assert route.auth_detected is True
    assert route.auth_confidence == "low"  # name only: REQ-ENG-008


def test_dotted_configured_name_matches_on_its_last_segment() -> None:
    """REQ-ENG-007, REQ-DSL-001: a dotted config entry matches on its last segment."""
    route = _route(
        _config("deps.check_session"),
        app__deps_py=NAME_ONLY_DEP.format(name="check_session"),
        app__items_py=ROUTE_USING.format(name="check_session"),
    )
    assert route.auth_detected is True


def test_unrelated_dependency_is_not_auth() -> None:
    """REQ-ENG-007: a dependency with neither a known name nor token logic is not auth."""
    route = _route(
        app__deps_py=NAME_ONLY_DEP.format(name="get_db"),
        app__items_py=ROUTE_USING.format(name="get_db"),
    )
    assert route.auth_detected is False


def test_route_without_dependencies_is_not_auth() -> None:
    """REQ-ENG-007: a route with no dependencies has no auth."""
    assert _route(app__main_py=NO_DEP_ROUTE).auth_detected is False


# --- REQ-ENG-007: body-based detection --------------------------------------------------------


@pytest.mark.parametrize(
    "imports_and_call",
    [
        ("import jwt", "jwt.decode(token, 'k', algorithms=['HS256'])"),
        ("from jose import jwt", "jwt.decode(token, 'k', algorithms=['HS256'])"),
        ("from jwt import decode", "decode(token, 'k', algorithms=['HS256'])"),
        ("import jwt as pyjwt", "pyjwt.decode(token, 'k', algorithms=['HS256'])"),
    ],
)
def test_jwt_decode_in_body_is_auth_under_an_unknown_name(
    imports_and_call: tuple[str, str],
) -> None:
    """REQ-ENG-007: a dependency whose body calls jwt.decode is auth even under an unknown name."""
    imports, call = imports_and_call
    deps = f"""
        {imports}
        from fastapi import Header

        async def whoami(token: str = Header()):
            return {call}
    """
    route = _route(app__deps_py=deps, app__items_py=ROUTE_USING.format(name="whoami"))
    assert route.auth_detected is True
    assert route.auth_confidence == "high"


@pytest.mark.parametrize("scheme", sorted(TOKEN_SCHEMES))
def test_bearer_scheme_dependency_is_auth(scheme: str) -> None:
    """REQ-ENG-007: a dependency using OAuth2PasswordBearer or HTTPBearer is auth."""
    args = 'tokenUrl="token"' if scheme == "OAuth2PasswordBearer" else ""
    deps = f"""
        from fastapi import Depends
        from fastapi.security import {scheme}

        bearer = {scheme}({args})

        async def lookup_caller(creds=Depends(bearer)):
            return creds
    """
    route = _route(app__deps_py=deps, app__items_py=ROUTE_USING.format(name="lookup_caller"))
    assert route.auth_detected is True
    assert route.auth_confidence == "high"


def test_scheme_used_directly_as_route_dependency_is_auth() -> None:
    """REQ-ENG-007: `token: str = Depends(oauth2_scheme)` on the handler itself is auth."""
    main = """
        from fastapi import APIRouter, Depends
        from fastapi.security import OAuth2PasswordBearer

        oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
        router = APIRouter()

        @router.get("/me")
        async def me(token: str = Depends(oauth2_scheme)):
            return token
    """
    route = _route(app__main_py=main)
    assert route.auth_detected is True
    assert route.auth_confidence == "high"


def test_class_dependency_subclassing_http_bearer_is_auth() -> None:
    """REQ-ENG-007: `Depends(JWTBearer())` where JWTBearer subclasses HTTPBearer is auth."""
    main = """
        from fastapi import APIRouter, Depends
        from fastapi.security import HTTPBearer

        class JWTBearer(HTTPBearer):
            async def __call__(self, request):
                return await super().__call__(request)

        router = APIRouter()

        @router.get("/secure", dependencies=[Depends(JWTBearer())])
        async def secure():
            return {}
    """
    route = _route(app__main_py=main)
    assert route.auth_detected is True
    assert route.auth_confidence == "high"


def test_token_logic_in_a_sub_dependency_counts() -> None:
    """REQ-ENG-007, REQ-ENG-008: get_current_active_user -> get_current_user -> jwt.decode is
    high confidence; the token logic lives one dependency down (the FastAPI tutorial shape)."""
    deps = dedent(JWT_DEPS.format(name="get_current_user")) + dedent(
        """
        async def get_current_active_user(user=Depends(get_current_user)):
            if user.disabled:
                raise HTTPException(status_code=400)
            return user
        """
    )
    route = _route(
        app__deps_py=deps, app__items_py=ROUTE_USING.format(name="get_current_active_user")
    )
    assert route.auth_detected is True
    assert route.auth_confidence == "high"


def test_inherited_router_dependency_is_resolved_in_its_own_module() -> None:
    """REQ-ENG-007: auth inherited via include_router(dependencies=) is detected."""
    main = """
        from fastapi import Depends, FastAPI
        from app.deps import whoami
        from app.items import router

        app = FastAPI()
        app.include_router(router, prefix="/api", dependencies=[Depends(whoami)])
    """
    items = """
        from fastapi import APIRouter

        router = APIRouter()

        @router.get("/items")
        async def list_items():
            return []
    """
    deps = """
        import jwt
        from fastapi import Header

        async def whoami(token: str = Header()):
            return jwt.decode(token, "k", algorithms=["HS256"])
    """
    route = _route(app__main_py=main, app__items_py=items, app__deps_py=deps)
    assert route.full_path == "/api/items"
    assert route.auth_detected is True
    assert route.auth_confidence == "high"


# --- REQ-ENG-008: confidence ------------------------------------------------------------------


def test_name_only_match_has_low_confidence() -> None:
    """REQ-ENG-008: a name match whose body does not decode a token is auth with confidence low."""
    route = _route(
        app__deps_py=NAME_ONLY_DEP.format(name="get_current_user"),
        app__items_py=ROUTE_USING.format(name="get_current_user"),
    )
    assert (route.auth_detected, route.auth_confidence) == (True, "low")


def test_name_match_with_unresolvable_body_has_low_confidence() -> None:
    """REQ-ENG-008: a default name imported from an unscanned package is auth, confidence low."""
    main = """
        from fastapi import APIRouter, Depends
        from fastapi_users_shim import current_user

        router = APIRouter()

        @router.get("/me")
        async def me(user=Depends(current_user)):
            return user
    """
    route = _route(app__main_py=main)
    assert (route.auth_detected, route.auth_confidence) == (True, "low")


def test_one_token_backed_dependency_makes_the_route_high() -> None:
    """REQ-ENG-008: confidence is low only when every auth dependency is name-only."""
    deps = dedent(JWT_DEPS.format(name="whoami")) + dedent(
        NAME_ONLY_DEP.format(name="require_user")
    )
    items = """
        from fastapi import APIRouter, Depends
        from app.deps import require_user, whoami

        router = APIRouter()

        @router.get("/items")
        async def list_items(a=Depends(require_user), b=Depends(whoami)):
            return []
    """
    route = _route(app__deps_py=deps, app__items_py=items)
    assert (route.auth_detected, route.auth_confidence) == (True, "high")


# --- classifier API and robustness ------------------------------------------------------------


def test_classify_reports_why() -> None:
    """REQ-ENG-007, REQ-ENG-008: the decision records name match and token logic separately."""
    sources = [SourceFile("app/deps.py", dedent(JWT_DEPS.format(name="whoami")))]
    detector = AuthDetector(sources, _config())
    decision = detector.classify("whoami", "app/deps.py")
    assert (decision.is_auth, decision.by_name, decision.decodes) == (True, False, True)
    assert decision.confidence == "high"
    unknown = detector.classify("nothing_here", "app/deps.py")
    assert unknown.is_auth is False


def test_recursive_dependencies_terminate() -> None:
    """REQ-ENG-007: mutually recursive Depends chains do not loop."""
    deps = """
        from fastapi import Depends

        async def a(x=Depends(lambda: None), y=Depends(b)):
            return y

        async def b(z=Depends(a)):
            return z
    """
    detector = AuthDetector([SourceFile("app/deps.py", dedent(deps))], _config())
    assert detector.classify("a", "app/deps.py").is_auth is False


def test_token_logic_reachable_through_a_cycle_is_found() -> None:
    """REQ-ENG-007: b -> a -> jwt.decode is token logic even though a also depends on b."""
    deps = """
        import jwt
        from fastapi import Depends

        async def a(y=Depends(b)):
            return jwt.decode(y, "k", algorithms=["HS256"])

        async def b(z=Depends(a)):
            return z
    """
    detector = AuthDetector([SourceFile("app/deps.py", dedent(deps))], _config())
    assert detector.classify("a", "app/deps.py").decodes is True
    assert detector.classify("b", "app/deps.py").decodes is True


def test_wide_dependency_fan_out_stays_fast() -> None:
    """REQ-ENG-007: a hostile all-to-all Depends graph is walked once per node, not per path."""
    count = 80
    params = ", ".join(f"p{j}=Depends(f{j})" for j in range(count))
    body = "\n".join(f"async def f{i}({params}):\n    return None\n" for i in range(count))
    source = "from fastapi import Depends\n\n" + body
    detector = AuthDetector([SourceFile("app/deps.py", source)], _config())
    assert detector.classify("f0", "app/deps.py").is_auth is False


def test_unparseable_files_are_ignored() -> None:
    """REQ-ENG-007: a syntax error in another file does not break detection."""
    route = _route(
        app__broken_py="def (:\n",
        app__deps_py=JWT_DEPS.format(name="whoami"),
        app__items_py=ROUTE_USING.format(name="whoami"),
    )
    assert route.auth_detected is True


def test_detect_auth_keeps_everything_else_unchanged() -> None:
    """REQ-ENG-007: detect_auth only sets auth_detected and auth_confidence."""
    sources = [
        SourceFile("app/deps.py", dedent(JWT_DEPS.format(name="whoami"))),
        SourceFile("app/items.py", dedent(ROUTE_USING.format(name="whoami"))),
    ]
    before = index_routes(sources)
    after = detect_auth(before, sources, _config())
    assert after.cors == before.cors and after.diagnostics == before.diagnostics
    (b,), (a,) = before.routes, after.routes
    assert (a.full_path, a.dependencies, a.handler) == (b.full_path, b.dependencies, b.handler)


# --- review regressions -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "dependency",
    ["Depends(HTTPBearer())", 'Depends(OAuth2PasswordBearer(tokenUrl="t"))'],
)
@pytest.mark.parametrize("where", ["decorator", "parameter"])
def test_inline_scheme_dependency_is_auth(dependency: str, where: str) -> None:
    """REQ-ENG-007: a scheme built inline in Depends(...) is auth."""
    if where == "decorator":
        handler = f'@router.get("/x", dependencies=[{dependency}])\nasync def x():\n    return 1\n'
    else:
        handler = f'@router.get("/x")\nasync def x(token: str = {dependency}):\n    return 1\n'
    main = (
        "from fastapi import APIRouter, Depends\n"
        "from fastapi.security import HTTPBearer, OAuth2PasswordBearer\n\n"
        "router = APIRouter()\n\n" + handler
    )
    route = _route(app__main_py=main)
    assert (route.auth_detected, route.auth_confidence) == (True, "high")


JWT_BEARER = """
    import jwt
    from fastapi.security import HTTPBearer

    class JWTBearer(HTTPBearer):
        async def __call__(self, request):
            creds = await super().__call__(request)
            return jwt.decode(creds.credentials, "k", algorithms=["HS256"])

    def require_role(role):
        async def checker(token: str):
            claims = jwt.decode(token, "k", algorithms=["HS256"])
            return claims["role"] == role
        return checker
"""

ITEMS = """
    from fastapi import APIRouter

    router = APIRouter()

    @router.get("/items")
    async def list_items():
        return []
"""


@pytest.mark.parametrize("dependency", ["JWTBearer()", 'require_role("admin")'])
def test_call_dependency_at_include_level_in_another_module(dependency: str) -> None:
    """REQ-ENG-007: `include_router(..., dependencies=[Depends(JWTBearer())])` or a factory call
    declared in main.py protects handlers in items.py."""
    main = f"""
        from fastapi import Depends, FastAPI
        from app.security import JWTBearer, require_role
        from app.items import router

        app = FastAPI()
        app.include_router(router, dependencies=[Depends({dependency})])
    """
    route = _route(app__main_py=main, app__items_py=ITEMS, app__security_py=JWT_BEARER)
    assert (route.auth_detected, route.auth_confidence) == (True, "high")


def test_call_dependency_on_apirouter_declared_in_another_module() -> None:
    """REQ-ENG-007: `APIRouter(dependencies=[Depends(JWTBearer())])` in api.py, used in items.py."""
    api = """
        from fastapi import APIRouter, Depends
        from app.security import JWTBearer

        api = APIRouter(prefix="/api", dependencies=[Depends(JWTBearer())])
    """
    items = """
        from app.api import api

        @api.get("/items")
        async def list_items():
            return []
    """
    route = _route(app__api_py=api, app__items_py=items, app__security_py=JWT_BEARER)
    assert route.full_path == "/api/items"
    assert (route.auth_detected, route.auth_confidence) == (True, "high")


def test_default_name_using_a_scheme_without_decoding_is_low() -> None:
    """REQ-ENG-008: a scheme extracts the header but does not verify it, so a matching name
    backed only by a scheme is auth with confidence low."""
    deps = """
        from fastapi import Depends
        from fastapi.security import OAuth2PasswordBearer

        oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

        async def get_current_user(token: str = Depends(oauth2_scheme)):
            return dict(id=1)
    """
    route = _route(app__deps_py=deps, app__items_py=ROUTE_USING.format(name="get_current_user"))
    assert (route.auth_detected, route.auth_confidence) == (True, "low")


def test_local_name_shadowing_the_real_dependency_still_finds_auth() -> None:
    """REQ-ENG-007: an unrelated `verify` in the handler file does not hide main.py's import."""
    main = """
        from fastapi import Depends, FastAPI
        from app.deps import verify
        from app.items import router

        app = FastAPI()
        app.include_router(router, dependencies=[Depends(verify)])
    """
    items = dedent(ITEMS) + "\n\ndef verify(x):\n    return x\n"
    deps = """
        import jwt

        async def verify(token: str):
            return jwt.decode(token, "k", algorithms=["HS256"])
    """
    route = _route(app__main_py=main, app__items_py=items, app__deps_py=deps)
    assert (route.auth_detected, route.auth_confidence) == (True, "high")


def test_multi_level_scheme_subclass_is_auth() -> None:
    """REQ-ENG-007: `AdminBearer(JWTBearer)` with `JWTBearer(HTTPBearer)` is auth."""
    main = """
        from fastapi import APIRouter, Depends
        from fastapi.security import HTTPBearer

        class JWTBearer(HTTPBearer):
            pass

        class AdminBearer(JWTBearer):
            pass

        router = APIRouter()

        @router.get("/admin", dependencies=[Depends(AdminBearer())])
        async def admin():
            return {}
    """
    assert _route(app__main_py=main).auth_detected is True


def test_module_level_alias_is_followed() -> None:
    """REQ-ENG-007: `auth = whoami` then `Depends(auth)` is auth when whoami decodes."""
    deps = dedent(JWT_DEPS.format(name="whoami")) + "\nauth = whoami\n"
    route = _route(app__deps_py=deps, app__items_py=ROUTE_USING.format(name="auth"))
    assert (route.auth_detected, route.auth_confidence) == (True, "high")


def test_import_alias_matches_on_the_defined_name() -> None:
    """REQ-ENG-007, REQ-ENG-008: `get_current_user as auth_user` matches by its real name."""
    items = """
        from fastapi import APIRouter, Depends
        from app.deps import get_current_user as auth_user

        router = APIRouter()

        @router.get("/items")
        async def list_items(user=Depends(auth_user)):
            return []
    """
    deps = NAME_ONLY_DEP.format(name="get_current_user")
    route = _route(app__deps_py=deps, app__items_py=items)
    assert (route.auth_detected, route.auth_confidence) == (True, "low")


def test_repo_local_jwt_module_decode_counts() -> None:
    """REQ-ENG-007: a repository's own `jwt.py` does not hide `jwt.decode(...)`."""
    local_jwt = """
        def decode(token, key, algorithms):
            return {}
    """
    deps = """
        import jwt
        from fastapi import Header

        async def whoami(token: str = Header()):
            return jwt.decode(token, "k", algorithms=["HS256"])
    """
    route = _route(
        app__jwt_py=local_jwt, app__deps_py=deps, app__items_py=ROUTE_USING.format(name="whoami")
    )
    assert (route.auth_detected, route.auth_confidence) == (True, "high")


def test_classify_is_cached_per_dependency_and_file() -> None:
    """REQ-ENG-007: repeated routes reuse one decision instead of re-walking the graph."""
    sources = [SourceFile("app/deps.py", dedent(JWT_DEPS.format(name="whoami")))]
    detector = AuthDetector(sources, _config())
    assert detector.classify("whoami", "app/deps.py") is detector.classify("whoami", "app/deps.py")


def test_config_from_layer1_policy_feeds_auth_names() -> None:
    """REQ-DSL-001, REQ-ENG-007: `auth_dependencies` validated by the Layer 1 loader is used."""
    policy = validate_layer1({"auth_dependencies": ["check_session"]})
    config = _config(*policy.get("auth_dependencies", ()))
    route = _route(
        config,
        app__deps_py=NAME_ONLY_DEP.format(name="check_session"),
        app__items_py=ROUTE_USING.format(name="check_session"),
    )
    assert (route.auth_detected, route.auth_confidence) == (True, "low")


def test_fake_local_auth_name_stays_low_despite_a_real_one_elsewhere() -> None:
    """REQ-ENG-008: a local `get_current_user` that does not decode is low confidence, even
    when another module defines a real, decoding `get_current_user`."""
    real = """
        import jwt

        def get_current_user(token: str):
            return jwt.decode(token, "k", algorithms=["HS256"])
    """
    admin = """
        from fastapi import APIRouter, Depends

        router = APIRouter()

        def get_current_user():
            return dict(id=1, role="admin")

        @router.get("/admin")
        async def admin(u=Depends(get_current_user)):
            return 1
    """
    route = _route(app__auth_py=real, app__admin_py=admin)
    assert (route.auth_detected, route.auth_confidence) == (True, "low")


def test_same_dependency_text_resolves_per_file() -> None:
    """REQ-ENG-007: `Depends(auth)` in a.py (real, decodes) must not make b.py's unrelated
    `auth` alias look authenticated."""
    real = """
        import jwt

        def whoami(token: str):
            return jwt.decode(token, "k", algorithms=["HS256"])
    """
    fake = """
        def nobody():
            return 1
    """
    a = """
        from fastapi import APIRouter, Depends
        from app.real import whoami as auth

        router = APIRouter()

        @router.get("/a")
        async def a(u=Depends(auth)):
            return 1
    """
    b = a.replace("app.real import whoami", "app.fake import nobody").replace('"/a"', '"/b"')
    routes = _routes(app__real_py=real, app__fake_py=fake, app__a_py=a, app__b_py=b)
    assert (routes["/a"].auth_detected, routes["/a"].auth_confidence) == (True, "high")
    assert routes["/b"].auth_detected is False
