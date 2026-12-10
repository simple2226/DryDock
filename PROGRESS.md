# Progress

## Current phase
Wave 0 done and `contracts-v1` tagged (commit `6e272ff`). Next: Wave 1 remaining (T100), then Wave 2 (T102), then Wave 3 tracks (see `specs/tasks/README.md`).

## Done
- [x] Step 1 — repo bootstrap
- [x] Seed amendment — user-code triage uses Claude Haiku 5.5; Gemini only on ShipBench (`docs(seed)` commit)
- [x] Step 1 (seed contradiction check) — one contradiction found and resolved (triage on free tier vs free-tier ban), see ADR-011 and ADR-012
- [x] Step 2 — specs `00`–`08` and `02-contracts/` (commit `docs(specs): v1`)
- [x] Step 3 — ADR-001 to ADR-015 (commit `docs(adr): 001-015`)
- [x] Step 4 — 80 task files, index and waves in `specs/tasks/README.md` (commit `docs(tasks): v1`)
- [x] T001 scaffold and tooling (`aaf97ba`, cross-platform fix `dd099c2`)
- [x] T002 contract schema tests (`fa657ff`)
- [x] T003 OpenAPI contract tests (`a0563a4`)
- [x] T005 CI guards and boundaries (`8823b40`)
- [x] T004 engine type stubs, tag `contracts-v1` (`6e272ff`)

## Spec counts
- REQs defined: 172 (PRD 15, ARCH 15, ENG 25, DSL 12, AGT 30, EVAL 32, SEC 14, API 11, WEB 11, OPS 7). REQ-AGT-019 was removed with the approval interrupt.
- Every REQ cited by a task exists in the specs (167 cited)
- Tasks: 80 (engine 20, platform 14, ops 13, bench 10, agents 7, evals 8, web 8). Dependency layers: 11 (0–10), down from 15 after the dependency review. Critical path: 11 tasks, T001 → T002 → T004 → T030 → T032 → T035 → T036 → T037 → T082 → T083 → T086. MVP: 75 of 80.

## In progress
- Wave 0 is complete. Open items: T100 (Wave 1) and T102 (Wave 2) have not started; the CI `eval-fix` smoke gate from REQ-OPS-005 belongs to T104 (depends on T082); T087 also lists a path-filtered smoke gate, to be consolidated.

## Blocked / open questions
- **Bench database (T033, ADR-014):** resolved in review. vulnshop uses Motor on purpose, so `mongomock-motor` fits. T033 still has to confirm it runs the suite; the fallback is a Mongo container with no egress.
- **LangGraph checkpointer class name (T073):** checked against the installed package (0.5.1): `langgraph-checkpoint-mongodb` ≥0.3 has no `AsyncMongoDBSaver`. Use `from langgraph.checkpoint.mongodb import MongoDBSaver`, which exposes the async methods (`aput`, `aget`, ...).
- **DD-BUNDLE has no mutation template** (REQ-EVAL-008). Seeded cases only. Decide whether to add one.
- **Deadline:** Thursday 10 December 2026, 23:59 IST. One day from when the spec phase closed. Seed "build order when time is tight" applies: extra rules (T027–T029), DD-HEADERS/DOCS (T023) and triage (T076) come last.

## Assumptions made in the spec phase (not in the seed)
- `llm_calls` TTL of 90 days (REQ-OPS-007). Seed names only the index.
- Fix jobs store their patch in `jobs.result`. Seed does not name where patches are stored.
- Session token and share token are stored hashed; share-token hashing and salting are the spec's choice.
- Rate-limit and quota numbers beyond seed §10 are not added.
- `Idempotency-Key` replays return the same scan id (REQ-API-003); page size above 100 is rejected with 422, not clamped (REQ-API-010, ADR-016 item 3).
- Waves are dependency layers computed from the `Depends on:` lines, not the seed's "wave 0 = scaffolding + contracts" label. Wave 0 holds only T001; T004 (`contracts-v1`) is in wave 2.
- Dependency rule (review amendment): a task depends on another only when its code or tests import, call or run that task's implementation or data. Code that targets the contract depends on T004 only. Details and cross-track edges are in `specs/tasks/README.md`.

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
- Bench test database: vulnshop on mongomock-motor (Motor), DryDock on PyMongo — [ADR-014](docs/decisions/ADR-014-bench-test-database.md)
- Spec-phase choices: llm_calls 90-day TTL, patches in jobs.result, page size rejected above 100 (422), status vs state — [ADR-016](docs/decisions/ADR-016-spec-phase-choices.md)
- Railway API and worker, Vercel web — [ADR-015](docs/decisions/ADR-015-railway-vercel-hosting.md)

## Session log
| Date/time (IST) | Session name | Task | Outcome |
|---|---|---|---|
| 2026-12-09 | specs-phase | Steps 1–5: contradiction check, specs v1, ADR 001–015, tasks v1, progress | Spec phase complete; 173 REQs, 80 tasks, 15 waves; triage contradiction resolved |
| 2026-12-09 | build-wave-0 | T001, T002, T003, T005, T004; hooks and CLAUDE.md v1 | Wave 0 done; `contracts-v1` tagged at 6e272ff; pushed main and tag |
