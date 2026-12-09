# Progress

## Current phase
Spec phase complete (Steps 1–5). Next: Wave 0 tasks (T001, T005), then T002–T004 to tag `contracts-v1`.

## Done
- [x] Step 1 — repo bootstrap
- [x] Seed amendment — user-code triage uses Claude Haiku 5.5; Gemini only on ShipBench (`docs(seed)` commit)
- [x] Step 1 (seed contradiction check) — one contradiction found and resolved (triage on free tier vs free-tier ban), see ADR-011 and ADR-012
- [x] Step 2 — specs `00`–`08` and `02-contracts/` (commit `docs(specs): v1`)
- [x] Step 3 — ADR-001 to ADR-015 (commit `docs(adr): 001-015`)
- [x] Step 4 — 84 task files, index and waves in `specs/tasks/README.md` (commit `docs(tasks): v1`)

## Spec counts
- REQs defined: 173 (PRD 15, ARCH 15, ENG 25, DSL 12, AGT 31, EVAL 32, SEC 14, API 11, WEB 11, OPS 7)
- Every REQ cited by a task exists in the specs (checked by script; 168 cited, 0 undefined)
- Tasks: 84 (engine 20, platform 14, ops 13, bench 10, agents 7, evals 8, web 8). Dependency depth: 15 waves (0–14)

## In progress
- Nothing. Spec phase is closed; implementation starts at Wave 0.

## Blocked / open questions
- **Bench database (T033, ADR-014):** `mongomock-motor` mocks Motor's client, but the app uses PyMongo's `AsyncMongoClient`. Acceptance decides; fallback is a Mongo container with no egress.
- **LangGraph checkpointer class name (T073):** `langgraph-checkpoint-mongodb` is not verified against an installed package. Confirm before coding.
- **DD-BUNDLE has no mutation template** (REQ-EVAL-008). Seeded cases only. Decide whether to add one.
- **Status vs lifecycle:** `Finding.status` (`likely|confirmed|dismissed`, classification) and `Finding.state` (lifecycle) are separate fields. Documented in `02-contracts/mongo-schemas.md`; flagged here because the seed uses "dismissed" in both.
- **Deadline:** Thursday 10 December 2026, 23:59 IST. One day from when the spec phase closed. Seed "build order when time is tight" applies: extra rules (T027–T029), DD-HEADERS/DOCS (T023) and triage (T076) come last.

## Assumptions made in the spec phase (not in the seed)
- `llm_calls` TTL of 90 days (REQ-OPS-007). Seed names only the index.
- Fix jobs store their patch in `jobs.result`. Seed does not name where patches are stored.
- Interrupt for approval (REQ-AGT-019) is off by default and enabled per job with `approval: true`.
- Session token and share token are stored hashed; share-token hashing and salting are the spec's choice.
- Rate-limit and quota numbers beyond seed §10 are not added.
- `Idempotency-Key` replays return the same scan id (REQ-API-003); the clamp for page size above 100 is a choice (REQ-API-010).
- Waves are dependency layers computed from the `Depends on:` lines, not the seed's "wave 0 = scaffolding + contracts" label. Wave 0 holds only T001; T004 (`contracts-v1`) is in wave 2.

## Decisions (one line each, link the ADR)
- Detection is deterministic; LLM only for triage and fixes — [ADR-001](docs/decisions/ADR-001-deterministic-detection.md)
- Closed rule catalog plus declarative DSL; no user code — [ADR-002](docs/decisions/ADR-002-closed-rule-catalog-and-dsl.md)
- Mongo lease queue — [ADR-003](docs/decisions/ADR-003-mongo-lease-queue.md)
- Same-origin cookies via Vercel rewrite — [ADR-004](docs/decisions/ADR-004-same-origin-cookie-sessions.md)
- Polling, not SSE — [ADR-005](docs/decisions/ADR-005-polling-not-sse.md)
- Never execute scanned code in production — [ADR-006](docs/decisions/ADR-006-never-execute-scanned-code.md)
- Verify by rescan and scope checks — [ADR-007](docs/decisions/ADR-007-verify-by-rescan.md)
- Probe only verified domains — [ADR-008](docs/decisions/ADR-008-owner-verified-probing.md)
- OAuth with no repo scope — [ADR-009](docs/decisions/ADR-009-github-oauth-no-repo-scope.md)
- Verified `.patch` delivery — [ADR-010](docs/decisions/ADR-010-verified-patch-delivery.md)
- Model per role: Sonnet 5.5 fixes, Haiku 5.5 user triage, Gemini bench only — [ADR-011](docs/decisions/ADR-011-model-per-role.md)
- AI opt-in; no free tier for user code in production — [ADR-012](docs/decisions/ADR-012-ai-opt-in-and-free-tier-policy.md)
- Holdout and fixture secrets — [ADR-013](docs/decisions/ADR-013-holdout-and-fixture-secrets.md)
- Bench test database — [ADR-014](docs/decisions/ADR-014-bench-test-database.md)
- Railway API and worker, Vercel web — [ADR-015](docs/decisions/ADR-015-railway-vercel-hosting.md)

## Session log
| Date/time (IST) | Session name | Task | Outcome |
|---|---|---|---|
| 2026-12-09 | specs-phase | Steps 1–5: contradiction check, specs v1, ADR 001–015, tasks v1, progress | Spec phase complete; 173 REQs, 84 tasks, 15 waves; triage contradiction resolved |
