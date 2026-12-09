"""Index migration: every index in specs/02-contracts/mongo-schemas.md (REQ-ARCH-015, REQ-OPS-007).

`create_index` with an identical key and options is a no-op, so `migrate` is idempotent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

LLM_CALLS_RETENTION_SECONDS = 90 * 24 * 3600  # REQ-OPS-007: 7,776,000


@dataclass(frozen=True)
class IndexSpec:
    collection: str
    keys: list[tuple[str, int]]
    options: dict[str, Any] = field(default_factory=dict)


INDEXES: tuple[IndexSpec, ...] = (
    IndexSpec("users", [("github_id", 1)], {"unique": True}),
    IndexSpec("sessions", [("expires_at", 1)], {"expireAfterSeconds": 0}),
    IndexSpec("sessions", [("token_hash", 1)], {"unique": True}),
    IndexSpec("projects", [("owner_id", 1), ("created_at", -1)]),
    IndexSpec("scans", [("owner_id", 1), ("created_at", -1)]),
    IndexSpec(
        "scans",
        [("owner_id", 1), ("idempotency_key", 1)],
        {"unique": True, "partialFilterExpression": {"idempotency_key": {"$exists": True}}},
    ),
    IndexSpec("scans", [("share.token_hash", 1)], {"sparse": True}),
    IndexSpec("findings", [("scan_id", 1)]),
    IndexSpec("findings", [("project_id", 1), ("fingerprint", 1)]),
    IndexSpec("findings", [("owner_id", 1), ("state", 1)]),
    IndexSpec("jobs", [("status", 1), ("run_after", 1)]),
    IndexSpec("jobs", [("lease_expires_at", 1)]),
    IndexSpec("jobs", [("owner_id", 1), ("created_at", -1)]),
    IndexSpec("llm_calls", [("job_id", 1)]),
    IndexSpec(
        "llm_calls", [("created_at", 1)], {"expireAfterSeconds": LLM_CALLS_RETENTION_SECONDS}
    ),
    IndexSpec("eval_runs", [("created_at", -1)]),
    IndexSpec("eval_runs", [("config_hash", 1), ("kind", 1)]),
    IndexSpec("audit_log", [("project_id", 1), ("ts", 1)]),
    IndexSpec("rate_limits", [("expires_at", 1)], {"expireAfterSeconds": 0}),
)


async def migrate(db: AsyncDatabase) -> list[str]:
    """Create every contract index. Returns the index names, in table order."""
    names: list[str] = []
    for spec in INDEXES:
        names.append(await db[spec.collection].create_index(spec.keys, **spec.options))
    return names
