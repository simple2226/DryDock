"""Build the `RouteIndex` from parsed modules (REQ-ENG-002 to REQ-ENG-005).

Full paths and dependencies follow FastAPI's own composition: `APIRouter.add_api_route`
prepends the router's prefix and dependencies, and `include_router(r, prefix=p,
dependencies=d)` re-adds each route of `r` to the parent as `p + route.path` with `d` before the
route's own dependencies. So for `app -> api -> users`, a route's path is
`include(api).prefix + api.prefix + include(users).prefix + users.prefix + path`, and its
dependencies are app, include(api), api, include(users), users, decorator, then parameter
dependencies, in that order and de-duplicated.

Known limits (REQ-ENG-025): routes registered dynamically (`add_api_route` in loops) are not
resolved, and `include_router` is treated as order-independent.
"""

import ast
import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from drydock_engine.indexer.app_facts import AppFacts, collect_app_facts
from drydock_engine.indexer.modules import (
    Module,
    Project,
    diagnostic,
    parse_modules,
    unparse,
)
from drydock_engine.indexer.params import analyse_handler
from drydock_engine.indexer.routers import (
    IncludeEdge,
    RouterDef,
    RouterKey,
    argument,
    dependency_list,
    discover_includes,
    discover_routers,
    keyword,
    router_key,
)
from drydock_engine.types import HandlerRef, HttpMethod, Route, RouteIndex, SourceFile

_METHOD_DECORATORS: dict[str, HttpMethod] = {
    "get": "GET",
    "post": "POST",
    "put": "PUT",
    "patch": "PATCH",
    "delete": "DELETE",
    "head": "HEAD",
    "options": "OPTIONS",
}
_HTTP_METHODS: frozenset[str] = frozenset(_METHOD_DECORATORS.values())
_PATH_PARAM = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)(?::[^}]*)?\}")
_MAX_CONTEXTS = 64
_MAX_NESTING = 32

Context = tuple[str, tuple[str, ...]]  # (outer prefix, outer dependencies)


@dataclass(frozen=True, slots=True)
class RouteDecl:
    module: Module
    function: ast.FunctionDef | ast.AsyncFunctionDef
    router: RouterKey
    methods: tuple[HttpMethod, ...]
    path: str
    dependencies: tuple[str, ...]
    kwargs: tuple[tuple[str, str], ...]


def path_params(path: str) -> tuple[str, ...]:
    """`{item_id}` and `{file_path:path}` placeholders, in order, without duplicates."""
    return tuple(dict.fromkeys(_PATH_PARAM.findall(path)))


def _methods(
    project: Project, module: Module, attr: str, call: ast.Call, diagnostics: list[str]
) -> tuple[HttpMethod, ...]:
    if attr != "api_route":
        return (_METHOD_DECORATORS[attr],)
    expr = keyword(call, "methods")
    if expr is None:
        return ("GET",)  # FastAPI's api_route default
    if not isinstance(expr, (ast.List, ast.Tuple, ast.Set)):
        diagnostics.append(
            diagnostic(module.path, call.lineno, f"methods={unparse(expr)} is not a literal list")
        )
        return ()
    methods: list[HttpMethod] = []
    for element in expr.elts:
        value = project.literal_str(module, element)
        if value is not None and value.upper() in _HTTP_METHODS:
            methods.append(cast(HttpMethod, value.upper()))
    return tuple(dict.fromkeys(methods))


