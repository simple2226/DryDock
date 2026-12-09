# T058 — Scans API, idempotency keys and quotas
Status: todo
Spec: specs/08-api-web-ops.md (REQ-API-003); specs/07-security.md (REQ-SEC-010); specs/02-contracts/openapi.yaml
Depends on: T004, T050, T051, T053
Track: platform
Model/effort: opus/medium
Touches: apps/api/drydock_api/routes/scans.py, apps/api/drydock_api/quotas.py, apps/api/tests/scans/

## Goal
Create scans with `Idempotency-Key`, return 202, enforce per-user daily quotas, and expose scan status.

## Acceptance
- [ ] `POST /projects/{id}/scans` returns 202 and requires `Idempotency-Key` (REQ-API-003)
- [ ] Missing key → 400; same key twice → same scan id, no second job (REQ-API-003)
- [ ] 10 scans per user per day; the 11th returns 429 with `Retry-After` (REQ-SEC-010)
- [ ] Quotas are stored in `rate_limits` with TTL (REQ-ARCH-015)
- [ ] `GET /scans/{id}` and `GET /scans/{id}/findings` are owner-scoped with cursor pagination, max 100 (REQ-API-003, REQ-API-010)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k scans`

## Out of scope
- Fix-job quotas (T075).
