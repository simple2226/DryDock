"""Fixtures for the Mongo layer tests (T050).

Tests run against a real MongoDB (ADR-014): `MONGO_URL`, default `mongodb://localhost:27017`.
Each test gets its own throwaway database, dropped afterwards. When Mongo is unreachable the
tests are skipped locally, but fail under CI (`CI` set) so a missing service is never silent.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator

import pytest
from drydock_api.db import create_client
from pymongo import AsyncMongoClient, MongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")


@pytest.fixture(scope="session")
def mongo_unreachable() -> str | None:
    """Ping Mongo once per session (keeps check-fast under 30 s when Mongo is down, REQ-OPS-008).
    Returns the error text, or None when Mongo answers. Under CI an unreachable Mongo fails."""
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
    mongo = create_client(MONGO_URL, serverSelectionTimeoutMS=1500)
    yield mongo
    await mongo.close()


@pytest.fixture
async def db(client: AsyncMongoClient) -> AsyncIterator[AsyncDatabase]:
    name = f"drydock_test_{uuid.uuid4().hex[:12]}"
    database = client[name]
    yield database
    await client.drop_database(name)