def _declarations(
    project: Project, routers: dict[RouterKey, RouterDef], diagnostics: list[str]
) -> list[RouteDecl]:
    decls: list[RouteDecl] = []
    for module in project.modules:
        functions = [
            node
            for node in ast.walk(module.tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        for function in sorted(functions, key=lambda f: f.lineno):
            for decorator in function.decorator_list:
                if not (
                    isinstance(decorator, ast.Call)
                    and isinstance(decorator.func, ast.Attribute)
                    and (
                        decorator.func.attr in _METHOD_DECORATORS
                        or decorator.func.attr == "api_route"
                    )
                ):
                    continue
                key = router_key(project, module, decorator.func.value, routers)
                if key is None:
                    continue
                path_expr = argument(decorator, 0, "path")
                path = project.literal_str(module, path_expr)
                if path is None:
                    diagnostics.append(
                        diagnostic(
                            module.path,
                            decorator.lineno,
                            f"route path of {function.name} is not a literal; route skipped",
                        )
                    )
                    continue
                methods = _methods(project, module, decorator.func.attr, decorator, diagnostics)
                if not methods:
                    continue
                kwargs = tuple(
                    (kw.arg, unparse(kw.value)) for kw in decorator.keywords if kw.arg is not None
                )
                deps = dependency_list(project, module, keyword(decorator, "dependencies"))
                decls.append(RouteDecl(module, function, key, methods, path, tuple(deps), kwargs))
    return decls


class _Mounts:
    """Every (outer prefix, outer dependencies) a router is reachable under."""

    def __init__(self, routers: dict[RouterKey, RouterDef], edges: Sequence[IncludeEdge]) -> None:
        self.routers = routers
        self.parents: dict[RouterKey, list[IncludeEdge]] = defaultdict(list)
        for edge in edges:
            self.parents[edge.child].append(edge)
        self.memo: dict[RouterKey, list[Context]] = {}

    def contexts(
        self, key: RouterKey, visiting: frozenset[RouterKey] = frozenset()
    ) -> list[Context]:
        """Memoised per router and capped while built, so diamond-shaped include graphs stay
        linear. In a cycle the back edge is dropped; a chain deeper than `_MAX_NESTING` is
        cut there."""
        if key in self.memo:
            return self.memo[key]
        found: dict[Context, None] = {}
        for edge in self.parents.get(key, []):
            if edge.parent is None:
                parent_contexts: list[Context] = [("", ())]
                parent_prefix, parent_deps = "", ()
            elif edge.parent in visiting or edge.parent == key or len(visiting) >= _MAX_NESTING:
                continue
            else:
                parent_contexts = self.contexts(edge.parent, visiting | {key})
                parent = self.routers[edge.parent]
                parent_prefix, parent_deps = parent.prefix, parent.dependencies
            for outer_prefix, outer_deps in parent_contexts:
                if len(found) >= _MAX_CONTEXTS:
                    break
                context = (
                    outer_prefix + parent_prefix + edge.prefix,
                    outer_deps + parent_deps + edge.dependencies,
                )
                found.setdefault(context, None)
        # A router included nowhere (or only through a cycle) is indexed on its own.
        result = list(found) or [("", ())]
        self.memo[key] = result
        return result


def _build(project: Project, mounts: _Mounts, router: RouterDef, decl: RouteDecl) -> list[Route]:
    built: list[Route] = []
    for outer_prefix, outer_deps in mounts.contexts(decl.router):
        full_path = (outer_prefix + router.prefix + decl.path) or "/"
        params = path_params(full_path)
        handler = analyse_handler(project, decl.module, decl.function, frozenset(params))
        dependencies = tuple(
            dict.fromkeys(
                outer_deps + router.dependencies + decl.dependencies + handler.dependencies
            )
        )
        built.append(
            Route(
                methods=decl.methods,
                full_path=full_path,
                handler=HandlerRef(decl.module.path, decl.function.lineno, decl.function.name),
                dependencies=dependencies,
                path_params=params,
                body_params=handler.body_params,
                decorator_kwargs=dict(decl.kwargs),
                # Filled in by auth detection (T012), which needs the Config.
                auth_detected=False,
                auth_confidence="high",
            )
        )
    return built


def index_routes(files: Sequence[SourceFile]) -> RouteIndex:
    """Parse with ast and resolve every route; never raises on bad source (REQ-ENG-002)."""
    modules, diagnostics = parse_modules(files)
    project = Project(modules)
    routers: dict[RouterKey, RouterDef] = {}
    decls: list[RouteDecl] = []
    edges: list[IncludeEdge] = []
    try:
        routers = discover_routers(project, diagnostics)
        edges = discover_includes(project, routers, diagnostics)
        decls = _declarations(project, routers, diagnostics)
    except RecursionError:
        diagnostics.append(diagnostic("<index>", 0, "router discovery too deeply nested; partial"))
    mounts = _Mounts(routers, edges)

    routes: dict[tuple[object, ...], Route] = {}
    for decl in decls:
        try:
            for route in _build(project, mounts, routers[decl.router], decl):
                key = (route.handler.file, route.handler.lineno, route.full_path, route.methods)
                routes.setdefault(key, route)
        except RecursionError:
            diagnostics.append(
                diagnostic(
                    decl.module.path,
                    decl.function.lineno,
                    f"route {decl.function.name} too deeply nested to analyse; skipped",
                )
            )

    try:
        facts = collect_app_facts(project, list(routers.values()))
    except RecursionError:
        diagnostics.append(diagnostic("<index>", 0, "app facts too deeply nested; omitted"))
        facts = AppFacts()
    ordered = sorted(
        routes.values(),
        key=lambda r: (r.handler.file, r.handler.lineno, r.full_path, r.methods),
    )
    return RouteIndex(
        routes=tuple(ordered),
        cors=facts.cors,
        routers=facts.routers,
        collections=facts.collections,
        diagnostics=tuple(diagnostics),
    )
