"""App-level facts: CORS configuration, routers and prefixes, Mongo collections (REQ-ENG-006).

All values are recovered statically by a bounded evaluator over literals, constants (module-level
across imports, or assigned earlier in the same function; a function parameter is unknown),
`settings.X` class defaults (direct instances, `get_settings()` factories and `Field(default=)`),
`os.environ.get(K, default)` / `os.getenv(K, default)` (the default is the value), `.split(sep)`
and list comprehensions over an evaluable list. Anything else is not a literal. Results are
memoised per value node and capped in item count, string length and total steps, so adversarial
source cannot make the evaluator slow.

CORS values follow contracts-v2 (ADR-017): `allow_origins` is None when it cannot be evaluated
and `()` when not given; `origins_from_env` is True when the origins came from an env default.
"""

import ast
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass

from drydock_engine.indexer.modules import ModRef, Module, Project, SymRef, last_name, unparse
from drydock_engine.indexer.routers import RouterDef, keyword
from drydock_engine.types import CorsConfig

_MAX_DEPTH = 12
_MAX_ITEMS = 256
_MAX_LEN = 4096
_MAX_COLLECTION_LEN = 120
_MAX_STEPS = 20_000  # per fact

_ENV_GETTERS = frozenset({"os.getenv", "os.environ.get"})
_ENV_GETTERS_TEXT = frozenset({"os.getenv", "os.environ.get", "environ.get", "getenv"})
_MONGO_CLIENTS = frozenset({"MongoClient", "AsyncIOMotorClient", "AsyncMongoClient", "MotorClient"})
_CLIENT_DB_METHODS = frozenset({"get_database", "get_default_database"})
# Names that conventionally hold a Mongo database; matched as a bare name or attribute tail.
_DB_NAMES = frozenset({"db", "database", "mongodb", "mongo_db", "mdb"})
# Attributes and methods of a pymongo/motor Database, which are never collection names.
_DATABASE_ATTRS = frozenset(
    {
        "aggregate",
        "client",
        "codec_options",
        "command",
        "create_collection",
        "cursor_command",
        "delegate",
        "dereference",
        "drop_collection",
        "get_collection",
        "get_io_loop",
        "list_collection_names",
        "list_collections",
        "name",
        "read_concern",
        "read_preference",
        "validate_collection",
        "watch",
        "with_options",
        "write_concern",
    }
)
_CLIENT_ATTRS = frozenset(
    {
        "address",
        "admin",
        "close",
        "delegate",
        "drop_database",
        "get_database",
        "get_default_database",
        "get_io_loop",
        "list_database_names",
        "list_databases",
        "server_info",
        "start_session",
        "watch",
    }
)
_COLLECTION_METHODS = frozenset(
    {
        "aggregate",
        "bulk_write",
        "count_documents",
        "create_index",
        "create_indexes",
        "delete_many",
        "delete_one",
        "distinct",
        "drop",
        "estimated_document_count",
        "find",
        "find_one",
        "find_one_and_delete",
        "find_one_and_replace",
        "find_one_and_update",
        "insert_many",
        "insert_one",
        "replace_one",
        "update_many",
        "update_one",
        "watch",
    }
)
_GET_COLLECTION = frozenset({"get_collection", "create_collection"})
_IN_MEMORY_FACTORIES = frozenset({"dict", "defaultdict", "OrderedDict", "list", "set", "Counter"})
_IN_MEMORY_TYPES = _IN_MEMORY_FACTORIES | {"Dict", "List", "Set", "Mapping", "MutableMapping"}
_STR_METHODS = {"strip": str.strip, "lower": str.lower, "upper": str.upper}

Function = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True, slots=True)
class AppFacts:
    cors: tuple[CorsConfig, ...] = ()
    routers: tuple[tuple[str, str], ...] = ()
    collections: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class _At:
    """Where an expression is evaluated: module, enclosing function (None at module level) and
    line (local assignments after it are not visible)."""

    module: Module
    function: Function | None
    line: int


class _Budget(Exception):
    """Raised when one fact's step budget is spent; caught per CORS call and per collection
    name, and the budget is reset for the next fact."""


# A name's assignments in one function scope: sorted lines and values. A None value marks an
# assignment the evaluator cannot follow (tuple unpacking, loop or `with` targets, `+=`).
_Assignments = tuple[list[int], list[ast.expr | None]]


