# T090 — Web scaffold, API client, CSRF header and polling hook
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-006, REQ-WEB-007, REQ-WEB-010); specs/01-architecture.md (REQ-ARCH-004, REQ-ARCH-014)
Depends on: T004
Track: web
Model/effort: sonnet/medium
Touches: apps/web/ (Vite, React, TypeScript, Tailwind), apps/web/src/api/, apps/web/src/hooks/

## Goal
Set up the static React app with a typed API client that calls `/api/*`, sends `X-DryDock-CSRF` on state-changing requests, and a polling hook at 2 s.

## Acceptance
- [ ] Build contains no reference to the API host (REQ-ARCH-004, REQ-WEB-010)
- [ ] Client sends `X-DryDock-CSRF` on POST, PATCH, DELETE (REQ-WEB-007)
- [ ] Polling hook runs every 2 s while status is `queued` or `running`, and stops at a terminal state (REQ-WEB-006)
- [ ] No `EventSource` anywhere in the code (REQ-ARCH-014)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm test && npm run build && ! grep -r "EventSource" src`

## Out of scope
- Pages (T091 onward).
