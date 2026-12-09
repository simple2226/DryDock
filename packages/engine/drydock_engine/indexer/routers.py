"""Find `FastAPI()`/`APIRouter()` objects and the `include_router` graph (REQ-ENG-004, -005)."""

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

from drydock_engine.indexer.modules import (
    Module,
    Project,
    SymRef,
    diagnostic,
    last_name,
    unparse,
)
from drydock_engine.indexer.params import DEPENDENCY_MARKERS, dependency_name

RouterKey = tuple[str, str]  # (module name, variable name)

_CONSTRUCTORS: dict[str, Literal["app", "router"]] = {"FastAPI": "app", "APIRouter": "router"}
_MAX_DEPTH = 10


@dataclass(frozen=True, slots=True)
class RouterDef:
    file: str
    module: str
    var: str
    kind: Literal["app", "router"]
    prefix: str
    dependencies: tuple[str, ...]
    lineno: int

    @property
    def key(self) -> RouterKey:
        return (self.module, self.var)


@dataclass(frozen=True, slots=True)
class IncludeEdge:
    """`parent.include_router(child, prefix=..., dependencies=...)`.

    `parent` is None when the receiver is not a router the indexer can resolve (for example an
    app passed in as a function argument); the include's own prefix and dependencies still apply.
    """

    parent: RouterKey | None
    child: RouterKey
    prefix: str
    dependencies: tuple[str, ...]


def keyword(call: ast.Call, name: str) -> ast.expr | None:
    for kw in call.keywords:
        if kw.arg == name:
            return kw.value
    return None


def argument(call: ast.Call, position: int, name: str) -> ast.expr | None:
    if len(call.args) > position and not isinstance(call.args[position], ast.Starred):
        return call.args[position]
    return keyword(call, name)


def dependency_list(
    project: Project, module: Module, expr: ast.expr | None, depth: int = 0
) -> list[str]:
    """Names from `dependencies=[Depends(a), Security(b)]`, following list constants."""
    if expr is None or depth > _MAX_DEPTH:
        return []
    if isinstance(expr, (ast.Name, ast.Attribute)):
        found = project.assigned_value(module, expr)
        if found is None:
            return []
        owner, value = found
        return dependency_list(project, owner, value, depth + 1)
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
        return dependency_list(project, module, expr.left, depth + 1) + dependency_list(
            project, module, expr.right, depth + 1
        )
    if not isinstance(expr, (ast.List, ast.Tuple, ast.Set)):
        return []
    names: list[str] = []
    for element in expr.elts:
        if isinstance(element, ast.Starred):
            names += dependency_list(project, module, element.value, depth + 1)
        elif isinstance(element, ast.Call) and last_name(element.func) in DEPENDENCY_MARKERS:
            name = dependency_name(element)
            if name is not None:
                names.append(name)
        elif isinstance(element, (ast.Name, ast.Attribute)):
            # A module-level `auth = Depends(get_user)` used as `dependencies=[auth]`.
            found = project.assigned_value(module, element)
            if found is not None and isinstance(found[1], ast.Call):
                name = dependency_name(found[1])
                if name is not None and last_name(found[1].func) in DEPENDENCY_MARKERS:
                    names.append(name)
                    continue
            names.append(unparse(element))
        else:
            names.append(unparse(element))
    return names


def _assignments(module: Module) -> Iterator[tuple[str, ast.Call, int]]:
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    yield target.id, node.value, node.lineno
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and isinstance(node.value, ast.Call)
        ):
            yield node.target.id, node.value, node.lineno


def discover_routers(project: Project, diagnostics: list[str]) -> dict[RouterKey, RouterDef]:
    routers: dict[RouterKey, RouterDef] = {}
    for module in project.modules:
        for var, call, lineno in sorted(_assignments(module), key=lambda item: item[2]):
            kind = _CONSTRUCTORS.get(last_name(call.func) or "")
            if kind is None or (module.name, var) in routers:
                continue
            prefix = ""
            prefix_expr = keyword(call, "prefix") if kind == "router" else None
            if prefix_expr is not None:
                value = project.literal_str(module, prefix_expr)
                if value is None:
                    diagnostics.append(
                        diagnostic(
                            module.path,
                            lineno,
                            f"router prefix {unparse(prefix_expr)} is not a literal; treated as ''",
                        )
                    )
                prefix = value or ""
            deps = dependency_list(project, module, keyword(call, "dependencies"))
            routers[(module.name, var)] = RouterDef(
                file=module.path,
                module=module.name,
                var=var,
                kind=kind,
                prefix=prefix,
                dependencies=tuple(deps),
                lineno=lineno,
            )
    return routers


def router_key(
    project: Project, module: Module, expr: ast.expr, routers: dict[RouterKey, RouterDef]
) -> RouterKey | None:
    ref = project.resolve(module, expr)
    if isinstance(ref, SymRef) and (ref.module, ref.name) in routers:
        return (ref.module, ref.name)
    return None


def discover_includes(
    project: Project, routers: dict[RouterKey, RouterDef], diagnostics: list[str]
) -> list[IncludeEdge]:
    edges: list[IncludeEdge] = []
    for module in project.modules:
        calls = [
            node
            for node in ast.walk(module.tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "include_router"
        ]
        for call in sorted(calls, key=lambda c: (c.lineno, c.col_offset)):
            assert isinstance(call.func, ast.Attribute)
            child_expr = argument(call, 0, "router")
            if child_expr is None:
                continue
            child = router_key(project, module, child_expr, routers)
            if child is None:
                diagnostics.append(
                    diagnostic(
                        module.path,
                        call.lineno,
                        f"include_router({unparse(child_expr)}) does not resolve to a router",
                    )
                )
                continue
            parent = router_key(project, module, call.func.value, routers)
            prefix_expr = keyword(call, "prefix")
            prefix = project.literal_str(module, prefix_expr) if prefix_expr is not None else ""
            if prefix is None:
                diagnostics.append(
                    diagnostic(
                        module.path,
                        call.lineno,
                        f"include prefix {unparse(prefix_expr or call)} is not a literal; "
                        "treated as ''",
                    )
                )
                prefix = ""
            deps = dependency_list(project, module, keyword(call, "dependencies"))
            edges.append(IncludeEdge(parent, child, prefix, tuple(deps)))
    return edges
