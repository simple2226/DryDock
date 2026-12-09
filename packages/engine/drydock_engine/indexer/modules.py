"""Parse source files and resolve names across modules (REQ-ENG-002).

Pure: works only on the `SourceFile` texts it is given (REQ-ENG-001). Name resolution is
best-effort and static: it follows imports, re-exports and star imports between the scanned
files, and never imports or executes anything.
"""

import ast
from collections.abc import Sequence
from dataclasses import dataclass, field

from drydock_engine.types import SourceFile

_MAX_DEPTH = 20


@dataclass(frozen=True, slots=True)
class Binding:
    """A name bound by an import. `symbol` is None when the name binds a module."""

    module: str
    symbol: str | None


@dataclass(slots=True)
class Module:
    path: str
    name: str
    is_package: bool
    tree: ast.Module
    bindings: dict[str, Binding] = field(default_factory=dict)
    star_imports: list[str] = field(default_factory=list)
    # Module-level `name = value`, `name: T = value` and `type name = value`.
    assigns: dict[str, ast.expr] = field(default_factory=dict)
    classes: dict[str, ast.ClassDef] = field(default_factory=dict)
    # Names bound by a module-level statement (assignment, def, class, type alias).
    toplevel: set[str] = field(default_factory=set)
    # Every name assigned or defined anywhere in the file (function scopes included).
    defined: set[str] = field(default_factory=set)


@dataclass(frozen=True, slots=True)
class ModRef:
    """A (possibly external) module, by dotted name as written in an import."""

    dotted: str
    importer: str


@dataclass(frozen=True, slots=True)
class SymRef:
    """A name defined in a scanned module."""

    module: str
    name: str


def diagnostic(path: str, line: int, message: str) -> str:
    return f"info: {path}:{line}: {message}"


