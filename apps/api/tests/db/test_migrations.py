"""Index migration tests (T050)."""

from __future__ import annotations

from typing import Any

from drydock_api.migrations import INDEXES, migrate
from pymongo.asynchronous.database import AsyncDatabase

# Every index in specs/02-contracts/mongo-schemas.md: (collection, key, options that must hold).
EXPECTED: list[tuple[str, list[tuple[str, int]], dict[str, Any]]] = [
    ("users", [("github_id", 1)], {"unique": True}),
    ("sessions", [("expires_at", 1)], {"expireAfterSeconds": 0}),
    ("sessions", [("token_hash", 1)], {"unique": True}),
    ("projects", [("owner_id", 1), ("created_at", -1)], {}),
    ("scans", [("owner_id", 1), ("created_at", -1)], {}),
    (
        "scans",
        [("owner_id", 1), ("idempotency_key", 1)],
        {"unique": True, "partialFilterExpression": {"idempotency_key": {"$exists": True}}},
    ),
    ("scans", [("share.token_hash", 1)], {"sparse": True}),
    ("findings", [("scan_id", 1)], {}),
    ("findings", [("project_id", 1), ("fingerprint", 1)], {}),
    ("findings", [("owner_id", 1), ("state", 1)], {}),
    ("jobs", [("status", 1), ("run_after", 1)], {}),
    ("jobs", [("lease_expires_at", 1)], {}),
    ("jobs", [("owner_id", 1), ("created_at", -1)], {}),
    ("llm_calls", [("job_id", 1)], {}),
    ("llm_calls", [("created_at", 1)], {"expireAfterSeconds": 7_776_000}),
    ("eval_runs", [("created_at", -1)], {}),
    ("eval_runs", [("config_hash", 1), ("kind", 1)], {}),
    ("audit_log", [("project_id", 1), ("ts", 1)], {}),
    ("rate_limits", [("expires_at", 1)], {"expireAfterSeconds": 0}),
]


async def _snapshot(db: AsyncDatabase) -> dict[str, dict[str, Any]]:
    snap: dict[str, dict[str, Any]] = {}
    for name in sorted(await db.list_collection_names()):
        info = await db[name].index_information()
        for index in info.values():
            index.pop("v", None)
        snap[name] = dict(info)
    return snap


def _find(snap: dict[str, dict[str, Any]], collection: str, key: list[tuple[str, int]]):
    for info in snap.get(collection, {}).values():
        if [(k, int(d)) for k, d in info["key"]] == key:
            return info
    return None


async def test_migration_creates_every_contract_index(db: AsyncDatabase) -> None:
    """REQ-ARCH-015, REQ-OPS-007: every index in mongo-schemas.md exists after the migration,
    including the TTL indexes on sessions, rate_limits (fixed-window counters) and llm_calls
    (90-day retention)."""
    await migrate(db)
    snap = await _snapshot(db)
    for collection, key, options in EXPECTED:
        info = _find(snap, collection, key)
        assert info is not None, f"missing index {collection} {key}"
        for option, value in options.items():
            assert info.get(option) == value, f"{collection} {key}: {option}={info.get(option)}"


async def test_ttl_indexes_for_sessions_rate_limits_and_llm_calls(db: AsyncDatabase) -> None:
    """REQ-ARCH-015, REQ-OPS-007: the three TTL indexes and their expiry are exact."""
    await migrate(db)
    snap = await _snapshot(db)
    assert _find(snap, "sessions", [("expires_at", 1)])["expireAfterSeconds"] == 0  # type: ignore[index]
    assert _find(snap, "rate_limits", [("expires_at", 1)])["expireAfterSeconds"] == 0  # type: ignore[index]
    llm = _find(snap, "llm_calls", [("created_at", 1)])
    assert llm is not None and llm["expireAfterSeconds"] == 90 * 24 * 3600


async def test_migration_table_matches_the_contract_exactly(db: AsyncDatabase) -> None:
    """REQ-ARCH-015: the migration creates no index beyond the contract (plus the default _id)."""
    await migrate(db)
    snap = await _snapshot(db)
    created = {
        (collection, tuple((k, int(d)) for k, d in info["key"]))
        for collection, indexes in snap.items()
        for name, info in indexes.items()
        if name != "_id_"
    }
    expected = {(collection, tuple(key)) for collection, key, _ in EXPECTED}
    assert created == expected
    assert len(INDEXES) == len(EXPECTED)


async def test_migration_is_idempotent(db: AsyncDatabase) -> None:
    """REQ-ARCH-015: running the migration twice changes nothing."""
    await migrate(db)
    first = await _snapshot(db)
    await migrate(db)
    assert await _snapshot(db) == first


async def test_scan_idempotency_key_unique_per_owner_only_when_present(db: AsyncDatabase) -> None:
    """REQ-ARCH-015: the partial unique index allows many scans without a key, and the same key
    for different owners, but rejects a duplicate key for one owner."""
    import pytest
    from bson import ObjectId
    from pymongo.errors import DuplicateKeyError

    await migrate(db)
    a, b = ObjectId(), ObjectId()
    await db.scans.insert_many([{"owner_id": a}, {"owner_id": a}])
    await db.scans.insert_one({"owner_id": a, "idempotency_key": "k1"})
    await db.scans.insert_one({"owner_id": b, "idempotency_key": "k1"})
    with pytest.raises(DuplicateKeyError):
        await db.scans.insert_one({"owner_id": a, "idempotency_key": "k1"})
