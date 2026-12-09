# T095 — Shared report page (public, redacted)
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-005); specs/07-security.md (REQ-SEC-005)
Depends on: T004, T090
Track: web
Model/effort: sonnet/medium
Touches: apps/web/src/pages/SharedReport.tsx

## Goal
A public page at `/r/:token` that shows the redacted report and nothing else.

## Acceptance
- [ ] Renders without a session (REQ-WEB-005)
- [ ] Shows findings with secrets masked (REQ-WEB-009, REQ-SEC-005)
- [ ] Revoked link shows a not-found message (REQ-API-006)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm test -- SharedReport`

## Out of scope
- Editing.
