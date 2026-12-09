"""Repository layer: every API query passes through here (REQ-API-011, REQ-SEC-006).

Three kinds of access, and only three:

- `OwnedRepository` subclasses (projects, scans, findings, jobs) and `RateLimitsRepository`:
  every method takes `owner_id: ObjectId` first and adds it to the query. A caller filter cannot
  name `owner_id` or use `$where`, and an update cannot change it.
- Public-read helpers (REQ-API-011 exceptions): `find_scan_by_share_token_hash` (REQ-API-006)
  and `latest_eval_run` (REQ-API-007). They take no owner.
- Identity lookups (`UsersRepository`, `SessionsRepository`): `users` and `sessions` have no
  `owner_id` field; these lookups run before the caller is authenticated and produce the owner.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, ClassVar

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase

Document = dict[str, Any]
Filter = Mapping[str, Any]
Sort = Sequence[tuple[str, int]]

OWNER_FIELD = "owner_id"


class OwnerScopeError(ValueError):
    """A repository call would escape owner scoping."""


def _require_owner(owner_id: object) -> ObjectId:
    if not isinstance(owner_id, ObjectId):
        raise OwnerScopeError(f"owner_id must be an ObjectId, got {type(owner_id).__name__}")
    return owner_id


def _names_owner(node: object) -> bool:
    """True if `owner_id` or `$where` appears as a key anywhere in a filter or update."""
    if isinstance(node, Mapping):
        for key, value in node.items():
            if not isinstance(key, str):
                continue
            if key in (OWNER_FIELD, "$where") or key.startswith(f"{OWNER_FIELD}."):
                return True
            if _names_owner(value):
                return True
    elif isinstance(node, list | tuple):
        return any(_names_owner(item) for item in node)
    return False


def _renames_owner(update: Mapping[str, Any]) -> bool:
    """True if a `$rename` would write into `owner_id` (its targets are values, not keys)."""
    renames = update.get("$rename")
    if not isinstance(renames, Mapping):
        return False
    return any(
        isinstance(target, str) and (target == OWNER_FIELD or target.startswith(f"{OWNER_FIELD}."))
        for target in renames.values()
    )


def _scoped(owner_id: object, query: Filter | None) -> Document:
    owner = _require_owner(owner_id)
    query = dict(query or {})
    if _names_owner(query):
        raise OwnerScopeError("filters may not name owner_id or use $where")
    return {**query, OWNER_FIELD: owner}


class OwnedRepository:
    """Base for collections whose documents carry `owner_id`."""

    collection_name: ClassVar[str]

    def __init__(self, db: AsyncDatabase) -> None:
        self._collection: AsyncCollection = db[self.collection_name]

    async def find_one(self, owner_id: ObjectId, query: Filter | None = None) -> Document | None:
        return await self._collection.find_one(_scoped(owner_id, query))

    async def find(
        self,
        owner_id: ObjectId,
        query: Filter | None = None,
        *,
        sort: Sort | None = None,
        limit: int = 0,
    ) -> list[Document]:
        cursor = self._collection.find(_scoped(owner_id, query))
        if sort:
            cursor = cursor.sort(list(sort))
        if limit:
            cursor = cursor.limit(limit)
        return await cursor.to_list()

    async def count(self, owner_id: ObjectId, query: Filter | None = None) -> int:
        return await self._collection.count_documents(_scoped(owner_id, query))

    async def insert_one(self, owner_id: ObjectId, document: Document) -> ObjectId:
        owner = _require_owner(owner_id)
        if document.get(OWNER_FIELD, owner) != owner:
            raise OwnerScopeError("document owner_id differs from the caller's owner_id")
        result = await self._collection.insert_one({**document, OWNER_FIELD: owner})
        return result.inserted_id

    async def update_one(self, owner_id: ObjectId, query: Filter, update: Mapping[str, Any]) -> int:
        """Apply `update` to one owned document. Returns the matched count (0 or 1)."""
        scoped = _scoped(owner_id, query)
        if _names_owner(update) or _renames_owner(update):
            raise OwnerScopeError("updates may not change owner_id")
        result = await self._collection.update_one(scoped, dict(update))
        return result.matched_count

    async def delete_one(self, owner_id: ObjectId, query: Filter) -> int:
        result = await self._collection.delete_one(_scoped(owner_id, query))
        return result.deleted_count


class ProjectsRepository(OwnedRepository):
    collection_name = "projects"


class ScansRepository(OwnedRepository):
    collection_name = "scans"


class FindingsRepository(OwnedRepository):
    collection_name = "findings"


class JobsRepository(OwnedRepository):
    collection_name = "jobs"


class RateLimitsRepository:
    """Fixed-window counters (REQ-ARCH-015). `_id` is `{scope}:{owner_id}:{window_start}`."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._collection: AsyncCollection = db["rate_limits"]

    async def increment(
        self, owner_id: ObjectId, scope: str, window_start: datetime, expires_at: datetime
    ) -> int:
        """Add one to the owner's counter for this window and return the new count."""
        owner = _require_owner(owner_id)
        key = f"{scope}:{owner}:{window_start.isoformat()}"
        doc = await self._collection.find_one_and_update(
            {"_id": key},
            {"$inc": {"count": 1}, "$setOnInsert": {"expires_at": expires_at}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        assert doc is not None  # upsert with ReturnDocument.AFTER always returns the document
        return int(doc["count"])


# --- Public-read helpers (REQ-API-011 exceptions) -------------------------------------------


async def find_scan_by_share_token_hash(db: AsyncDatabase, token_hash: str) -> Document | None:
    """REQ-API-006: the scan behind an active (not revoked) share link. Public, no owner."""
    return await db["scans"].find_one({"share.token_hash": token_hash, "share.revoked_at": None})


async def latest_eval_run(db: AsyncDatabase, *, kind: str) -> Document | None:
    """REQ-API-007: the newest `full`-suite eval run of `kind`. Public, no owner."""
    return await db["eval_runs"].find_one(
        {"kind": kind, "suite": "full"}, sort=[("created_at", -1)]
    )


# --- Identity lookups (no owner_id field; they establish the owner) -------------------------


class UsersRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._collection: AsyncCollection = db["users"]

    async def get(self, user_id: ObjectId) -> Document | None:
        return await self._collection.find_one({"_id": user_id})

    async def upsert_by_github_id(self, github_id: int, github_login: str) -> ObjectId:
        """Create the user on first sign-in, refresh the login otherwise. Returns `_id`."""
        doc = await self._collection.find_one_and_update(
            {"github_id": github_id},
            {
                "$set": {"github_login": github_login},
                "$setOnInsert": {
                    "created_at": datetime.now(UTC),
                    "quota": {"scans_today": 0, "fixes_today": 0, "window_start": None},
                },
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        assert doc is not None  # upsert with ReturnDocument.AFTER always returns the document
        return doc["_id"]


class SessionsRepository:
    """Server-side sessions, looked up by the hash of the cookie token (REQ-SEC-007)."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._collection: AsyncCollection = db["sessions"]

    async def insert(self, *, token_hash: str, user_id: ObjectId, expires_at: datetime) -> None:
        await self._collection.insert_one(
            {
                "_id": token_hash,
                "token_hash": token_hash,
                "user_id": user_id,
                "created_at": datetime.now(UTC),
                "expires_at": expires_at,
            }
        )

    async def get_by_token_hash(self, token_hash: str) -> Document | None:
        """The live session for this token hash. Expired sessions are never returned, even in
        the ~60 s before the TTL monitor deletes them (REQ-SEC-007)."""
        return await self._collection.find_one(
            {"token_hash": token_hash, "expires_at": {"$gt": datetime.now(UTC)}}
        )

    async def delete_by_token_hash(self, token_hash: str) -> int:
        result = await self._collection.delete_one({"token_hash": token_hash})
        return result.deleted_count
