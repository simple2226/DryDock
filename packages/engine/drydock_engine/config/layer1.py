"""Layer 1 policy: validation of the parsed `drydock.yaml` document and `public_routes` globs.

Pure (no IO): the caller reads and YAML-parses the file, then hands the resulting object here.
The checks mirror `specs/02-contracts/config.schema.json` for the seven Layer 1 keys, plus one
rule the schema cannot express: `rules.<ID>` must name a built-in rule (REQ-DSL-002).

`custom_rules` is accepted as a key and must be a list; its entries are Layer 2 and are validated
and compiled by `drydock_engine.dsl.compile_rules` (T025). Merging with defaults and UI settings
is precedence (T026); this module returns only the keys the document sets, so unset keys inherit.

Errors raise `ConfigError(path, reason)`. Paths use dots for mapping keys and `[i]` for list
items, e.g. `rules.DD-AUTH.severity` or `public_routes[2]`; the document root is `$`.
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Final, TypedDict, cast

from drydock_engine.dsl import ConfigError
from drydock_engine.types import Severity

CONFIG_INVALID: Final = "config_invalid"
ROOT_PATH: Final = "$"

LAYER1_KEYS: Final = (
    "rules",
    "auth_dependencies",
    "owner_fields",
    "public_routes",
    "sensitive_collections",
    "sensitive_fields",
    "custom_rules",
)

# Built-in rules of specs/03-engine.md (REQ-ENG-013..REQ-ENG-024).
BUILTIN_RULE_IDS: Final = frozenset(
    {
        "DD-AUTH",
        "DD-IDOR",
        "DD-NOSQLI",
        "DD-MASS",
        "DD-CORS",
        "DD-SECRET",
        "DD-BUNDLE",
        "DD-LEAK",
        "DD-PAGE",
        "DD-JWT",
        "DD-RATE",
        "DD-HEADERS",
        "DD-DOCS",
    }
)

SEVERITIES: Final = ("critical", "high", "medium", "low", "info")
RULE_FIELDS: Final = ("enabled", "severity")

_DOTTED_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")


class RulePolicy(TypedDict, total=False):
    enabled: bool
    severity: Severity


class Layer1Policy(TypedDict, total=False):
    """The Layer 1 keys a single source sets. Lists are normalised to tuples."""

    rules: dict[str, RulePolicy]
    auth_dependencies: tuple[str, ...]
    owner_fields: tuple[str, ...]
    public_routes: tuple[str, ...]
    sensitive_collections: tuple[str, ...]
    sensitive_fields: tuple[str, ...]
    custom_rules: tuple[object, ...]  # raw Layer 2 entries, for compile_rules (T025)


def validate_layer1(data: object) -> Layer1Policy:
    """Validate a parsed `drydock.yaml` document and return the Layer 1 keys it sets.

    `None` (an empty YAML file) is treated as an empty document. Unknown top-level keys are
    reported first; after that, values are checked in document order. The first problem raises
    `ConfigError` with its exact path (REQ-DSL-001, REQ-DSL-002, REQ-DSL-005). The input is never
    mutated.
    """
    if data is None:
        return {}
    doc = _mapping(data, ROOT_PATH)
    for key in doc:
        if key not in LAYER1_KEYS:
            raise ConfigError(
                _key_path(None, key), f"unknown key; allowed: {', '.join(LAYER1_KEYS)}"
            )

    policy: Layer1Policy = {}
    for key, value in doc.items():
        match key:
            case "rules":
                policy["rules"] = _rules(value)
            case "auth_dependencies":
                policy["auth_dependencies"] = _strings(value, "auth_dependencies", dotted_name=True)
            case "owner_fields":
                policy["owner_fields"] = _strings(value, "owner_fields", dotted_name=True)
            case "public_routes":
                policy["public_routes"] = _strings(value, "public_routes", route_pattern=True)
            case "sensitive_collections":
                policy["sensitive_collections"] = _strings(value, "sensitive_collections")
            case "sensitive_fields":
                policy["sensitive_fields"] = _strings(value, "sensitive_fields")
            case "custom_rules":
                policy["custom_rules"] = tuple(_list(value, "custom_rules"))
            case _:  # unreachable: unknown keys were rejected above
                raise ConfigError(_key_path(None, key), "unknown key")
    return policy


def config_invalid_problem(error: ConfigError) -> dict[str, object]:
    """The Problem object (openapi.yaml `Problem`) a scan fails with on an invalid config.

    Carries `code = config_invalid` plus the exact `path` and `reason` (REQ-DSL-005).
    """
    return {
        "type": "https://drydock.dev/problems/config_invalid",
        "title": "Invalid drydock.yaml configuration",
        "status": 422,
        "detail": f"{error.path}: {error.reason}",
        "code": CONFIG_INVALID,
        "path": error.path,
        "reason": error.reason,
    }


def route_matches(pattern: str, path: str) -> bool:
    """Match a route path against a `public_routes` glob (REQ-DSL-004).

    `*` as a whole segment matches exactly one segment; inside a segment it matches any run of
    characters within that segment. `**` as a whole segment matches any number of segments,
    including none. Every other character is literal. Empty segments are ignored, so a trailing
    slash does not change the result.
    """
    pat = _segments(pattern)
    segs = _segments(path)
    # reachable[j]: pattern prefix consumed so far can match segs[:j]. O(len(pat) * len(segs)).
    reachable = [True] + [False] * len(segs)
    for token in pat:
        if token == "**":
            for j in range(1, len(segs) + 1):
                reachable[j] = reachable[j] or reachable[j - 1]
            continue
        nxt = [False] * (len(segs) + 1)
        for j in range(1, len(segs) + 1):
            nxt[j] = reachable[j - 1] and _segment_matches(token, segs[j - 1])
        reachable = nxt
    return reachable[len(segs)]


def is_public_route(path: str, patterns: Iterable[str]) -> bool:
    """True when any `public_routes` pattern matches `path` (REQ-DSL-004)."""
    return any(route_matches(pattern, path) for pattern in patterns)


# --- helpers ---------------------------------------------------------------------------------


def _key_path(parent: str | None, key: object) -> str:
    name = key if isinstance(key, str) else repr(key)
    return name if parent is None else f"{parent}.{name}"


def _mapping(value: object, path: str) -> Mapping[object, object]:
    if not isinstance(value, Mapping):
        raise ConfigError(path, f"must be a mapping, got {_type_name(value)}")
    return cast(Mapping[object, object], value)


def _list(value: object, path: str) -> Sequence[object]:
    if not isinstance(value, list):
        raise ConfigError(path, f"must be a list, got {_type_name(value)}")
    return cast(list[object], value)


def _rules(value: object) -> dict[str, RulePolicy]:
    out: dict[str, RulePolicy] = {}
    for rule_id, entry in _mapping(value, "rules").items():
        path = _key_path("rules", rule_id)
        if not isinstance(rule_id, str) or rule_id not in BUILTIN_RULE_IDS:
            raise ConfigError(path, "unknown rule id; expected a built-in DD-* rule")
        fields = _mapping(entry, path)
        rule: RulePolicy = {}
        for field, field_value in fields.items():
            field_path = _key_path(path, field)
            if field == "enabled":
                if not isinstance(field_value, bool):
                    raise ConfigError(field_path, "must be a boolean (true or false)")
                rule["enabled"] = field_value
            elif field == "severity":
                if not isinstance(field_value, str) or field_value not in SEVERITIES:
                    raise ConfigError(field_path, f"must be one of {', '.join(SEVERITIES)}")
                rule["severity"] = cast(Severity, field_value)
            else:
                raise ConfigError(field_path, f"unknown key; allowed: {', '.join(RULE_FIELDS)}")
        out[rule_id] = rule
    return out


def _strings(
    value: object, path: str, *, dotted_name: bool = False, route_pattern: bool = False
) -> tuple[str, ...]:
    items = _list(value, path)
    seen: dict[str, int] = {}
    for i, item in enumerate(items):
        item_path = f"{path}[{i}]"
        if not isinstance(item, str):
            raise ConfigError(item_path, f"must be a string, got {_type_name(item)}")
        if dotted_name and _DOTTED_NAME.fullmatch(item) is None:
            raise ConfigError(item_path, "must match pattern ^[A-Za-z_][A-Za-z0-9_.]*$")
        if route_pattern and not item.startswith("/"):
            raise ConfigError(item_path, "must start with '/'")
        if item in seen:
            raise ConfigError(item_path, f"duplicate of {path}[{seen[item]}]")
        seen[item] = i
    return tuple(cast(list[str], items))


def _segments(path: str) -> list[str]:
    return [segment for segment in path.split("/") if segment]


def _segment_matches(token: str, segment: str) -> bool:
    """Wildcard match of one segment, where `*` is any run of characters.

    Two-pointer matcher that only backtracks to the most recent `*`, so the cost is at most
    O(len(token) * len(segment)). A regex here backtracks exponentially on tokens like `*a*a*a*b`
    from a hostile `drydock.yaml`. Segments are never empty, so a lone `*` is exactly one segment.
    """
    t = s = 0
    star = -1  # index in token of the last `*` seen
    resume = 0  # segment index to resume from when backtracking to that `*`
    while s < len(segment):
        if t < len(token) and token[t] == "*":
            star, resume = t, s
            t += 1
        elif t < len(token) and token[t] == segment[s]:
            t += 1
            s += 1
        elif star >= 0:
            resume += 1
            s = resume
            t = star + 1
        else:
            return False
    while t < len(token) and token[t] == "*":
        t += 1
    return t == len(token)


def _type_name(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, Mapping):
        return "mapping"
    if isinstance(value, list):
        return "list"
    if isinstance(value, str):
        return "string"
    if isinstance(value, int | float):
        return "number"
    return type(value).__name__
