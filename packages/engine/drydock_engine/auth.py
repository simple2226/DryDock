"""Auth dependency detection (REQ-ENG-007, REQ-ENG-008).

A dependency authenticates a request when its name is a known auth name (the defaults plus
`config.auth_dependencies`) or when its code has token logic: a call to `jwt.decode` (PyJWT,
`jose.jwt`, any `*.jwt.decode`), or use of `OAuth2PasswordBearer` / `HTTPBearer`. Token logic is
followed through `Depends(...)` / `Security(...)` sub-dependencies, so the FastAPI tutorial
shape `get_current_active_user -> get_current_user -> jwt.decode` counts.

Decoding and schemes are tracked separately. Either makes a dependency auth, but a scheme only
extracts the bearer header without verifying it. So a name match is `high` confidence only when
something decodes the token; a name match with no decode (scheme or not) is auth with `low`
confidence (REQ-ENG-008), because the name can be fooled.

Dependencies are resolved from the handler's file, then (when that finds no decode) from every
same-named top-level definition, because router-level dependencies are written elsewhere and a
local name can shadow the real one. Call-shaped dependencies (`Depends(JWTBearer())`,
`Depends(require_role("admin"))`) are followed to the class or factory they call.

`index_routes` has no `Config`, so it leaves `auth_detected=False`; `detect_auth` fills in
`auth_detected` and `auth_confidence` for every route. Pure: static `ast` analysis of the given
files through the indexer's name resolution; nothing is imported or executed.
"""

import ast
import dataclasses
from collections.abc import Iterable, Sequence
from typing import Final, Literal

from drydock_engine.indexer.modules import (
    ModRef,
    Module,
    Project,
    SymRef,
    last_name,
    parse_modules,
)
from drydock_engine.types import Config, Route, RouteIndex, SourceFile

DEFAULT_AUTH_DEPENDENCIES: Final = (
    "get_current_user",
    "get_current_active_user",
    "require_user",
    "require_admin",
    "verify_token",
    "current_user",
)
TOKEN_SCHEMES: Final = frozenset({"OAuth2PasswordBearer", "HTTPBearer"})
DEPENDENCY_MARKERS: Final = frozenset({"Depends", "Security"})
_MAX_NODES: Final = 500

AuthConfidence = Literal["high", "low"]
# What a dependency can resolve to: a def, a class, or a module-level value / expression.
_Target = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | ast.expr
_Ref = tuple[Module, _Target]
# (decodes a token, uses a bearer scheme, sub-dependency targets to follow)
_Analysis = tuple[bool, bool, list[_Ref]]
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


@dataclasses.dataclass(frozen=True, slots=True)
class AuthDecision:
    is_auth: bool
    confidence: AuthConfidence
    by_name: bool  # its name (as written or as defined) is a default or configured auth name
    decodes: bool  # calls jwt.decode, directly or through a sub-dependency
    uses_scheme: bool  # uses OAuth2PasswordBearer / HTTPBearer (extracts, does not verify)


def auth_dependency_names(config: Config) -> frozenset[str]:
    """Defaults plus `config.auth_dependencies`, compared on the last dotted segment."""
    return frozenset(
        _last_segment(n) for n in (*DEFAULT_AUTH_DEPENDENCIES, *config.auth_dependencies)
    )


def detect_auth(index: RouteIndex, files: Sequence[SourceFile], config: Config) -> RouteIndex:
    """Return `index` with `auth_detected` and `auth_confidence` set on every route."""
    detector = AuthDetector(files, config)
    routes = tuple(
        dataclasses.replace(route, auth_detected=detected, auth_confidence=confidence)
        for route in index.routes
        for detected, confidence in [detector.route_auth(route)]
    )
    return dataclasses.replace(index, routes=routes)


