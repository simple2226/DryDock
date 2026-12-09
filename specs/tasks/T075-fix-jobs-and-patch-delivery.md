# T075 — Fix job endpoints and patch delivery
Status: todo
Spec: specs/00-product.md (REQ-PRD-006, REQ-PRD-007); specs/08-api-web-ops.md (REQ-API-004, REQ-API-005)
Depends on: T004, T050, T051, T053, T058, T073
Track: agents
Model/effort: opus/high
Touches: apps/api/drydock_api/routes/fix.py, apps/api/tests/fix/

## Goal
Queue fix jobs from the API, expose their status, and serve a verified patch as a `.patch` download. No code path writes to a GitHub repository.

## Acceptance
- [ ] `POST /findings/{id}/fix` returns 202 with `Idempotency-Key`; fix quota 20 per day (REQ-API-004, REQ-SEC-010)
- [ ] `GET /fix-jobs/{id}` is owner-scoped (REQ-API-005)
- [ ] `GET /fix-jobs/{id}/patch` is served only when `outcome = verified`, as `text/x-patch` with `Content-Disposition: attachment` (REQ-PRD-006, REQ-API-005)
- [ ] A `PATCH_FAILED` finding returns no downloadable patch (REQ-PRD-006)
- [ ] Grep test finds no call to a GitHub write endpoint in the codebase (REQ-PRD-007)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k fix_routes && ! grep -rE "api.github.com.*(POST|PUT|PATCH|DELETE)" apps packages`

## Out of scope
- Diff viewer (T094).