def unparse(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except (RecursionError, ValueError):
        return "<unparseable>"


def last_name(node: ast.AST) -> str | None:
    """`Depends` for `Depends`, `fastapi.Depends` and `params.Depends`."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def module_name(path: str) -> tuple[str, bool]:
    parts = [p for p in path.removesuffix(".py").split("/") if p]
    is_package = bool(parts) and parts[-1] == "__init__"
    if is_package:
        parts = parts[:-1]
    return ".".join(parts), is_package


def parse_modules(files: Sequence[SourceFile]) -> tuple[list[Module], list[str]]:
    """Parse every `.py` file. A file that fails to parse gives one diagnostic, no module."""
    modules: list[Module] = []
    diagnostics: list[str] = []
    for source in sorted(files, key=lambda f: f.path):
        if not source.path.endswith(".py"):
            continue
        try:
            tree = ast.parse(source.text.removeprefix("﻿"), filename=source.path)
        except SyntaxError as exc:
            diagnostics.append(
                diagnostic(source.path, exc.lineno or 0, f"not indexed: syntax error: {exc.msg}")
            )
            continue
        except (ValueError, RecursionError, MemoryError, OverflowError) as exc:
            diagnostics.append(
                diagnostic(source.path, 0, f"not indexed: {type(exc).__name__}: {exc}")
            )
            continue
        name, is_package = module_name(source.path)
        module = Module(path=source.path, name=name, is_package=is_package, tree=tree)
        _collect_facts(module)
        modules.append(module)
    return modules, diagnostics


def _absolute(module: Module, target: str | None, level: int) -> str | None:
    if level == 0:
        return target
    package = module.name.split(".") if module.is_package else module.name.split(".")[:-1]
    package = [p for p in package if p]
    up = level - 1
    if up > len(package):
        return None
    base = package[: len(package) - up]
    if target:
        base = [*base, target]
    return ".".join(base)


def _collect_facts(module: Module) -> None:
    for node in module.tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name):
                module.assigns.setdefault(target.id, node.value)
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.value is not None
        ):
            module.assigns.setdefault(node.target.id, node.value)
        elif isinstance(node, ast.TypeAlias) and isinstance(node.name, ast.Name):
            module.assigns.setdefault(node.name.id, node.value)
        elif isinstance(node, ast.ClassDef):
            module.classes.setdefault(node.name, node)
        if isinstance(node, ast.Assign):
            for target in node.targets:
                module.toplevel.update(
                    sub.id for sub in ast.walk(target) if isinstance(sub, ast.Name)
                )
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
            module.toplevel.add(node.target.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            module.toplevel.add(node.name)
        elif isinstance(node, ast.TypeAlias) and isinstance(node.name, ast.Name):
            module.toplevel.add(node.name.id)

    for node in ast.walk(module.tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    module.bindings.setdefault(alias.asname, Binding(alias.name, None))
                else:
                    root = alias.name.split(".")[0]
                    module.bindings.setdefault(root, Binding(root, None))
        elif isinstance(node, ast.ImportFrom):
            base = _absolute(module, node.module, node.level)
            if base is None:
                continue
            for alias in node.names:
                if alias.name == "*":
                    module.star_imports.append(base)
                    continue
                if base:
                    module.bindings.setdefault(
                        alias.asname or alias.name, Binding(base, alias.name)
                    )
                else:
                    # `from . import x` in a top-level package: x is a module.
                    module.bindings.setdefault(
                        alias.asname or alias.name, Binding(alias.name, None)
                    )
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                for sub in ast.walk(target):
                    if isinstance(sub, ast.Name):
                        module.defined.add(sub.id)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
            module.defined.add(node.target.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            module.defined.add(node.name)
        elif isinstance(node, ast.TypeAlias) and isinstance(node.name, ast.Name):
            module.defined.add(node.name.id)


class Project:
    """All parsed modules plus static name resolution between them."""

    def __init__(self, modules: Sequence[Module]) -> None:
        self.modules = list(modules)
        self.by_name: dict[str, Module] = {}
        for module in self.modules:
            self.by_name.setdefault(module.name, module)
        self._find_cache: dict[tuple[str, str], Module | None] = {}
        # (module, name) -> result. An entry is set to None before resolving, so an import
        # cycle (star imports, mutual re-exports) resolves to None instead of looping.
        self._name_cache: dict[tuple[str, str], ModRef | SymRef | None] = {}

    def find_module(self, dotted: str, importer: str) -> Module | None:
        """Exact module name, else the scanned module whose name ends with `.dotted`.

        The suffix match handles repos whose import root is a subfolder (`backend/`). Ties go to
        the candidate sharing the longest package prefix with the importer.
        """
        key = (dotted, importer)
        if key in self._find_cache:
            return self._find_cache[key]
        found = self.by_name.get(dotted)
        if found is None and dotted:
            suffix = "." + dotted
            candidates = [m for n, m in self.by_name.items() if n.endswith(suffix)]
            if candidates:
                importer_parts = importer.split(".")

                def shared(m: Module) -> int:
                    count = 0
                    for a, b in zip(m.name.split("."), importer_parts, strict=False):
                        if a != b:
                            break
                        count += 1
                    return count

                found = min(candidates, key=lambda m: (-shared(m), len(m.name), m.name))
        self._find_cache[key] = found
        return found

    def resolve(self, module: Module, expr: ast.expr, depth: int = 0) -> ModRef | SymRef | None:
        """Resolve a `Name` or dotted `Attribute` to a module or to a defining (module, name)."""
        if depth > _MAX_DEPTH:
            return None
        if isinstance(expr, ast.Name):
            return self.resolve_name(module, expr.id, depth + 1)
        if isinstance(expr, ast.Attribute):
            base = self.resolve(module, expr.value, depth + 1)
            if isinstance(base, ModRef):
                return self._module_attr(base, expr.attr, depth + 1)
        return None

    def resolve_name(self, module: Module, name: str, depth: int = 0) -> ModRef | SymRef | None:
        """Module-level definitions win over imports, which win over function-local names."""
        if depth > _MAX_DEPTH:
            return None  # re-export chain too long; not cached, a shallower lookup may succeed
        key = (module.name, name)
        if key in self._name_cache:
            return self._name_cache[key]
        self._name_cache[key] = None
        result = self._resolve_name_uncached(module, name, depth)
        self._name_cache[key] = result
        return result

    def _resolve_name_uncached(
        self, module: Module, name: str, depth: int
    ) -> ModRef | SymRef | None:
        if name in module.toplevel:
            return SymRef(module.name, name)
        binding = module.bindings.get(name)
        if binding is not None:
            if binding.symbol is None:
                return ModRef(binding.module, module.name)
            return self._module_attr(ModRef(binding.module, module.name), binding.symbol, depth + 1)
        if name in module.defined:
            return SymRef(module.name, name)
        for star in module.star_imports:
            target = self.find_module(star, module.name)
            if target is not None and target is not module:
                found = self.resolve_name(target, name, depth + 1)
                if isinstance(found, SymRef):
                    return found
        return None

    def _module_attr(self, base: ModRef, attr: str, depth: int) -> ModRef | SymRef | None:
        target = self.find_module(base.dotted, base.importer)
        if target is not None and (attr in target.defined or attr in target.bindings):
            return self.resolve_name(target, attr, depth + 1)
        sub = self.find_module(f"{base.dotted}.{attr}", base.importer)
        if sub is not None:
            return ModRef(sub.name, base.importer)
        if target is not None:
            return self.resolve_name(target, attr, depth + 1)
        # External or namespace module: keep the dotted name (e.g. "fastapi.APIRouter").
        return ModRef(f"{base.dotted}.{attr}", base.importer)

    def module(self, ref: SymRef) -> Module:
        return self.by_name[ref.module]

    def assigned_value(self, module: Module, expr: ast.expr) -> tuple[Module, ast.expr] | None:
        """The module-level value a `Name`/`Attribute` refers to, with its defining module."""
        ref = self.resolve(module, expr)
        if isinstance(ref, SymRef):
            owner = self.module(ref)
            value = owner.assigns.get(ref.name)
            if value is not None:
                return owner, value
        return None

    def literal_str(self, module: Module, expr: ast.expr | None, depth: int = 0) -> str | None:
        """Evaluate a string built from literals and module-level string constants."""
        if expr is None or depth > _MAX_DEPTH:
            return None
        if isinstance(expr, ast.Constant):
            return expr.value if isinstance(expr.value, str) else None
        if isinstance(expr, ast.JoinedStr):
            parts: list[str] = []
            for value in expr.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    parts.append(value.value)
                elif isinstance(value, ast.FormattedValue) and value.format_spec is None:
                    inner = self.literal_str(module, value.value, depth + 1)
                    if inner is None:
                        return None
                    parts.append(inner)
                else:
                    return None
            return "".join(parts)
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
            left = self.literal_str(module, expr.left, depth + 1)
            right = self.literal_str(module, expr.right, depth + 1)
            return None if left is None or right is None else left + right
        if isinstance(expr, (ast.Name, ast.Attribute)):
            found = self.assigned_value(module, expr)
            if found is not None:
                owner, value = found
                return self.literal_str(owner, value, depth + 1)
            if isinstance(expr, ast.Attribute):
                return self._class_attr_str(module, expr, depth + 1)
        return None

    def _class_attr_str(self, module: Module, expr: ast.Attribute, depth: int) -> str | None:
        """`settings.API_PREFIX` where `settings = Settings()` and the class sets a default."""
        owner_ref = self.resolve(module, expr.value)
        if not isinstance(owner_ref, SymRef):
            return None
        owner = self.module(owner_ref)
        cls_module, cls = owner, owner.classes.get(owner_ref.name)
        if cls is None:
            value = owner.assigns.get(owner_ref.name)
            if not isinstance(value, ast.Call):
                return None
            cls_ref = self.resolve(owner, value.func)
            if not isinstance(cls_ref, SymRef):
                return None
            cls_module = self.module(cls_ref)
            cls = cls_module.classes.get(cls_ref.name)
            if cls is None:
                return None
        for stmt in cls.body:
            if (
                isinstance(stmt, ast.AnnAssign)
                and isinstance(stmt.target, ast.Name)
                and stmt.target.id == expr.attr
            ):
                return self.literal_str(cls_module, stmt.value, depth + 1)
            if isinstance(stmt, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == expr.attr for t in stmt.targets
            ):
                return self.literal_str(cls_module, stmt.value, depth + 1)
        return None