def _line_owners(module: Module) -> list[Function | None]:
    """For each line number, the innermost function containing it (None at module level)."""
    functions: list[Function] = sorted(
        (
            node
            for node in ast.walk(module.tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ),
        key=lambda f: f.lineno,
    )
    last = max((f.end_lineno or f.lineno for f in functions), default=0)
    owners: list[Function | None] = [None] * (last + 2)
    for function in functions:  # outer first, so inner functions overwrite their span
        for number in range(function.lineno, (function.end_lineno or function.lineno) + 1):
            owners[number] = function
    return owners


class _Evaluator:
    def __init__(self, project: Project) -> None:
        self.project = project
        self.steps = 0
        self._line_owner: dict[str, list[Function | None]] = {}
        self._locals: dict[int, dict[str, _Assignments]] = {}
        self._params: dict[int, dict[str, ast.arg]] = {}
        # Per value node: (result, whether an env default contributed to it).
        self._str_cache: dict[int, tuple[str | None, bool]] = {}
        self._list_cache: dict[int, tuple[tuple[str, ...] | None, bool]] = {}
        # Set when an env-var default is used while evaluating; read by `_cors`.
        self.used_env = False

    # --- scopes ---------------------------------------------------------------------------

    def new_fact(self) -> None:
        """Each fact (CORS call, collection name) gets its own step budget."""
        self.steps = 0

    def _step(self) -> None:
        self.steps += 1
        if self.steps > _MAX_STEPS:
            raise _Budget

    def at(self, module: Module, line: int) -> _At:
        return _At(module, self.enclosing(module, line), line)

    def enclosing(self, module: Module, line: int) -> Function | None:
        """Innermost function containing `line`, from a per-module line map built once."""
        owners = self._line_owner.get(module.name)
        if owners is None:
            owners = self._line_owner[module.name] = _line_owners(module)
        return owners[line] if 0 <= line < len(owners) else None

    def _scope_locals(self, function: Function) -> dict[str, _Assignments]:
        cached = self._locals.get(id(function))
        if cached is not None:
            return cached
        pairs: dict[str, list[tuple[int, ast.expr | None]]] = {}

        def unknown(target: ast.expr, line: int) -> None:
            """Mark the names a target rebinds. `db[k] = v` and `obj.x = v` rebind nothing."""
            if isinstance(target, ast.Name):
                pairs.setdefault(target.id, []).append((line, None))
            elif isinstance(target, (ast.Tuple, ast.List)):
                for element in target.elts:
                    unknown(element, line)
            elif isinstance(target, ast.Starred):
                unknown(target.value, line)

        pending: list[ast.AST] = list(function.body)
        while pending:
            node = pending.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue  # nested scopes are not visible
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        pairs.setdefault(target.id, []).append((node.lineno, node.value))
                    else:
                        unknown(target, node.lineno)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                if node.value is not None:
                    pairs.setdefault(node.target.id, []).append((node.lineno, node.value))
            elif isinstance(node, ast.AugAssign):
                unknown(node.target, node.lineno)
            elif isinstance(node, (ast.For, ast.AsyncFor)):
                unknown(node.target, node.lineno)
            elif isinstance(node, ast.withitem) and node.optional_vars is not None:
                unknown(node.optional_vars, node.optional_vars.lineno)
            pending.extend(ast.iter_child_nodes(node))
        found: dict[str, _Assignments] = {}
        for name, items in pairs.items():
            items.sort(key=lambda item: item[0])
            found[name] = ([line for line, _ in items], [value for _, value in items])
        self._locals[id(function)] = found
        return found

    def _scope_params(self, function: Function) -> dict[str, ast.arg]:
        cached = self._params.get(id(function))
        if cached is None:
            args = function.args
            every = [*args.posonlyargs, *args.args, *args.kwonlyargs]
            every += [a for a in (args.vararg, args.kwarg) if a is not None]
            cached = {a.arg: a for a in every}
            self._params[id(function)] = cached
        return cached

    def local(self, at: _At, name: str) -> tuple[bool, ast.arg | ast.expr | None]:
        """(found, binding) for `name` in the enclosing function: its parameter, or its latest
        assignment at or before `at.line` (None when that assignment cannot be followed)."""
        if at.function is None:
            return False, None
        param = self._scope_params(at.function).get(name)
        if param is not None:
            return True, param
        assigned = self._scope_locals(at.function).get(name)
        if assigned is None:
            return False, None
        lines, values = assigned
        index = bisect_right(lines, at.line) - 1
        if index < 0:
            return False, None
        return True, values[index]

    # --- name resolution --------------------------------------------------------------------

    def value_of(self, at: _At, expr: ast.expr) -> tuple[_At, ast.expr] | None:
        """The expression a name or `obj.attr` stands for, with where to evaluate it."""
        if isinstance(expr, ast.Name):
            found_local, binding = self.local(at, expr.id)
            if found_local:
                if binding is None or isinstance(binding, ast.arg):
                    return None  # a parameter or an untraceable assignment: unknown
                return _At(at.module, at.function, binding.lineno), binding
        if not isinstance(expr, (ast.Name, ast.Attribute)):
            return None
        found = self.project.assigned_value(at.module, expr)
        if found is not None:
            owner, value = found
            return _At(owner, None, value.lineno), value
        if isinstance(expr, ast.Attribute):
            return self._class_default(at, expr)
        return None

    def _class_of(
        self, module: Module, ref: SymRef, depth: int = 0
    ) -> tuple[Module, ast.ClassDef] | None:
        """The class an object name stands for: the class itself, `X = Cls()`, or
        `X = factory()` where the factory returns `Cls()`."""
        if depth > 3:
            return None
        owner = self.project.module(ref)
        cls = owner.classes.get(ref.name)
        if cls is not None:
            return owner, cls
        value = owner.assigns.get(ref.name)
        if not isinstance(value, ast.Call):
            return None
        target = self.project.resolve(owner, value.func)
        if not isinstance(target, SymRef):
            return None
        target_module = self.project.module(target)
        if target.name in target_module.classes:
            return target_module, target_module.classes[target.name]
        for node in target_module.tree.body:
            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == target.name
            ):
                for stmt in ast.walk(node):
                    if isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Call):
                        inner = self.project.resolve(target_module, stmt.value.func)
                        if isinstance(inner, SymRef):
                            inner_module = self.project.module(inner)
                            if inner.name in inner_module.classes:
                                return inner_module, inner_module.classes[inner.name]
        return None

    def _class_default(self, at: _At, expr: ast.Attribute) -> tuple[_At, ast.expr] | None:
        ref = self.project.resolve(at.module, expr.value)
        if not isinstance(ref, SymRef):
            return None
        found = self._class_of(at.module, ref)
        if found is None:
            return None
        cls_module, cls = found
        for stmt in cls.body:
            value: ast.expr | None = None
            if (
                isinstance(stmt, ast.AnnAssign)
                and isinstance(stmt.target, ast.Name)
                and stmt.target.id == expr.attr
            ):
                value = stmt.value
            elif isinstance(stmt, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == expr.attr for t in stmt.targets
            ):
                value = stmt.value
            if value is None:
                continue
            if isinstance(value, ast.Call) and last_name(value.func) == "Field":
                value = value.args[0] if value.args else keyword(value, "default")
                if value is None:
                    return None
            return _At(cls_module, None, value.lineno), value
        return None

    def _is_env_getter(self, at: _At, func: ast.expr) -> bool:
        ref = self.project.resolve(at.module, func)
        if isinstance(ref, ModRef) and ref.dotted in _ENV_GETTERS:
            return True
        return ref is None and unparse(func) in _ENV_GETTERS_TEXT

    # --- evaluation ---------------------------------------------------------------------------

    def string(self, at: _At, expr: ast.expr | None, depth: int = 0) -> str | None:
        self._step()
        if expr is None or depth > _MAX_DEPTH:
            return None
        result: str | None = None
        if isinstance(expr, ast.Constant):
            result = expr.value if isinstance(expr.value, str) else None
        elif isinstance(expr, ast.JoinedStr):
            parts: list[str] = []
            total = 0
            for value in expr.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    piece: str | None = value.value
                elif (
                    isinstance(value, ast.FormattedValue)
                    and value.format_spec is None
                    and value.conversion == -1
                ):
                    piece = self.string(at, value.value, depth + 1)
                else:
                    piece = None
                if piece is None:
                    return None
                parts.append(piece)
                total += len(piece)
                if total > _MAX_LEN:
                    return None
            result = "".join(parts)
        elif isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
            left = self.string(at, expr.left, depth + 1)
            right = self.string(at, expr.right, depth + 1) if left is not None else None
            result = None if left is None or right is None else left + right
        elif isinstance(expr, ast.Call):
            result = self._string_call(at, expr, depth)
        elif isinstance(expr, (ast.Name, ast.Attribute)):
            found = self.value_of(at, expr)
            if found is not None:
                where, value = found
                key = id(value)
                if key not in self._str_cache:
                    self._str_cache[key] = (None, False)  # cycle guard
                    outer, self.used_env = self.used_env, False
                    self._str_cache[key] = (self.string(where, value, depth + 1), self.used_env)
                    self.used_env = outer
                result, from_env = self._str_cache[key]
                self.used_env |= from_env and result is not None
        if result is not None and len(result) > _MAX_LEN:
            return None
        return result

    def _string_call(self, at: _At, call: ast.Call, depth: int) -> str | None:
        if self._is_env_getter(at, call.func):
            default = call.args[1] if len(call.args) >= 2 else keyword(call, "default")
            value = self.string(at, default, depth + 1)
            if value is not None:
                self.used_env = True
            return value
        if (
            isinstance(call.func, ast.Attribute)
            and call.func.attr in _STR_METHODS
            and not call.args
        ):
            inner = self.string(at, call.func.value, depth + 1)
            return None if inner is None else _STR_METHODS[call.func.attr](inner)
        return None

    def strings(self, at: _At, expr: ast.expr | None, depth: int = 0) -> tuple[str, ...] | None:
        """A list of strings; a single string counts as a one-item list (Starlette tests
        `"*" in allow_origins`, which a bare "*" string also satisfies)."""
        self._step()
        if expr is None or depth > _MAX_DEPTH:
            return None
        if isinstance(expr, (ast.List, ast.Tuple, ast.Set)):
            items: list[str] = []
            for element in expr.elts:
                if isinstance(element, ast.Starred):
                    inner = self.strings(at, element.value, depth + 1)
                    if inner is None:
                        return None
                    items += inner
                else:
                    value = self.string(at, element, depth + 1)
                    if value is None:
                        return None
                    items.append(value)
                if len(items) > _MAX_ITEMS:
                    return None
            return tuple(items)
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
            left = self.strings(at, expr.left, depth + 1)
            right = self.strings(at, expr.right, depth + 1) if left is not None else None
            if left is None or right is None or len(left) + len(right) > _MAX_ITEMS:
                return None
            return left + right
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "split"
        ):
            text = self.string(at, expr.func.value, depth + 1)
            if text is None:
                return None
            separator = self.string(at, expr.args[0], depth + 1) if expr.args else None
            parts = [p.strip() for p in (text.split(separator) if separator else text.split())]
            parts = [p for p in parts if p]
            return tuple(parts) if len(parts) <= _MAX_ITEMS else None
        if isinstance(expr, ast.ListComp) and len(expr.generators) == 1:
            # `[o.strip() for o in X.split(",")]`: element transforms are assumed cosmetic.
            # A filter (`if o != "*"`) changes the items, so the result is unknown.
            if expr.generators[0].ifs:
                return None
            return self.strings(at, expr.generators[0].iter, depth + 1)
        if isinstance(expr, (ast.Name, ast.Attribute)):
            found = self.value_of(at, expr)
            if found is None:
                return None
            where, value = found
            key = id(value)
            if key not in self._list_cache:
                self._list_cache[key] = (None, False)  # cycle guard
                outer, self.used_env = self.used_env, False
                self._list_cache[key] = (self.strings(where, value, depth + 1), self.used_env)
                self.used_env = outer
            cached, from_env = self._list_cache[key]
            self.used_env |= from_env and cached is not None
            return cached
        single = self.string(at, expr, depth + 1)
        return None if single is None else (single,)

    def boolean(self, at: _At, expr: ast.expr | None, depth: int = 0) -> bool | None:
        self._step()
        if expr is None or depth > _MAX_DEPTH:
            return None
        if isinstance(expr, ast.Constant) and isinstance(expr.value, bool):
            return expr.value
        if isinstance(expr, (ast.Name, ast.Attribute)):
            found = self.value_of(at, expr)
            if found is not None:
                return self.boolean(found[0], found[1], depth + 1)
        return None


