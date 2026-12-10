"""Fixtures for the job queue tests (T053).

Real MongoDB (ADR-014) at `MONGO_URL`, one throwaway database per test. Mongo is pinged once per
session: unreachable means skip locally, fail under CI.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from pymongo import AsyncMongoClient, MongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")


class FakeClock:
    """A settable clock; `advance` moves time forward without sleeping."""

    def __init__(self, start: datetime | None = None) -> None:
        self.now = start or datetime(2026, 12, 10, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


@pytest.fixture(scope="session")
def mongo_unreachable() -> str | None:
    probe: MongoClient = MongoClient(MONGO_URL, serverSelectionTimeoutMS=1000)
    try:
        probe.admin.command("ping")
        return None
    except PyMongoError as exc:  # pragma: no cover - depends on the environment
        if os.environ.get("CI"):
            raise
        return str(exc)
    finally:
        probe.close()


@pytest.fixture
async def client(mongo_unreachable: str | None) -> AsyncIterator[AsyncMongoClient]:
    if mongo_unreachable is not None:  # pragma: no cover - depends on the environment
        pytest.skip(f"MongoDB not reachable at {MONGO_URL}: {mongo_unreachable}")
    mongo: AsyncMongoClient = AsyncMongoClient(MONGO_URL, tz_aware=True)
    yield mongo
    await mongo.close()


@pytest.fixture
async def db(client: AsyncMongoClient) -> AsyncIterator[AsyncDatabase]:
    name = f"drydock_test_{uuid.uuid4().hex[:12]}"
    yield client[name]
    await client.drop_database(name)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()
