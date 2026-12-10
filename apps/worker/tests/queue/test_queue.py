"""Lease-based job queue tests (T053)."""

from __future__ import annotations

import asyncio
import inspect
from datetime import timedelta
from typing import Any

import pytest
from bson import ObjectId
from drydock_worker import queue as queue_module
from drydock_worker.queue import JobQueue, RunOutcome
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from .conftest import MONGO_URL, FakeClock


async def _add_job(db: AsyncDatabase, clock: FakeClock, **fields: Any) -> ObjectId:
    doc = {
        "type": "scan",
        "owner_id": ObjectId(),
        "payload": {"scan_id": ObjectId()},
        "status": "queued",
        "attempts": 0,
        "lease_owner": None,
        "lease_expires_at": None,
        "run_after": clock(),
        "result": None,
        "created_at": clock(),
        **fields,
    }
    return (await db.jobs.insert_one(doc)).inserted_id


def test_claim_is_one_atomic_find_one_and_update() -> None:
    """REQ-ARCH-008: claim is a single find_one_and_update, never a read followed by a write."""
    source = inspect.getsource(JobQueue.claim)
    assert source.count("find_one_and_update") == 1
    assert ".find_one(" not in source and "update_one" not in source


async def test_claim_sets_lease_and_counts_the_attempt(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-008, REQ-ARCH-009: a claimed job is running, leased to the worker for 30 s, and
    its attempt is counted."""
    jid = await _add_job(db, clock)
    job = await JobQueue(db, worker_id="w1", clock=clock).claim()
    assert job is not None and job["_id"] == jid
    assert job["status"] == "running" and job["lease_owner"] == "w1" and job["attempts"] == 1
    assert job["lease_expires_at"] == clock() + timedelta(seconds=30)


async def test_jobs_not_yet_due_are_not_claimed(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-008: only queued jobs with run_after <= now are claimable."""
    await _add_job(db, clock, run_after=clock() + timedelta(seconds=5))
    q = JobQueue(db, worker_id="w1", clock=clock)
    assert await q.claim() is None
    clock.advance(5)
    assert await q.claim() is not None


async def test_eight_claimers_twenty_jobs_each_claimed_exactly_once(
    db: AsyncDatabase, clock: FakeClock
) -> None:
    """REQ-ARCH-008: 8 concurrent claimers (each with its own client) against 20 jobs; every job is
    claimed exactly once and no two workers hold the same job."""
    ids = {await _add_job(db, clock) for _ in range(20)}
    clients = [AsyncMongoClient(MONGO_URL, tz_aware=True) for _ in range(8)]
    try:

        async def claimer(i: int) -> list[ObjectId]:
            q = JobQueue(clients[i][db.name], worker_id=f"w{i}", clock=clock)
            got: list[ObjectId] = []
            while (job := await q.claim()) is not None:
                got.append(job["_id"])
            return got

        results = await asyncio.gather(*(claimer(i) for i in range(8)))
    finally:
        for c in clients:
            await c.close()
    claimed = [jid for r in results for jid in r]
    assert len(claimed) == 20
    assert set(claimed) == ids
    owners = {doc["_id"]: doc["lease_owner"] async for doc in db.jobs.find()}
    for i, r in enumerate(results):
        assert all(owners[jid] == f"w{i}" for jid in r)


async def test_heartbeat_extends_lease_and_expired_lease_is_reclaimed(
    db: AsyncDatabase, clock: FakeClock
) -> None:
    """REQ-ARCH-009: a heartbeat extends the lease to now + 30 s; with the heartbeat paused, the
    job is reclaimed by another worker only after the 30 s lease expires."""
    await _add_job(db, clock)
    w1 = JobQueue(db, worker_id="w1", clock=clock)
    w2 = JobQueue(db, worker_id="w2", clock=clock)
    job = await w1.claim()
    assert job is not None

    clock.advance(10)
    assert await w1.heartbeat(job) is True
    doc = await db.jobs.find_one({"_id": job["_id"]})
    assert doc is not None and doc["lease_expires_at"] == clock() + timedelta(seconds=30)

    clock.advance(29)  # heartbeat paused: lease not yet expired
    assert await w2.claim() is None
    clock.advance(2)  # 31 s since the last heartbeat
    reclaimed = await w2.claim()
    assert reclaimed is not None and reclaimed["_id"] == job["_id"]
    assert reclaimed["lease_owner"] == "w2" and reclaimed["attempts"] == 2

    # The old holder is fenced off: its heartbeat and completion no longer apply.
    assert await w1.heartbeat(job) is False
    assert await w1.complete(job, {"outcome": "stale"}) is False
    assert await w2.complete(reclaimed, {"outcome": "ok"}) is True
    doc = await db.jobs.find_one({"_id": job["_id"]})
    assert doc is not None and doc["status"] == "done" and doc["result"] == {"outcome": "ok"}


async def test_heartbeat_loop_runs_every_ten_seconds(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-009: the heartbeat loop sleeps 10 s between beats and keeps the lease alive."""
    await _add_job(db, clock)
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock.advance(seconds)
        if len(sleeps) >= 3:
            raise asyncio.CancelledError

    q = JobQueue(db, worker_id="w1", clock=clock, sleep=fake_sleep)
    job = await q.claim()
    assert job is not None
    with pytest.raises(asyncio.CancelledError):
        await q.heartbeat_loop(job)
    assert sleeps == [10, 10, 10]
    doc = await db.jobs.find_one({"_id": job["_id"]})
    assert doc is not None and doc["lease_expires_at"] == clock() - timedelta(seconds=10) + (
        timedelta(seconds=30)
    )


async def test_three_failed_attempts_make_the_job_dead(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-010: after 3 failed attempts the job is dead and never claimed again."""
    jid = await _add_job(db, clock)
    q = JobQueue(db, worker_id="w1", clock=clock)
    statuses = []
    for _ in range(3):
        job = await q.claim()
        assert job is not None and job["_id"] == jid
        statuses.append(await q.fail(job))
        clock.advance(3600)
    assert statuses == ["queued", "queued", "dead"]
    assert await q.claim() is None
    doc = await db.jobs.find_one({"_id": jid})
    assert doc is not None and doc["status"] == "dead" and doc["attempts"] == 3
    assert doc["lease_owner"] is None


async def test_job_whose_third_attempt_crashed_becomes_dead(
    db: AsyncDatabase, clock: FakeClock
) -> None:
    """REQ-ARCH-010: a lease that expires on the 3rd attempt is not reclaimed; the job is dead."""
    jid = await _add_job(db, clock)
    q = JobQueue(db, worker_id="w1", clock=clock)
    for _ in range(3):
        assert await q.claim() is not None  # each attempt crashes: no complete, no fail
        clock.advance(31)
    assert await q.claim() is None
    doc = await db.jobs.find_one({"_id": jid})
    assert doc is not None and doc["status"] == "dead" and doc["attempts"] == 3


async def test_dead_jobs_are_never_claimed(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-010: a job already marked dead is ignored, even if its run_after is due."""
    await _add_job(db, clock, status="dead", attempts=3)
    assert await JobQueue(db, worker_id="w1", clock=clock).claim() is None


async def test_run_one_completes_and_records_result(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-008: run_one claims a job, runs the handler and stores its result."""
    jid = await _add_job(db, clock)

    async def handler(job: dict[str, Any]) -> dict[str, Any]:
        return {"outcome": "ok", "job": str(job["_id"])}

    q = JobQueue(db, worker_id="w1", clock=clock)
    assert await q.run_one(handler) == RunOutcome(jid, "done")
    doc = await db.jobs.find_one({"_id": jid})
    assert doc is not None and doc["status"] == "done" and doc["result"]["outcome"] == "ok"
    assert doc["lease_owner"] is None and doc["lease_expires_at"] is None
    assert await q.run_one(handler) is None


async def test_run_one_handler_error_requeues(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-010: a handler exception counts as a failed attempt and requeues the job."""
    jid = await _add_job(db, clock)

    async def handler(job: dict[str, Any]) -> None:
        raise RuntimeError("stage failed")

    outcome = await JobQueue(db, worker_id="w1", clock=clock).run_one(handler)
    assert outcome == RunOutcome(jid, "queued")
    doc = await db.jobs.find_one({"_id": jid})
    assert doc is not None and doc["status"] == "queued" and doc["attempts"] == 1


async def test_crash_mid_stage_then_reclaim_reaches_the_same_final_state(
    db: AsyncDatabase, clock: FakeClock
) -> None:
    """REQ-ARCH-011: a worker killed mid-stage leaves its lease to expire; another worker reclaims
    the job and, because stages are idempotent, the final state equals an uninterrupted run."""
    stages = ["fetch", "index", "static", "report"]

    def make_handler(crash_after: str | None):
        async def handler(job: dict[str, Any]) -> dict[str, Any]:
            for stage in stages:
                # Idempotent stage write: keyed by (scan, stage), so a rerun overwrites.
                await db.stage_results.update_one(
                    {"scan_id": job["payload"]["scan_id"], "stage": stage},
                    {"$set": {"value": f"{stage}-done"}},
                    upsert=True,
                )
                if stage == crash_after:
                    await asyncio.Event().wait()  # hangs until the worker is killed
            return {"outcome": "ok"}

        return handler

    async def final_state(jid: ObjectId) -> tuple[Any, list[Any]]:
        job = await db.jobs.find_one({"_id": jid})
        assert job is not None
        rows = await db.stage_results.find(
            {"scan_id": job["payload"]["scan_id"]}, {"_id": 0, "scan_id": 0}
        ).to_list()
        return (job["status"], job["result"]), sorted(rows, key=lambda r: r["stage"])

    crashed = await _add_job(db, clock)
    victim = JobQueue(db, worker_id="victim", clock=clock)
    task = asyncio.create_task(victim.run_one(make_handler(crash_after="index")))

    async def wait_for_index_stage() -> None:
        while await db.stage_results.count_documents({"stage": "index"}) == 0:
            await asyncio.sleep(0.01)

    await asyncio.wait_for(wait_for_index_stage(), timeout=10)
    task.cancel()  # kill the worker mid-stage
    with pytest.raises(asyncio.CancelledError):
        await task
    doc = await db.jobs.find_one({"_id": crashed})
    assert doc is not None and doc["status"] == "running"  # lease left behind

    clock.advance(31)
    rescuer = JobQueue(db, worker_id="rescuer", clock=clock)
    assert await rescuer.run_one(make_handler(crash_after=None)) == (crashed, "done")

    clean = await _add_job(db, clock)
    assert await rescuer.run_one(make_handler(crash_after=None)) == (clean, "done")

    (crashed_status, crashed_rows), (clean_status, clean_rows) = (
        await final_state(crashed),
        await final_state(clean),
    )
    assert crashed_status == clean_status == ("done", {"outcome": "ok"})
    assert crashed_rows == clean_rows
    assert len(crashed_rows) == len(stages)


def test_lease_and_heartbeat_constants() -> None:
    """REQ-ARCH-009, REQ-ARCH-010: 30 s lease, 10 s heartbeat, 3 attempts."""
    assert queue_module.LEASE_SECONDS == 30
    assert queue_module.HEARTBEAT_SECONDS == 10
    assert queue_module.MAX_ATTEMPTS == 3


async def test_same_worker_id_reclaim_fences_off_the_stale_attempt(
    db: AsyncDatabase, clock: FakeClock
) -> None:
    """REQ-ARCH-008: fencing is per claim, not per worker_id. If the same worker_id reclaims an
    expired job, the stalled first attempt can no longer heartbeat, complete or fail it."""
    jid = await _add_job(db, clock)
    q = JobQueue(db, worker_id="w1", clock=clock)
    first = await q.claim()
    clock.advance(31)
    second = await q.claim()
    assert first is not None and second is not None and second["_id"] == jid
    assert await q.heartbeat(first) is False
    assert await q.complete(first, {"outcome": "stale"}) is False
    assert await q.fail(first) is None
    assert await q.complete(second, {"outcome": "ok"}) is True
    doc = await db.jobs.find_one({"_id": jid})
    assert doc is not None and doc["result"] == {"outcome": "ok"}


async def test_lost_lease_cancels_the_handler(db: AsyncDatabase, clock: FakeClock) -> None:
    """REQ-ARCH-008: when a heartbeat finds the lease taken by another worker, run_one cancels its
    handler, so two workers never run the same job side by side."""
    jid = await _add_job(db, clock)
    thief = JobQueue(db, worker_id="thief", clock=clock)
    cancelled = asyncio.Event()

    async def stalled_sleep(seconds: float) -> None:
        clock.advance(31)  # the heartbeat stalled past the lease
        assert await thief.claim() is not None

    async def handler(job: dict[str, Any]) -> None:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.set()
            raise

    q = JobQueue(db, worker_id="w1", clock=clock, sleep=stalled_sleep)
    outcome = await asyncio.wait_for(q.run_one(handler), timeout=10)
    assert outcome == RunOutcome(jid, "lease_lost")
    assert cancelled.is_set()
    doc = await db.jobs.find_one({"_id": jid})
    assert doc is not None and doc["lease_owner"] == "thief" and doc["status"] == "running"


async def test_transient_heartbeat_error_does_not_stop_heartbeating(
    db: AsyncDatabase, clock: FakeClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-ARCH-009: one failed heartbeat write is retried at the next beat instead of letting the
    lease lapse."""
    from pymongo.errors import AutoReconnect

    await _add_job(db, clock)
    beats: list[str] = []

    async def fake_sleep(seconds: float) -> None:
        clock.advance(seconds)
        if len(beats) >= 3:
            raise asyncio.CancelledError

    q = JobQueue(db, worker_id="w1", clock=clock, sleep=fake_sleep)
    job = await q.claim()
    assert job is not None
    real = q.heartbeat

    async def flaky(j: dict[str, Any]) -> bool:
        if not beats:
            beats.append("error")
            raise AutoReconnect("blip")
        beats.append("ok")
        return await real(j)

    monkeypatch.setattr(q, "heartbeat", flaky)
    with pytest.raises(asyncio.CancelledError):
        await q.heartbeat_loop(job)
    assert beats == ["error", "ok", "ok"]
    doc = await db.jobs.find_one({"_id": job["_id"]})
    assert doc is not None and doc["lease_expires_at"] == clock() - timedelta(seconds=10) + (
        timedelta(seconds=30)
    )
