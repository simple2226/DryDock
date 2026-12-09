"""Classify a handler's parameters the way FastAPI does (REQ-ENG-003, REQ-ENG-004).

A parameter is a dependency when its default is `Depends()`/`Security()` or its annotation is
`Annotated[..., Depends(...)]` (directly or through a module-level alias). Otherwise a path
parameter is skipped, an explicit `Body()`/`Form()`/`File()` is a body parameter, and an
unmarked parameter is a body parameter when its type is not a scalar (FastAPI's
`field_annotation_is_scalar` rule: models, dicts, lists and unknown classes are body).
"""

import ast
from dataclasses import dataclass

from drydock_engine.indexer.modules import Module, Project, SymRef, last_name, unparse
from drydock_engine.types import BodyParam

DEPENDENCY_MARKERS = frozenset({"Depends", "Security"})
BODY_MARKERS = frozenset({"Body", "Form", "File"})
NON_BODY_MARKERS = frozenset({"Query", "Path", "Header", "Cookie"})
SCALAR_TYPES = frozenset(
    {
        "str",
        "int",
        "float",
        "bool",
        "bytes",
        "complex",
        "UUID",
        "UUID1",
        "UUID3",
        "UUID4",
        "UUID5",
        "datetime",
        "date",
        "time",
        "timedelta",
        "Decimal",
        "EmailStr",
        "HttpUrl",
        "AnyUrl",
        "Any",
        "object",
        "Literal",
        "PositiveInt",
        "NegativeInt",
        "NonNegativeInt",
        "conint",
        "constr",
        "SecretStr",
    }
)
# Injected by FastAPI itself: neither body nor dependency.
SPECIAL_TYPES = frozenset(
    {
        "Request",
        "Response",
        "WebSocket",
        "HTTPConnection",
        "BackgroundTasks",
        "SecurityScopes",
    }
)
ENUM_BASES = frozenset({"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag"})
_MAX_ALIAS_DEPTH = 5


@dataclass(frozen=True, slots=True)
class HandlerParams:
    dependencies: tuple[str, ...]
    body_params: tuple[BodyParam, ...]


def dependency_name(call: ast.Call) -> str | None:
    """`get_user` for `Depends(get_user)`, `Security(get_user, scopes=[...])`,
    `Depends(dependency=get_user)`; None for a bare `Depends()`."""
    if call.args:
        return unparse(call.args[0])
    for keyword in call.keywords:
        if keyword.arg == "dependency":
            return unparse(keyword.value)
    return None


def marker_of(
    node: ast.expr | None, project: Project | None = None, module: Module | None = None
) -> tuple[str, ast.Call] | None:
    """The FastAPI marker (`Depends`, `Body`, `Query`, ...) a default or metadata item is.

    With a project and module, a `Name`/`Attribute` bound at module level to a marker call
    (`auth = Depends(get_current_user)`, then `user=auth`) resolves to that call.
    """
    if isinstance(node, (ast.Name, ast.Attribute)) and project is not None and module is not None:
        found = project.assigned_value(module, node)
        node = found[1] if found is not None else None
    if isinstance(node, ast.Call):
        name = last_name(node.func)
        if name in DEPENDENCY_MARKERS | BODY_MARKERS | NON_BODY_MARKERS:
            return name, node
    return None


def _expand_alias(
    project: Project, module: Module, annotation: ast.expr
) -> tuple[Module, ast.expr]:
    """Follow `CurrentUser = Annotated[User, Depends(...)]` aliases, across modules."""
    current_module, current = module, annotation
    for _ in range(_MAX_ALIAS_DEPTH):
        if not isinstance(current, (ast.Name, ast.Attribute)):
            break
        found = project.assigned_value(current_module, current)
        if found is None:
            break
        owner, value = found
        if not (isinstance(value, ast.Subscript) and last_name(value.value) == "Annotated"):
            break
        current_module, current = owner, value
    return current_module, current


def _split_annotated(annotation: ast.expr) -> tuple[ast.expr, list[ast.expr]]:
    """`Annotated[T, m1, m2]` -> (T, [m1, m2]); anything else -> (annotation, [])."""
    if isinstance(annotation, ast.Subscript) and last_name(annotation.value) == "Annotated":
        inner = annotation.slice
        if isinstance(inner, ast.Tuple) and inner.elts:
            return inner.elts[0], list(inner.elts[1:])
        return inner, []
    return annotation, []


