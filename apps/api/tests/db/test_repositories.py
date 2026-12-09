"""Client and repository tests (T050)."""

from __future__ import annotations

import inspect
from datetime import UTC, datetime, timedelta
from pathlib import Path

import drydock_api
import pytest
from bson import ObjectId
from drydock_api.db import (
    FindingsRepository,
    JobsRepository,
    OwnerScopeError,
    ProjectsRepository,
    RateLimitsRepository,
    ScansRepository,
    SessionsRepository,
    UsersRepository,
    create_client,
    find_scan_by_share_token_hash,
    get_database,
    latest_eval_run,
)
from drydock_api.migrations import migrate
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

OWNED = [ProjectsRepository, ScansRepository, FindingsRepository, JobsRepository]


def test_client_is_pymongo_async_client() -> None:
    """REQ-ARCH-013: the client is pymongo's native AsyncMongoClient."""
    client = create_client("mongodb://localhost:27017/drydock_x", connect=False)
    assert isinstance(client, AsyncMongoClient)
    assert get_database(client).name == "drydock_x"
    assert get_database(create_client("mongodb://localhost:27017", connect=False)).name == (
        "drydock"
    )


def test_api_package_never_imports_motor() -> None:
    """REQ-ARCH-013: no file in drydock_api imports motor."""
    root = Path(drydock_api.__file__).parent
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "import motor" not in text and "from motor" not in text, path


@pytest.mark.parametrize("repo", [*OWNED, RateLimitsRepository])
def test_every_owned_repository_method_requires_owner_id(repo: type) -> None:
    """REQ-API-011, REQ-SEC-006: each public method of an owned repository takes a keyword-or-
    positional `owner_id` as its first argument, with no default."""
    methods = [
        member
        for name, member in inspect.getmembers(repo, inspect.isfunction)
        if not name.startswith("_")
    ]
    assert methods
    for method in methods:
        params = list(inspect.signature(method).parameters.values())[1:]
        assert params and params[0].name == "owner_id", method.__qualname__
        assert params[0].default is inspect.Parameter.empty, method.__qualname__


async def test_cross_owner_reads_and_writes_see_nothing(db: AsyncDatabase) -> None:
    """REQ-API-011, REQ-SEC-006: user B cannot read, count, update or delete user A's document."""
    projects = ProjectsRepository(db)
    a, b = ObjectId(), ObjectId()
    pid = await projects.insert_one(a, {"name": "a-project"})

    assert (await projects.find_one(a, {"_id": pid}))["name"] == "a-project"  # type: ignore[index]
    assert await projects.find_one(b, {"_id": pid}) is None
    assert await projects.find(b, {}) == []
    assert await projects.count(b, {}) == 0
    assert await projects.update_one(b, {"_id": pid}, {"$set": {"name": "stolen"}}) == 0
    assert await projects.delete_one(b, {"_id": pid}) == 0
    assert (await projects.find_one(a, {"_id": pid}))["name"] == "a-project"  # type: ignore[index]
    assert await projects.update_one(a, {"_id": pid}, {"$set": {"name": "renamed"}}) == 1
    assert await projects.delete_one(a, {"_id": pid}) == 1


async def test_find_sorts_and_limits_within_owner(db: AsyncDatabase) -> None:
    """REQ-API-011: list queries stay scoped and honour sort and limit."""
    scans = ScansRepository(db)
    a, b = ObjectId(), ObjectId()
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for i in range(3):
        await scans.insert_one(a, {"created_at": base + timedelta(minutes=i), "n": i})
    await scans.insert_one(b, {"created_at": base, "n": 99})
    rows = await scans.find(a, {}, sort=[("created_at", -1)], limit=2)
    assert [r["n"] for r in rows] == [2, 1]


async def test_insert_stamps_owner_and_refuses_a_foreign_owner(db: AsyncDatabase) -> None:
    """REQ-SEC-006: insert sets owner_id from the argument and refuses a document claiming
    another owner."""
    findings = FindingsRepository(db)
    a, b = ObjectId(), ObjectId()
    fid = await findings.insert_one(a, {"rule_id": "DD-AUTH"})
    assert (await db.findings.find_one({"_id": fid}))["owner_id"] == a  # type: ignore[index]
    with pytest.raises(OwnerScopeError):
        await findings.insert_one(a, {"owner_id": b})


@pytest.mark.parametrize(
    "bad_filter",
    [
        {"owner_id": "x"},
        {"$or": [{"owner_id": "x"}]},
        {"$and": [{"a": 1}, {"$nor": [{"owner_id": 1}]}]},
        {"$where": "true"},
    ],
)
async def test_filters_cannot_override_owner_scope(db: AsyncDatabase, bad_filter: dict) -> None:
    """REQ-SEC-006: a caller filter that names owner_id (at any depth) or uses $where is refused."""
    with pytest.raises(OwnerScopeError):
        await JobsRepository(db).find_one(ObjectId(), bad_filter)


