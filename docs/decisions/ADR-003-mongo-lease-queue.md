# ADR-003 — Mongo-backed lease job queue instead of Redis/Celery

**Status:** Accepted · **Source:** seed §15 row 003, §2, §3.2

## Context
Scans and fix jobs need a queue with retries and crash recovery. The app already uses MongoDB.

## Decision
A `jobs` collection with atomic `find_one_and_update` leases, a 30 s lease renewed every 10 s, and a 3-attempt limit before `dead`. Specified in `01-architecture.md` REQ-ARCH-008 to REQ-ARCH-011.

**Why:** crash-safe without extra infrastructure; atomic leases make it crash-safe; explainable line by line.

## Alternatives considered
- Redis or Celery: an extra service to run and monitor for a single-digit number of users.
- Cloud queue (SQS): adds an AWS dependency to a Railway/Vercel deployment.

## Consequences
- Throughput is limited to what Mongo can serve for claims. Acceptable at MVP scale.
- At scale, the queue moves to Redis or SQS behind the same claim interface.
