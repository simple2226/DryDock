# T059 — Findings API: dismiss and verify-live
Status: todo
Spec: specs/08-api-web-ops.md (REQ-API-004); specs/00-product.md (REQ-PRD-008, REQ-PRD-010)
Depends on: T004, T050, T051, T053
Track: platform
Model/effort: opus/medium
Touches: apps/api/drydock_api/routes/findings.py, apps/api/tests/findings/

## Goal
Dismiss a finding with a reason, and queue a live re-check. The lifecycle transitions are enforced here.

## Acceptance
- [ ] `POST /findings/{id}/dismiss` requires `reason` (min 3 chars); missing → 422 (REQ-API-004)
- [ ] `verify-live` queues a `live_check` job; `FIXED_LIVE` is set only when the check passes (REQ-PRD-010)
- [ ] Transitions outside the diagram return 409 (REQ-PRD-008)
- [ ] Fix on a `PATCH_FAILED` finding returns 409 (REQ-API-004)
- [ ] Owner-scoped (REQ-SEC-006)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k findings`

## Out of scope
- The fix endpoint (T075).
