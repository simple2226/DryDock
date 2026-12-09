# T050 — Mongo client, repositories and index migrations
Status: done
Spec: specs/02-contracts/mongo-schemas.md; specs/01-architecture.md (REQ-ARCH-013, REQ-ARCH-015); specs/08-api-web-ops.md (REQ-OPS-007)
Depends on: T004
Track: platform
Model/effort: opus/medium
Touches: apps/api/drydock_api/db/, apps/api/drydock_api/migrations/, apps/api/tests/db/

## Goal
Create the PyMongo async client wrapper, a repository layer that every query passes through (owner scoping lives here), and an idempotent migration that creates every index in `mongo-schemas.md`.

## Acceptance
- [x] Client is `AsyncMongoClient` from `pymongo`; no `motor` import (REQ-ARCH-013)
- [x] Every index in `mongo-schemas.md` is created by the migration, including the TTL indexes for `sessions`, `rate_limits` and `llm_calls` (REQ-ARCH-015, REQ-OPS-007)
- [x] Running the migration twice changes nothing (idempotent)
- [x] Repository methods require an `owner_id` argument, except the public-read helpers (REQ-API-011)
- [x] Tests cite the REQ ids they prove

## Check
`uv run pytest -k db` (the original `make test -k db` does not work: make consumes `-k` itself)

## Out of scope
- Business logic on top of repositories.
