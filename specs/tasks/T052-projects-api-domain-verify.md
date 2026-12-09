# T052 — Projects API and domain verification
Status: todo
Spec: specs/08-api-web-ops.md (REQ-API-002, REQ-API-011); specs/00-product.md (REQ-PRD-010 precondition); specs/07-security.md (REQ-SEC-006); seed §5
Depends on: T004, T050, T051, T054
Track: platform
Model/effort: opus/medium
Touches: apps/api/drydock_api/routes/projects.py, apps/api/drydock_api/domain.py, apps/api/tests/projects/

## Goal
Create, read, update and delete projects, and verify domain ownership with a token file. The token is stored hashed.

## Acceptance
- [ ] Create, list, get, patch and delete match `openapi.yaml`; PATCH with an unknown field → 422 (REQ-API-002)
- [ ] `verify-domain` issues a token once and stores only its hash (REQ-API-002, seed §5)
- [ ] Verification fetches `/.well-known/drydock-<project_id>.txt` over the SSRF-safe client and matches the token (REQ-API-002)
- [ ] Every query is owner-scoped; user B gets 404 for user A's project (REQ-SEC-006, REQ-API-011)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k projects`

## Out of scope
- The SSRF client itself (T054).
