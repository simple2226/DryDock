# T061 — Correlate stage (confirmed vs likely)
Status: todo
Spec: specs/00-product.md (REQ-PRD-004); seed §3.1 step 6
Depends on: T004, T056
Track: platform
Model/effort: opus/medium
Touches: apps/worker/drydock_worker/stages/correlate.py, apps/worker/tests/stages/test_correlate.py

## Goal
Mark a static finding `confirmed` when a live result matches its rule and route; otherwise `likely`.

## Acceptance
- [ ] A static finding with a matching live result (same rule and route) → `status = confirmed` (REQ-PRD-004)
- [ ] Otherwise → `status = likely` (REQ-PRD-004)
- [ ] With no `live_url`, every finding is `likely` (REQ-PRD-005)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k correlate`

## Out of scope
- Triage (T076).
