# ADR-014 — `mongomock-motor` for vulnshop tests, with a defined fallback to an isolated Mongo container

**Status:** Accepted (amended after review; confirmed by the T033 acceptance run, see "Acceptance result") · **Source:** seed §15 row 014, §9.1, §2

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

## Acceptance result (T033, 2026-12-10)
**Accepted: the primary path holds. The REQ-EVAL-032 fallback is not needed.**

Evidence, with mongomock-motor 0.0.36 (mongomock 4.3.0) over Motor 3.7.1, Python 3.12:
- `bench/vulnshop/db.py` uses `AsyncIOMotorClient`. The suite swaps in `AsyncMongoMockClient` through `db.set_client`, so the app code does not change.
- `bench/vulnshop/tests/test_db_backend.py`: 5 passed.
  - **Drivers:** the app's default client is Motor's; the suite's client is mongomock-motor's.
  - **Query shapes:** every query shape vulnshop's routes use gives the result MongoDB documents (asserted in the tests, not compared against a live mongod):
    - exclusion and inclusion projections
    - `find().to_list`
    - `update_one` with `$set`, `$unset` and `$inc`, and `matched_count`
    - `delete_one` and `deleted_count`
    - `count_documents`
  - **Exploit operators:** the `$ne` queries the NoSQL-injection exploit tests send match the documents MongoDB would match.
  - **No server needed:** a full register, login and order flow, and a fresh `AsyncMongoMockClient` on its own, both work while `socket.socket.connect` is refused and recorded for every non-loopback address, and for port 27017 even on loopback. That is the path PyMongo, and so Motor, uses to reach a server. No such connection was attempted. Loopback stays open, as it does under `--network none` (asyncio's self-pipe needs it on Windows). Scope: connections through other paths (asyncio Proactor `ConnectEx`, `connect_ex`, C extensions) are not intercepted, so this shows that the database driver touches no server. It does not show that the process makes no connection at all. Eval containers enforce the latter with `--network none` (REQ-EVAL-015).
- **vulnshop:** `pytest tests/` gives 21 passed (16 P2P + 5 backend) and 15 failed. The 15 failures are the F2P exploit tests, which must fail on the vulnerable app.
- **vulnshop-clean:** `pytest tests/` gives 33 passed (16 P2P + 15 F2P + 2 twin-layout).
- **Harness (T031):** each of the 15 minimal fixes, applied alone, flips exactly its own exploit test on mongomock-motor.

Re-run `make test-bench-db` when mongomock-motor or Motor is upgraded. It runs the backend tests, vulnshop's functional suite and the whole clean twin (21 + 33 passed at acceptance). vulnshop's exploit tests are left out because they fail on vulnshop by design. If a query shape stops matching MongoDB, switch to the fallback (REQ-EVAL-032) and record it here.