def _strip_optional(annotation: ast.expr) -> list[ast.expr]:
    """The non-None members of `Optional[T]`, `Union[A, B]` and `A | B`.

    Iterative, so a parseable `int | int | ...` of any length cannot exhaust the stack.
    """
    members: list[ast.expr] = []
    pending: list[ast.expr] = [annotation]
    string_budget = 3  # string annotations re-parsed at most this many times
    while pending:
        node = pending.pop()
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            pending += [node.right, node.left]
        elif isinstance(node, ast.Subscript) and last_name(node.value) == "Optional":
            pending.append(node.slice)
        elif isinstance(node, ast.Subscript) and last_name(node.value) == "Union":
            elts = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
            pending += reversed(elts)
        elif isinstance(node, ast.Constant) and node.value is None:
            continue
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and string_budget:
            string_budget -= 1
            try:
                pending.append(ast.parse(node.value, mode="eval").body)
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                members.append(node)
        else:
            members.append(node)
    return members


def _is_enum(project: Project, module: Module, annotation: ast.expr) -> bool:
    ref = project.resolve(module, annotation)
    if not isinstance(ref, SymRef):
        return False
    cls = project.module(ref).classes.get(ref.name)
    return cls is not None and any(last_name(base) in ENUM_BASES for base in cls.bases)


def _kind(project: Project, module: Module, annotation: ast.expr | None) -> str:
    """'special', 'scalar' or 'body' for an unmarked parameter's type."""
    if annotation is None:
        return "scalar"  # untyped is Any, which FastAPI reads as a query parameter
    members = _strip_optional(annotation)
    if not members:
        return "scalar"
    kinds: set[str] = set()
    for member in members:
        if isinstance(member, ast.Subscript):
            base = member.value
        elif isinstance(member, ast.Call):
            base = member.func  # `constr(max_length=3)`, `conint(gt=0)`
        else:
            base = member
        name = last_name(base)
        if name in SPECIAL_TYPES:
            kinds.add("special")
        elif isinstance(member, ast.Constant) and member.value is Ellipsis:
            kinds.add("scalar")
        elif name in SCALAR_TYPES or (
            isinstance(member, (ast.Name, ast.Attribute)) and _is_enum(project, module, member)
        ):
            kinds.add("scalar")
        else:
            kinds.add("body")
    if "body" in kinds:
        return "body"
    if "special" in kinds:
        return "special"
    return "scalar"


def analyse_handler(
    project: Project,
    module: Module,
    function: ast.FunctionDef | ast.AsyncFunctionDef,
    path_params: frozenset[str],
) -> HandlerParams:
    args = function.args
    positional = [*args.posonlyargs, *args.args]
    defaults: list[ast.expr | None] = [None] * (len(positional) - len(args.defaults))
    defaults += list(args.defaults)
    pairs: list[tuple[ast.arg, ast.expr | None]] = list(zip(positional, defaults, strict=True))
    pairs += list(zip(args.kwonlyargs, args.kw_defaults, strict=True))

    dependencies: list[str] = []
    body: list[BodyParam] = []
    for arg, default in pairs:
        annotation = arg.annotation
        alias_module, expanded = (
            _expand_alias(project, module, annotation) if annotation is not None else (module, None)
        )
        base_type, metadata = _split_annotated(expanded) if expanded is not None else (None, [])

        marker = marker_of(default, project, module)
        if marker is None:
            for item in metadata:
                marker = marker_of(item, project, alias_module)
                if marker is not None:
                    break

        if marker is not None and marker[0] in DEPENDENCY_MARKERS:
            name = dependency_name(marker[1])
            if name is None and base_type is not None:
                name = unparse(base_type)  # class dependency: `svc: Service = Depends()`
            if name is not None:
                dependencies.append(name)
            continue
        if arg.arg in path_params:
            continue
        if marker is not None and marker[0] in NON_BODY_MARKERS:
            continue
        text = unparse(annotation) if annotation is not None else None
        if marker is not None and marker[0] in BODY_MARKERS:
            body.append(BodyParam(arg.arg, text))
            continue
        if _kind(project, alias_module, base_type) == "body":
            body.append(BodyParam(arg.arg, text))
    return HandlerParams(tuple(dependencies), tuple(body))