@pytest.mark.parametrize(
    "update",
    [
        {"$set": {"owner_id": ObjectId()}},
        {"$unset": {"owner_id": ""}},
        {"$rename": {"other": "owner_id"}},
        {"$rename": {"owner_id": "previous_owner"}},
        {"$rename": {"other": "owner_id.sub"}},
    ],
)
async def test_update_cannot_change_owner(db: AsyncDatabase, update: dict) -> None:
    """REQ-SEC-006: an update that sets, unsets, or renames into or out of owner_id is refused,
    and the stored owner is unchanged."""
    jobs = JobsRepository(db)
    a = ObjectId()
    jid = await jobs.insert_one(a, {"type": "scan", "other": ObjectId()})
    with pytest.raises(OwnerScopeError):
        await jobs.update_one(a, {"_id": jid}, update)
    assert (await jobs.find_one(a, {"_id": jid})) is not None


@pytest.mark.parametrize("owner", [None, "65f000000000000000000000", 0])
async def test_owner_id_must_be_an_object_id(db: AsyncDatabase, owner: object) -> None:
    """REQ-API-011: a missing or non-ObjectId owner is refused, never treated as 'no filter'."""
    with pytest.raises(OwnerScopeError):
        await ProjectsRepository(db).find(owner, {})  # type: ignore[arg-type]


async def test_rate_limit_counter_is_owner_keyed(db: AsyncDatabase) -> None:
    """REQ-ARCH-015: fixed-window counters live in rate_limits keyed by scope, owner and window."""
    await migrate(db)
    limits = RateLimitsRepository(db)
    a, b = ObjectId(), ObjectId()
    window = datetime(2026, 12, 10, tzinfo=UTC)
    expires = window + timedelta(days=1)
    assert await limits.increment(a, "scan", window, expires) == 1
    assert await limits.increment(a, "scan", window, expires) == 2
    assert await limits.increment(b, "scan", window, expires) == 1
    doc = await db.rate_limits.find_one({"_id": f"scan:{a}:{window.isoformat()}"})
    assert doc is not None and doc["count"] == 2 and "expires_at" in doc


async def test_public_share_lookup_needs_no_owner(db: AsyncDatabase) -> None:
    """REQ-API-006, REQ-API-011: the share-token lookup is a public helper, without owner_id,
    and ignores revoked links."""
    a = ObjectId()
    await db.scans.insert_one({"owner_id": a, "share": {"token_hash": "h1", "revoked_at": None}})
    await db.scans.insert_one(
        {"owner_id": a, "share": {"token_hash": "h2", "revoked_at": datetime.now(UTC)}}
    )
    found = await find_scan_by_share_token_hash(db, "h1")
    assert found is not None and found["owner_id"] == a
    assert await find_scan_by_share_token_hash(db, "h2") is None
    assert await find_scan_by_share_token_hash(db, "nope") is None


async def test_public_latest_eval_run_returns_newest_full_run(db: AsyncDatabase) -> None:
    """REQ-API-007, REQ-API-011: the evals helper is public and returns the newest full run."""
    t = datetime(2026, 1, 1, tzinfo=UTC)
    await db.eval_runs.insert_many(
        [
            {"kind": "fix", "suite": "full", "git_sha": "old", "created_at": t},
            {"kind": "fix", "suite": "full", "git_sha": "new", "created_at": t + timedelta(1)},
            {"kind": "fix", "suite": "smoke", "git_sha": "smk", "created_at": t + timedelta(2)},
        ]
    )
    run = await latest_eval_run(db, kind="fix")
    assert run is not None and run["git_sha"] == "new"
    assert await latest_eval_run(db, kind="detect") is None


async def test_identity_lookups_for_users_and_sessions(db: AsyncDatabase) -> None:
    """REQ-SEC-007: users are keyed by GitHub id and sessions by token hash; these identity
    lookups precede authentication, so they carry no owner_id (the collections have none)."""
    await migrate(db)
    users, sessions = UsersRepository(db), SessionsRepository(db)
    uid = await users.upsert_by_github_id(42, "octo")
    assert await users.upsert_by_github_id(42, "octo-renamed") == uid
    user = await users.get(uid)
    assert user is not None and user["github_login"] == "octo-renamed"

    expires = datetime.now(UTC) + timedelta(days=7)
    await sessions.insert(token_hash="th", user_id=uid, expires_at=expires)
    session = await sessions.get_by_token_hash("th")
    assert session is not None and session["user_id"] == uid
    assert await sessions.delete_by_token_hash("th") == 1
    assert await sessions.get_by_token_hash("th") is None


async def test_expired_session_is_not_returned_before_ttl_cleanup(db: AsyncDatabase) -> None:
    """REQ-SEC-007: a session past its absolute expiry is invalid even if the TTL monitor has
    not deleted it yet."""
    sessions = SessionsRepository(db)
    past = datetime.now(UTC) - timedelta(seconds=1)
    await sessions.insert(token_hash="old", user_id=ObjectId(), expires_at=past)
    assert await db.sessions.count_documents({"token_hash": "old"}) == 1
    assert await sessions.get_by_token_hash("old") is None
