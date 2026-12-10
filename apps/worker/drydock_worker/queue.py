"""Lease-based job queue on the `jobs` collection (ADR-003, REQ-ARCH-008 to REQ-ARCH-011).

- claim: one atomic `find_one_and_update` on a queued-and-due job, or a running job whose lease
  has expired. It sets `status=running`, takes a 30 s lease and counts the attempt.
- heartbeat: every 10 s the holder extends its lease to now + 30 s.
- complete / fail: apply only while this worker still holds the lease (fencing), so a worker whose
  lease was reclaimed cannot overwrite the new holder's outcome.
- after 3 attempts a job is `dead`, whether the 3rd attempt failed or crashed. `dead` is never
  claimed.

All times come from the injected clock and are passed into the queries, so tests can move time
without sleeping.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any, NamedTuple

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

LEASE_SECONDS = 30  # REQ-ARCH-009
HEARTBEAT_SECONDS = 10  # REQ-ARCH-009
MAX_ATTEMPTS = 3  # REQ-ARCH-010
RETRY_BACKOFF_SECONDS = 10  # requeue delay per attempt already made

Job = dict[str, Any]
Handler = Callable[[Job], Awaitable[Any]]

log = logging.getLogger(__name__)


class RunOutcome(NamedTuple):
    job_id: ObjectId
    status: str  # done | queued | dead | lease_lost


def _utcnow() -> datetime:
    return datetime.now(UTC)


class JobQueue:
    def __init__(
        self,
        db: AsyncDatabase,
        *,
        worker_id: str,
        clock: Callable[[], datetime] = _utcnow,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        max_attempts: int = MAX_ATTEMPTS,
    ) -> None:
        self._jobs: AsyncCollection = db["jobs"]
        self.worker_id = worker_id
        self._clock = clock
        self._sleep = sleep
        self._max_attempts = max_attempts

    def _lease_until(self, now: datetime) -> datetime:
        return now + timedelta(seconds=LEASE_SECONDS)

    async def _bury_exhausted(self, now: datetime) -> None:
        """Mark dead every job whose last allowed attempt crashed (its lease expired)."""
        await self._jobs.update_many(
            {
                "status": "running",
                "lease_expires_at": {"$lt": now},
                "attempts": {"$gte": self._max_attempts},
            },
            {"$set": {"status": "dead", "lease_owner": None, "lease_expires_at": None}},
        )

    async def claim(self) -> Job | None:
        """REQ-ARCH-008: atomically take one claimable job, or return None."""
        now = self._clock()
        await self._bury_exhausted(now)
        return await self._jobs.find_one_and_update(
            {
                "$or": [
                    {"status": "queued", "run_after": {"$lte": now}},
                    {"status": "running", "lease_expires_at": {"$lt": now}},
                ],
                "attempts": {"$lt": self._max_attempts},
            },
            {
                "$set": {
                    "status": "running",
                    "lease_owner": self.worker_id,
                    "lease_expires_at": self._lease_until(now),
                },
                "$inc": {"attempts": 1},
            },
            sort=[("run_after", 1)],
            return_document=ReturnDocument.AFTER,
        )

    def _held(self, job: Job) -> dict[str, Any]:
        """Fencing filter: this worker holds this claim. The attempt number makes each claim
        unique, so a stale run is refused even if the same worker_id reclaimed the job."""
        return {
            "_id": job["_id"],
            "status": "running",
            "lease_owner": self.worker_id,
            "attempts": job["attempts"],
        }

    async def heartbeat(self, job: Job) -> bool:
        """REQ-ARCH-009: extend the lease to now + 30 s. False if the lease was lost."""
        result = await self._jobs.update_one(
            self._held(job),
            {"$set": {"lease_expires_at": self._lease_until(self._clock())}},
        )
        return result.matched_count == 1

    async def heartbeat_loop(self, job: Job) -> None:
        """Beat every 10 s. Returns when the lease is lost. A transient Mongo error is logged and
        retried at the next beat; the 30 s lease tolerates two missed beats."""
        while True:
            await self._sleep(HEARTBEAT_SECONDS)
            try:
                held = await self.heartbeat(job)
            except PyMongoError:
                log.warning("heartbeat failed for job %s; retrying", job["_id"], exc_info=True)
                continue
            if not held:
                return

    async def complete(self, job: Job, result: Any = None) -> bool:
        """Mark the job done with its result. False if this claim no longer holds the lease."""
        update = await self._jobs.update_one(
            self._held(job),
            {
                "$set": {
                    "status": "done",
                    "result": result,
                    "lease_owner": None,
                    "lease_expires_at": None,
                }
            },
        )
        return update.matched_count == 1

    async def fail(self, job: Job) -> str | None:
        """REQ-ARCH-010: record a failed attempt. Returns the new status (`queued` or `dead`), or
        None if this claim no longer holds the lease."""
        now = self._clock()
        held = self._held(job)
        if job["attempts"] >= self._max_attempts:
            update = await self._jobs.update_one(
                held, {"$set": {"status": "dead", "lease_owner": None, "lease_expires_at": None}}
            )
            return "dead" if update.matched_count == 1 else None
        update = await self._jobs.update_one(
            held,
            {
                "$set": {
                    "status": "queued",
                    "lease_owner": None,
                    "lease_expires_at": None,
                    "run_after": now + timedelta(seconds=RETRY_BACKOFF_SECONDS * job["attempts"]),
                }
            },
        )
        return "queued" if update.matched_count == 1 else None

    async def run_one(self, handler: Handler) -> RunOutcome | None:
        """Claim one job and run `handler` on it under a heartbeat. Returns None when nothing was
        claimable, else the job id and how the attempt ended:
        - `done`: handler returned and the result was stored;
        - `queued` / `dead`: handler raised; the attempt is recorded as failed;
        - `lease_lost`: the lease was lost (heartbeat refused, or complete/fail fenced off); the
          handler is cancelled so it does not keep running beside the new holder.
        Cancellation of run_one (a kill) propagates and leaves the lease to expire, so another
        worker reclaims the job (REQ-ARCH-011)."""
        job = await self.claim()
        if job is None:
            return None
        work = asyncio.ensure_future(handler(job))
        beat = asyncio.create_task(self.heartbeat_loop(job))
        try:
            await asyncio.wait({work, beat}, return_when=asyncio.FIRST_COMPLETED)
            if not work.done():  # heartbeat ended: lease lost
                return RunOutcome(job["_id"], "lease_lost")
            error = work.exception()
            if error is None:
                stored = await self.complete(job, work.result())
                return RunOutcome(job["_id"], "done" if stored else "lease_lost")
            log.warning("job %s attempt %s failed", job["_id"], job["attempts"], exc_info=error)
            status = await self.fail(job)
            return RunOutcome(job["_id"], status or "lease_lost")
        finally:
            for task in (work, beat):
                task.cancel()
            await asyncio.gather(work, beat, return_exceptions=True)
