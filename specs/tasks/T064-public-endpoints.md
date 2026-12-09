# T064 — Public endpoints: evals, health and readiness
Status: todo
Spec: specs/08-api-web-ops.md (REQ-API-007, REQ-API-008); specs/02-contracts/openapi.yaml
Depends on: T004, T050
Track: platform
Model/effort: sonnet/medium
Touches: apps/api/drydock_api/routes/public.py, apps/api/tests/public/

## Goal
Expose the three unauthenticated endpoints: latest evals, liveness and readiness.

## Acceptance
- [ ] `GET /evals/latest` works without a session and returns the latest full run with git SHA (REQ-API-007)
- [ ] `GET /healthz` returns 200 while the process is up (REQ-API-008)
- [ ] `GET /readyz` returns 503 when Mongo ping fails (REQ-API-008)
- [ ] Each public route is marked `x-public: true` in `openapi.yaml` (REQ-API-011)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k public`

## Out of scope
- Authentication for any other route.
