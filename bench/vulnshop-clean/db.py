"""Database access for vulnshop.

vulnshop talks to MongoDB through Motor on purpose: the bench test suite swaps the client for
mongomock-motor so eval containers can run with no network.
"""

import os

from motor.motor_asyncio import AsyncIOMotorClient

_client = None


def set_client(client) -> None:
    """Replace the Motor client (the test suite passes a mongomock-motor client here)."""
    global _client
    _client = client


def get_client():
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    return _client


def get_db():
    return get_client()[os.environ.get("DB_NAME", "vulnshop")]
