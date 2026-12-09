"""Mongo client wrapper (REQ-ARCH-013): PyMongo's native async API, never motor."""

from __future__ import annotations

from typing import Any

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

DEFAULT_DATABASE = "drydock"


def create_client(url: str, **kwargs: Any) -> AsyncMongoClient:
    """Build the process-wide client. It connects lazily on the first operation.

    Datetimes come back timezone-aware (UTC) so comparisons with `datetime.now(UTC)` work.
    """
    kwargs.setdefault("tz_aware", True)
    return AsyncMongoClient(url, **kwargs)


def get_database(client: AsyncMongoClient) -> AsyncDatabase:
    """The database named in the connection URL, or `drydock` when the URL names none."""
    return client.get_default_database(default=DEFAULT_DATABASE)
