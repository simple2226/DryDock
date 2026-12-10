# T033 — vulnshop database acceptance on mongomock-motor
Status: done
Spec: specs/06-evals.md (REQ-EVAL-031, REQ-EVAL-032); docs/decisions/ADR-014-bench-test-database.md
Depends on: T004, T031
Track: bench
Model/effort: sonnet/medium
Touches: bench/vulnshop/db.py, bench/vulnshop/tests/test_db_backend.py, docs/decisions/ADR-014-bench-test-database.md, PROGRESS.md, Makefile (test-bench-db: the Check calls this target and it did not exist)

## Goal
Confirm the vulnshop suite runs on `mongomock-motor` through the Motor client that vulnshop uses. If it cannot, switch to the fallback and record the result.

## Acceptance
- [x] vulnshop's database layer uses `AsyncIOMotorClient` (vulnshop uses Motor on purpose; REQ-EVAL-031)
- [x] The full vulnshop suite passes with `mongomock-motor` as the Motor backend (REQ-EVAL-031)
- [x] If the suite fails on `mongomock-motor`, the fallback is configured: a Mongo service container on an internal Docker network with no egress (REQ-EVAL-032) — not needed: the suite passes, ADR-014 records the primary path
- [x] ADR-014 is updated with the path taken and the evidence (REQ-EVAL-031)
- [x] Tests cite the REQ ids they prove

## Check
`make test-bench-db && grep -E "Accepted|Fallback" docs/decisions/ADR-014-bench-test-database.md`

## Out of scope
- DryDock's own database layer (PyMongo, T050).
- Eval containers (T082).
