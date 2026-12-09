# T053 — Lease-based job queue
Status: todo
Spec: specs/01-architecture.md (REQ-ARCH-008, REQ-ARCH-009, REQ-ARCH-010, REQ-ARCH-011); docs/decisions/ADR-003-mongo-lease-queue.md
Depends on: T004, T050
Track: platform
Model/effort: opus/medium
Touches: apps/worker/drydock_worker/queue.py, apps/worker/tests/queue/

## Goal
Implement claim, heartbeat, reclaim and dead-letter on the `jobs` collection.

## Acceptance
- [ ] Claim is one atomic `find_one_and_update` on queued-and-due or expired-lease jobs (REQ-ARCH-008)
- [ ] Concurrency test: 8 claimers, 20 jobs, each claimed exactly once (REQ-ARCH-008)
- [ ] Heartbeat every 10 s extends the lease to 30 s; an expired lease is reclaimed (REQ-ARCH-009)
- [ ] After 3 attempts the job is `dead` and never claimed again (REQ-ARCH-010)
- [ ] Crash-injection: a job reclaimed after a kill is processed to the same final state (REQ-ARCH-011)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k queue`

## Out of scope
- Pipeline stages (T055 to T062).
