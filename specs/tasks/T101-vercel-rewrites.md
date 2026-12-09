# T101 — Vercel rewrite and static web config
Status: todo
Spec: specs/08-api-web-ops.md (REQ-OPS-004); specs/01-architecture.md (REQ-ARCH-004); docs/decisions/ADR-004-same-origin-cookie-sessions.md
Depends on: T090, T102
Track: ops
Model/effort: sonnet/medium
Touches: apps/web/vercel.json, apps/web/public/_headers

## Goal
Configure the same-origin rewrite from `/api/*` to the Railway API, and the security headers for the static site.

## Acceptance
- [ ] `/api/*` rewrites to the API service URL from config (REQ-OPS-004)
- [ ] No Railway host appears in the built JavaScript (REQ-ARCH-004)
- [ ] Headers from REQ-SEC-012 are set on the static site (REQ-SEC-012)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm run build && ! grep -r "railway.app" dist`

## Out of scope
- Custom domains (non-goal).
