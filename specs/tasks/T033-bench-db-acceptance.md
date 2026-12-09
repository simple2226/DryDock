# T033 — Bench database acceptance and the ADR-014 decision
Spec: specs/06-evals.md (REQ-EVAL-031, REQ-EVAL-032); docs/decisions/ADR-014-bench-test-database.md
Depends on: T031, T050
Track: bench
Model/effort: sonnet/medium
Touches: bench/db/, docs/decisions/ADR-014-bench-test-database.md, PROGRESS.md

## Goal
Decide the bench database path by test. The bench suite must pass on the chosen in-memory fake behind the repository interface, which targets PyMongo's async API. If it cannot, switch to the fallback and record the result.

## Acceptance
- [ ] The repository interface uses `AsyncMongoClient` methods (REQ-EVAL-031, REQ-ARCH-013)
- [ ] The full vulnshop suite runs against the in-memory fake, or the fallback is configured (REQ-EVAL-031)
- [ ] If the fake fails, the fallback is a Mongo service container on an internal Docker network with no egress (REQ-EVAL-032)
- [ ] ADR-014 is updated with the path taken and the evidence (REQ-EVAL-031)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-bench-db && grep -E "Accepted|Fallback" docs/decisions/ADR-014-bench-test-database.md`

## Out of scope
- Eval containers (T082).
