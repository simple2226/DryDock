# ADR-014 — `mongomock-motor` for vulnshop tests, with a defined fallback to an isolated Mongo container

**Status:** Accepted (amended after review; the acceptance run in T033 still has to confirm it) · **Source:** seed §15 row 014, §9.1, §2

## Context
Eval containers must run with `--network none`, so vulnshop's test database has to be in-process. The seed names `mongomock-motor`.

Two drivers are in play, and they are different on purpose:
- **vulnshop** is the benchmark app. It deliberately uses Motor (`AsyncIOMotorClient`), because Emergent-generated apps use Motor. `mongomock-motor` is a mock of exactly that client, so it fits.
- **DryDock's own code** uses PyMongo's native async API (`AsyncMongoClient`), because Motor is deprecated (seed §2, REQ-ARCH-013).

## Decision
- vulnshop's tests run on `mongomock-motor` through its Motor client (REQ-EVAL-031).
- T033 confirms this. If the vulnshop suite fails on `mongomock-motor`, the fallback applies: a Mongo service container on an internal Docker network with no egress (REQ-EVAL-032). ADR-014 is then updated with the evidence.
- DryDock's own tests (`apps/api`, `apps/worker`, `packages/*`) are not run in eval containers. They use a real MongoDB service container in CI. This is a choice made in the spec phase; it avoids writing a PyMongo fake.

## Alternatives considered
- A PyMongo-compatible in-memory fake for vulnshop: vulnshop does not use PyMongo, so this is the wrong target.
- Mongo container for every eval trial: works, but costs runtime and needs network isolation work in every trial.
- Fallback only: simpler, but gives up the in-process benefit for every eval run.

## Consequences
- Two Mongo test strategies: in-memory for the bench, a service container in CI for DryDock itself.
- If `mongomock-motor` cannot match vulnshop's queries, the fallback raises eval runtime. The report says which path was taken.
