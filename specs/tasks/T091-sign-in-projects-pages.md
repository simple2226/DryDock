# T091 — Sign-in and projects list pages
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-001)
Depends on: T004, T090
Track: web
Model/effort: sonnet/medium
Touches: apps/web/src/pages/SignIn.tsx, apps/web/src/pages/Projects.tsx

## Goal
Sign-in page that starts the GitHub login, and a projects list with cursor pagination.

## Acceptance
- [ ] Sign-in page links to `/api/auth/github/login` (REQ-WEB-001)
- [ ] Projects list pages with `cursor` and stops at `next_cursor = null` (REQ-API-010)
- [ ] Unauthenticated access redirects to sign-in (REQ-WEB-001)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm test -- pages/SignIn pages/Projects`

## Out of scope
- Project detail (T092).
