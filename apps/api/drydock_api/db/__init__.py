"""Mongo access for the API: client wrapper and the owner-scoped repository layer (T050)."""

from drydock_api.db.client import DEFAULT_DATABASE, create_client, get_database
from drydock_api.db.repositories import (
    FindingsRepository,
    JobsRepository,
    OwnedRepository,
    OwnerScopeError,
    ProjectsRepository,
    RateLimitsRepository,
    ScansRepository,
    SessionsRepository,
    UsersRepository,
    find_scan_by_share_token_hash,
    latest_eval_run,
)

__all__ = [
    "DEFAULT_DATABASE",
    "FindingsRepository",
    "JobsRepository",
    "OwnedRepository",
    "OwnerScopeError",
    "ProjectsRepository",
    "RateLimitsRepository",
    "ScansRepository",
    "SessionsRepository",
    "UsersRepository",
    "create_client",
    "find_scan_by_share_token_hash",
    "get_database",
    "latest_eval_run",
]
