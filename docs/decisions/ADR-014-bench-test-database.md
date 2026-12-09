# ADR-014 — `mongomock-motor` for bench tests, with a defined fallback to an isolated Mongo container

**Status:** Accepted, with an open verification (T033) · **Source:** seed §15 row 014, §9.1, §2

## Context
Eval containers must run with `--network none`, so the bench's test database has to be in-process. The seed names `mongomock-motor`.

Research during Step 2 found a mismatch. `mongomock-motor` is a best-effort mock of Motor's `AsyncIOMotorClient`. The application uses PyMongo's native async API (`AsyncMongoClient`), because Motor is deprecated (seed §2).

## Decision
- Bench tests use an in-memory database behind the repository interface. The first choice is `mongomock-motor`, as the seed specifies.
- Acceptance test T033 decides. If the bench suite cannot pass on the in-memory fake through the repository interface that targets PyMongo's async API, the fallback is used: a Mongo service container on an internal Docker network with no egress (REQ-EVAL-032).
- Whichever path is taken, this ADR is updated with the result and the reason.

## Alternatives considered
- Fallback only: simpler, but gives up the in-process benefit for every eval run.
- Writing a PyMongo-compatible fake in-house: more code to own than the benchmark is worth.

## Consequences
- A possible gap between the Motor-shaped mock and the PyMongo async client. The repository layer is the place to close it.
- Eval runtime may increase if the fallback is used.