# --- CORS ---------------------------------------------------------------------------------------


def _cors_calls(module: Module) -> list[ast.Call]:
    """`CORSMiddleware(app, ...)`, `x.add_middleware(CORSMiddleware, ...)` and
    `Middleware(CORSMiddleware, ...)`."""
    calls: list[ast.Call] = []
    for node in ast.walk(module.tree):
        if not isinstance(node, ast.Call):
            continue
        func_name = last_name(node.func)
        first = node.args[0] if node.args else None
        if func_name == "CORSMiddleware" or (
            func_name in {"add_middleware", "Middleware"}
            and first is not None
            and last_name(first) == "CORSMiddleware"
        ):
            calls.append(node)
    return sorted(calls, key=lambda c: (c.lineno, c.col_offset))


# `CORSMiddleware(app, allow_origins, allow_methods, allow_headers, allow_credentials,
# allow_origin_regex, ...)`. `add_middleware(CORSMiddleware, *args)` and
# `Middleware(CORSMiddleware, *args)` forward `args` after `app`, so positions line up.
_CORS_POSITIONS = {"allow_origins": 1, "allow_credentials": 4, "allow_origin_regex": 5}


def _cors_argument(call: ast.Call, name: str) -> ast.expr | None:
    found = keyword(call, name)
    if found is not None:
        return found
    position = _CORS_POSITIONS[name]
    if len(call.args) > position and not any(
        isinstance(arg, ast.Starred) for arg in call.args[: position + 1]
    ):
        return call.args[position]
    return None