class AuthDetector:
    """Classifies dependencies against the scanned sources and a config."""

    def __init__(self, files: Sequence[SourceFile], config: Config) -> None:
        modules, _ = parse_modules(files)
        self._project = Project(modules)
        self._by_path = {m.path: m for m in modules}
        self._names = auth_dependency_names(config)
        self._functions: dict[str, dict[str, ast.FunctionDef | ast.AsyncFunctionDef]] = {
            m.name: {
                node.name: node
                for node in m.tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
            for m in modules
        }
        # Context for a dependency seen from a file that was not parsed: resolves nothing, so
        # only the written text (scheme names, `jwt.decode`) is used.
        self._detached = Module("<dependency>", "<dependency>", False, ast.Module([], []))
        self._analysis: dict[tuple[int, str], _Analysis] = {}  # nodes are kept alive
        self._parsed: dict[str, ast.expr | None] = {}
        self._decisions: dict[tuple[str, str | None], AuthDecision] = {}

    def route_auth(self, route: Route) -> tuple[bool, AuthConfidence]:
        """Auth if any dependency is; `high` if any auth dependency is high confidence."""
        decisions = [self.classify(dep, route.handler.file) for dep in route.dependencies]
        auth = [d for d in decisions if d.is_auth]
        if not auth:
            return False, "high"
        return True, "high" if any(d.confidence == "high" for d in auth) else "low"

    def classify(self, dependency: str, from_file: str | None = None) -> AuthDecision:
        """Classify a dependency as written in `Depends(...)`, seen from `from_file`.

        Auth if the name matches (REQ-ENG-007), or if it decodes a token or uses a bearer
        scheme. Confidence is `low` when the name matched but nothing decodes a token: a scheme
        only extracts the header, so it does not vouch for a matching name (REQ-ENG-008).
        """
        key = (dependency, from_file)
        cached = self._decisions.get(key)
        if cached is not None:
            return cached
        decision = self._classify_uncached(dependency, from_file)
        self._decisions[key] = decision
        return decision

    def _classify_uncached(self, dependency: str, from_file: str | None) -> AuthDecision:
        by_name = _last_segment(dependency) in self._names
        # Parsed once per text and kept alive: the analysis cache is keyed by node id, and a
        # freed temporary's id can be reused by the next parse.
        if dependency not in self._parsed:
            self._parsed[dependency] = _parse_expr(dependency)
        expr = self._parsed[dependency]
        if expr is None:
            return _decide(by_name, False, False)
        module = self._by_path.get(from_file) if from_file else None
        context = module or self._detached
        resolved = self._resolve(context, expr)
        by_name = by_name or any(
            isinstance(t, _DEFS) and t.name in self._names for _, t in resolved
        )
        # The expression itself first (inline `Depends(HTTPBearer())`), then what it names.
        decodes, scheme = self._reach([(context, expr)])
        # Router-level dependencies are written in another module than the handler, and an
        # unrelated local can shadow the real one: try every same-named top-level definition,
        # but only when the handler's file resolves nothing or resolves something that is not
        # auth at all. A local name match keeps its own verdict, so a fake local
        # `get_current_user` stays low (REQ-ENG-008) whatever else the repository defines.
        if not decodes and (not resolved or not (by_name or scheme)):
            fb_decodes, fb_scheme = self._reach(self._fallback(expr))
            decodes, scheme = fb_decodes, scheme or fb_scheme
        return _decide(by_name, decodes, scheme)

    # --- resolution ---------------------------------------------------------------------------

    def _fallback(self, expr: ast.expr) -> list[_Ref]:
        name = last_name(expr.func if isinstance(expr, ast.Call) else expr)
        if name is None:
            return []
        return [
            (m, target)
            for m in self._project.modules
            if (target := self._definition(m, name)) is not None
        ]

    def _resolve(self, module: Module, expr: ast.expr) -> list[_Ref]:
        """The scanned definition a Name / Attribute / call's callee refers to, if any."""
        if isinstance(expr, ast.Call):
            expr = expr.func
        if not isinstance(expr, (ast.Name, ast.Attribute)):
            return []
        ref = self._project.resolve(module, expr)
        if not isinstance(ref, SymRef) or ref.module not in self._project.by_name:
            return []
        owner = self._project.module(ref)
        target = self._definition(owner, ref.name)
        return [(owner, target)] if target is not None else []

    def _definition(self, module: Module, name: str) -> _Target | None:
        return (
            self._functions.get(module.name, {}).get(name)
            or module.classes.get(name)
            or module.assigns.get(name)
        )

    # --- token logic --------------------------------------------------------------------------

    def _reach(self, start: list[_Ref]) -> tuple[bool, bool]:
        """(decodes, uses_scheme) over everything reachable from `start`.

        Iterative graph walk with a visited set: linear in the dependency graph, exact on
        cycles, and capped at `_MAX_NODES` so a hostile repository cannot stall a scan.
        """
        stack = list(start)
        seen: set[tuple[int, str]] = set()
        scheme = False
        while stack:
            owner, node = stack.pop()
            key = (id(node), owner.name)
            if key in seen:
                continue
            seen.add(key)
            if len(seen) > _MAX_NODES:
                break
            decodes, uses_scheme, children = self._analyse(owner, node)
            if decodes:
                return True, scheme or uses_scheme
            scheme = scheme or uses_scheme
            stack.extend(children)
        return False, scheme

    def _analyse(self, module: Module, target: _Target) -> _Analysis:
        # Keyed by node and module: a parsed dependency text resolves differently in each file
        # that uses it, so one file's answer must never be reused for another.
        key = (id(target), module.name)
        cached = self._analysis.get(key)
        if cached is None:
            cached = self._analyse_uncached(module, target)
            self._analysis[key] = cached
        return cached

    def _analyse_uncached(self, module: Module, target: _Target) -> _Analysis:
        scheme = False
        children: list[_Ref] = []
        if isinstance(target, ast.ClassDef):
            for base in target.bases:
                scheme = scheme or last_name(base) in TOKEN_SCHEMES
                children.extend(self._resolve(module, base))  # `AdminBearer(JWTBearer)`
        elif isinstance(target, (ast.Name, ast.Attribute, ast.Call)):
            # An alias (`auth = whoami`), an instance (`bearer = JWTBearer()`) or a factory
            # call (`require_role("admin")`): follow the definition it names.
            children.extend(self._resolve(module, target))
        for node in ast.walk(target):
            if not isinstance(node, ast.Call):
                continue
            if self._is_jwt_decode(module, node.func):
                return True, scheme, []
            if last_name(node.func) in TOKEN_SCHEMES:
                scheme = True
            if last_name(node.func) in DEPENDENCY_MARKERS:
                for dependency in _dependency_args(node):
                    children.extend(self._resolve(module, dependency))
        return False, scheme, children

    def _is_jwt_decode(self, module: Module, func: ast.expr) -> bool:
        """`jwt.decode`, `jose.jwt.decode`, aliased `pyjwt.decode`, `decode` from jwt, and a
        repository's own `jwt` module's `decode` wrapper."""
        if isinstance(func, ast.Attribute) and func.attr == "decode":
            if last_name(func.value) == "jwt":
                return True
        if not isinstance(func, (ast.Name, ast.Attribute)):
            return False
        ref = self._project.resolve(module, func)
        if isinstance(ref, ModRef):
            return ref.dotted == "jwt.decode" or ref.dotted.endswith(".jwt.decode")
        if isinstance(ref, SymRef):
            return ref.name == "decode" and (ref.module == "jwt" or ref.module.endswith(".jwt"))
        return False


def _decide(by_name: bool, decodes: bool, scheme: bool) -> AuthDecision:
    if not (by_name or decodes or scheme):
        return AuthDecision(False, "high", False, False, False)
    confidence: AuthConfidence = "low" if by_name and not decodes else "high"
    return AuthDecision(True, confidence, by_name, decodes, scheme)


def _dependency_args(call: ast.Call) -> Iterable[ast.expr]:
    """The callable in `Depends(x)`, `Security(x, scopes=...)`, `Depends(dependency=x)`."""
    if call.args:
        yield call.args[0]
    for keyword in call.keywords:
        if keyword.arg == "dependency":
            yield keyword.value


def _parse_expr(text: str) -> ast.expr | None:
    try:
        return ast.parse(text, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return None


def _last_segment(name: str) -> str:
    return name.split("(", 1)[0].rsplit(".", 1)[-1].strip()
