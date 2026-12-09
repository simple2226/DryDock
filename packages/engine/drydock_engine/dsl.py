"""Custom-rule DSL compiler (contracts-v1). Stubs: compile_rules raises until T024 implements it."""

from collections.abc import Sequence

from drydock_engine.rules.base import Rule


def compile_rules(custom_rules: Sequence[object]) -> tuple[Rule, ...]:
    """Validate against config.schema.json and compile to Rule objects.

    Raises ConfigError(path: str, reason: str) with the exact JSON path of the first problem.
    Never executes or imports user code (REQ-DSL-010).
    """
    raise NotImplementedError("compile_rules: implemented in T024")


class ConfigError(Exception):
    path: str
    reason: str

    def __init__(self, path: str, reason: str) -> None:
        super().__init__(f"{path}: {reason}")
        self.path = path
        self.reason = reason