def _cors(evaluator: _Evaluator) -> list[CorsConfig]:
    configs: list[CorsConfig] = []
    for module in evaluator.project.modules:
        for call in _cors_calls(module):
            evaluator.new_fact()
            at = evaluator.at(module, call.lineno)
            # With `**options` or `*args`, an omitted value may still be set: unknown.
            spread = any(kw.arg is None for kw in call.keywords) or any(
                isinstance(arg, ast.Starred) for arg in call.args
            )
            origins_expr = _cors_argument(call, "allow_origins")
            regex_expr = _cors_argument(call, "allow_origin_regex")
            credentials_expr = _cors_argument(call, "allow_credentials")
            origins: tuple[str, ...] | None
            origins_from_env = False
            try:
                if origins_expr is not None:
                    evaluator.used_env = False
                    origins = evaluator.strings(at, origins_expr)
                    origins_from_env = evaluator.used_env and origins is not None
                else:
                    origins = None if spread else ()  # () is Starlette's default
                regex = evaluator.string(at, regex_expr) if regex_expr is not None else None
                if credentials_expr is not None:
                    credentials = evaluator.boolean(at, credentials_expr)
                else:
                    credentials = None if spread else False  # Starlette's default
            except _Budget:
                origins, regex, credentials, origins_from_env = None, None, None, False
            configs.append(
                CorsConfig(
                    file=module.path,
                    lineno=call.lineno,
                    allow_origins=origins,
                    allow_origin_regex=regex,
                    allow_credentials=credentials,
                    origins_from_env=origins_from_env,
                )
            )
    return configs


