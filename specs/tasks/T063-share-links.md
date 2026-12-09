# T063 — Share links and redacted public reports
Status: todo
Spec: specs/08-api-web-ops.md (REQ-API-006, REQ-WEB-005); specs/07-security.md (REQ-SEC-005)
Depends on: T004, T013, T050, T051
Track: platform
Model/effort: opus/medium
Touches: apps/api/drydock_api/routes/share.py, apps/api/drydock_api/redaction.py, apps/api/tests/share/

## Goal
Create a revocable public link to a redacted scan report.

## Acceptance
- [ ] `POST /scans/{id}/share` returns a token shown once; only its hash is stored (REQ-API-006)
- [ ] `GET /r/{share_token}` works without a cookie (REQ-API-006)
- [ ] After `DELETE /scans/{id}/share`, the link returns 404 (REQ-API-006)
- [ ] Payload contains no secret value; test greps a planted secret out of the response (REQ-SEC-005, REQ-WEB-005)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k share`

## Out of scope
- The web page (T095).
