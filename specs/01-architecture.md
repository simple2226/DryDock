# 01 — Architecture (ARCH)

Source: `specs/_seed.md` §2, §3, §7.

## Components
- **Web** — static React + Vite + TypeScript build on Vercel. No server code. Calls `/api/*`, which Vercel rewrites to the API service.
- **API** — FastAPI service on Railway. GitHub OAuth sign-in, server-side sessions, owner-scoped queries, quotas, `Idempotency-Key`, problem+json errors.
- **Worker** — same Docker image as the API, started with the `worker` command. Runs the lease-based job loop: scan pipeline and fix agent.
- **MongoDB Atlas** — system of record and job queue. Collections in `specs/02-contracts/mongo-schemas.md`.
- **Engine** — `packages/engine`. Pure Python: no IO, no network, no LLM calls.
- **Probe** — `packages/probe`. SSRF-safe HTTP client and bounded live checks.
- **Agents** — `apps/worker/agents`. LangGraph fix agent and triage node. See `05-agents.md`.
- **Bench** — `bench/`. ShipBench corpus, labels and mutation tooling. See `06-evals.md`.

## Components and data flow
- **REQ-ARCH-001** — The API never imports the engine, probe or agents. It writes a job document and returns `202`.
  *Verify:* import-linter contract in CI (T005) fails on any `apps/api → packages/engine` import.
- **REQ-ARCH-002** — The worker is the only process that clones repositories, performs live probes and calls LLMs.
  *Verify:* the same import-linter contract forbids those imports in `apps/api`.
- **REQ-ARCH-003** — API and worker are built from one Docker image; the start command selects the role.
  *Verify:* Docker build test in T100 runs both commands and checks exit behaviour.
- **REQ-ARCH-004** — Web reaches the API only through the same-origin `/api/*` path. The web build has no reference to the Railway host.
  *Verify:* `grep` for the Railway host in the built web bundle returns nothing (T101).

## Scan pipeline
Each stage is timed, logged and idempotent per `(scan_id, stage)`.
- **REQ-ARCH-005** — The stages run in this order: `fetch → index → static → bundle → probe → correlate → triage → report`. `bundle` and `probe` may be skipped (see REQ-ARCH-009). `triage` runs only if the project opted in.
  *Verify:* pipeline test asserts the recorded stage sequence for a full and a reduced configuration.
- **REQ-ARCH-006** — Re-running a stage for the same `(scan_id, stage)` produces the same stored result and does not duplicate findings.
  *Verify:* run each stage twice in a test and compare findings collection counts.
- **REQ-ARCH-007** — Each stage writes its duration and status to `scans.stages[]`.
  *Verify:* scan integration test checks every stage has `duration_ms`.

## Job queue
Why: crash-safe without extra infrastructure; this is the agent-harness concern applied to the backend.
- **REQ-ARCH-008** — A worker claims a job with one atomic `find_one_and_update` matching either `{status: queued, run_after ≤ now}` or `{status: running, lease_expires_at < now}`. Two concurrent workers never hold the same job.
  *Verify:* concurrency test starts 8 claimers against 20 jobs and asserts each job is claimed exactly once.
- **REQ-ARCH-009** — The worker heartbeats every 10 s, extending the lease to 30 s. A job whose lease expires is reclaimed.
  *Verify:* test with a paused heartbeat and a clock fake; the job is reclaimed after 30 s.
- **REQ-ARCH-010** — After 3 failed attempts a job becomes `dead`. `dead` jobs are never claimed.
  *Verify:* unit test on the attempts counter.
- **REQ-ARCH-011** — A job's stages are idempotent, so reclaiming a job after a crash is safe.
  *Verify:* crash-injection test kills the worker mid-stage and checks the final scan equals an uninterrupted run.

## Stack constraints (from seed §2)
- **REQ-ARCH-012** — Python 3.12, `uv`, `ruff`, `pyright`, `pytest`.
  *Verify:* `make check` runs all four and exits 0.
- **REQ-ARCH-013** — DryDock's product code (`apps/api`, `apps/worker`, `packages/engine`, `packages/probe`, `packages/common`) uses PyMongo's native async API (`AsyncMongoClient`, from `pymongo`) and does not depend on `motor`. The bench dependency group is the only place `motor` (via `mongomock-motor`) may appear.
  *Why:* Motor is deprecated in favour of PyMongo's native async API (seed §2). Vulnshop uses Motor on purpose (06-evals REQ-EVAL-031). Verified against PyMongo's async API docs: client is `AsyncMongoClient`, connection is `await client.aconnect()` or lazy on first operation.
  *Verify:* `uv tree --package drydock-api` (and the same for each product package) contains no `motor` (CI check in T005).
- **REQ-ARCH-014** — Progress is delivered by polling every 2 s. No server-sent events.
  *Why:* SSE through rewrites and proxies is fragile (seed §2).
  *Verify:* web test asserts a 2 s poll interval and that no `EventSource` is constructed.
- **REQ-ARCH-015** — Rate limiting uses fixed-window counters in a `rate_limits` collection with a TTL index.
  *Verify:* index exists in the migration test (T050).

## Non-goals
- Redis, SQS or Celery (ADR-003; reconsidered at scale only).
- Multi-region deployment, horizontal autoscaling policy, or a message bus.
- Any service other than API, worker, Mongo and the static web host.