# --- collections --------------------------------------------------------------------------------


class _Collections:
    """Mongo collection names referenced through a database object."""

    def __init__(self, evaluator: _Evaluator) -> None:
        self.evaluator = evaluator
        self.project = evaluator.project
        self.names: set[str] = set()

    def _is_client(self, module: Module, expr: ast.expr, depth: int = 0) -> bool:
        if depth > _MAX_DEPTH:
            return False
        if isinstance(expr, ast.Call):
            return last_name(expr.func) in _MONGO_CLIENTS
        if isinstance(expr, (ast.Name, ast.Attribute)):
            found = self.project.assigned_value(module, expr)
            if found is not None:
                return self._is_client(found[0], found[1], depth + 1)
        return False

    @staticmethod
    def _is_in_memory(value: ast.expr) -> bool:
        if isinstance(
            value,
            (
                ast.Dict,
                ast.List,
                ast.Set,
                ast.Tuple,
                ast.Constant,
                ast.DictComp,
                ast.ListComp,
                ast.SetComp,
            ),
        ):
            return True
        return isinstance(value, ast.Call) and last_name(value.func) in _IN_MEMORY_FACTORIES

    def db_strength(
        self, module: Module, expr: ast.expr, depth: int = 0, at: _At | None = None
    ) -> str | None:
        """'strong' for a database proven to come from a Mongo client, 'weak' for one known
        only by its conventional name, None otherwise. With `at`, a function-local name is
        judged by its local assignment or parameter annotation first."""
        if depth > _MAX_DEPTH:
            return None
        if isinstance(expr, ast.Name) and at is not None:
            found_local, binding = self.evaluator.local(at, expr.id)
            if found_local:
                if isinstance(binding, ast.arg):
                    annotation = binding.annotation
                    base = annotation.value if isinstance(annotation, ast.Subscript) else annotation
                    type_name = last_name(base) if base is not None else None
                    if type_name in _IN_MEMORY_TYPES:
                        return None  # `db: dict`
                    if type_name is not None and type_name.endswith("Database"):
                        return "strong"  # `db: AsyncIOMotorDatabase`
                elif binding is not None:
                    if self._is_in_memory(binding):
                        return None  # `db = {}` inside a function
                    if self.db_strength(module, binding, depth + 1) == "strong":
                        return "strong"
                return "weak" if expr.id in _DB_NAMES else None
        if isinstance(expr, ast.Subscript) and self._is_client(module, expr.value):
            return "strong"
        if isinstance(expr, ast.Attribute) and self._is_client(module, expr.value):
            return "strong" if expr.attr not in _CLIENT_ATTRS else None
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr in _CLIENT_DB_METHODS
            and self._is_client(module, expr.func.value)
        ):
            return "strong"
        if isinstance(expr, (ast.Name, ast.Attribute)):
            found = self.project.assigned_value(module, expr)
            if found is not None:
                if self.db_strength(found[0], found[1], depth + 1) == "strong":
                    return "strong"
                if self._is_in_memory(found[1]):
                    return None  # `db = {}`: an in-memory stand-in, not Mongo
            name = expr.id if isinstance(expr, ast.Name) else expr.attr
            if name in _DB_NAMES:
                return "weak"
        return None

    def _name(self, module: Module, expr: ast.expr) -> None:
        self.evaluator.new_fact()
        try:
            value = self.evaluator.string(self.evaluator.at(module, expr.lineno), expr)
        except _Budget:
            return
        self._add(value)

    def visit(self, module: Module) -> None:
        parents: dict[ast.AST, ast.AST] = {}
        for node in ast.walk(module.tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node
        for node in ast.walk(module.tree):
            if not isinstance(node, (ast.Subscript, ast.Call, ast.Attribute)):
                continue
            at = self.evaluator.at(module, node.lineno)
            if isinstance(node, ast.Subscript):
                if self.db_strength(module, node.value, at=at) is not None:
                    self._name(module, node.slice)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if (
                    node.func.attr in _GET_COLLECTION
                    and node.args
                    and self.db_strength(module, node.func.value, at=at) is not None
                ):
                    self._name(module, node.args[0])
            elif isinstance(node, ast.Attribute) and node.attr not in _DATABASE_ATTRS:
                strength = self.db_strength(module, node.value, at=at)
                if strength == "strong" or (
                    strength == "weak" and self._called_collection_method(node, parents)
                ):
                    self._add(node.attr)

    @staticmethod
    def _called_collection_method(node: ast.Attribute, parents: dict[ast.AST, ast.AST]) -> bool:
        """`db.users.find_one(...)`: the attribute is the receiver of a collection method."""
        parent = parents.get(node)
        if not (isinstance(parent, ast.Attribute) and parent.attr in _COLLECTION_METHODS):
            return False
        return isinstance(parents.get(parent), ast.Call)

    def _add(self, name: str | None) -> None:
        if name and len(name) <= _MAX_COLLECTION_LEN and not name.startswith("_"):
            self.names.add(name)


def collect_app_facts(project: Project, routers: Sequence[RouterDef]) -> AppFacts:
    """CORS configurations, `APIRouter`s with their own prefixes, and collection names."""
    evaluator = _Evaluator(project)
    cors = _cors(evaluator)
    router_list = tuple(
        (r.var, r.prefix)
        for r in sorted(routers, key=lambda r: (r.file, r.lineno, r.var))
        if r.kind == "router"
    )
    collections = _Collections(evaluator)
    for module in project.modules:
        collections.visit(module)
    return AppFacts(
        cors=tuple(cors),
        routers=router_list,
        collections=tuple(sorted(collections.names)),
    )
