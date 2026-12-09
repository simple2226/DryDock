# T051 — GitHub OAuth, sessions, CSRF and security headers
Status: todo
Spec: specs/08-api-web-ops.md (REQ-API-001); specs/07-security.md (REQ-SEC-007, REQ-SEC-008, REQ-SEC-009, REQ-SEC-012); specs/02-contracts/openapi.yaml
Depends on: T004, T050
Track: platform
Model/effort: opus/medium
Touches: apps/api/drydock_api/auth/, apps/api/drydock_api/middleware/, apps/api/tests/auth/

## Goal
Sign in with a GitHub OAuth App (no repository scope), keep server-side sessions with the required cookie attributes, enforce CSRF, and set security headers.

## Acceptance
- [ ] Login redirect requests no `repo` scope (REQ-SEC-009, REQ-OPS-002)
- [ ] `state` is random, single-use and bound to the pre-login session; reuse returns 400 (REQ-SEC-009)
- [ ] GitHub token is discarded after the identity lookup; the Mongo dump test finds no token (REQ-SEC-009)
- [ ] Cookie is `HttpOnly; Secure; SameSite=Lax`; session id rotates on login; logout deletes the session; absolute TTL 7 days (REQ-SEC-007)
- [ ] Pre-login session id is invalid after login (fixation test) (REQ-SEC-007)
- [ ] POST without `X-DryDock-CSRF` → 403; POST with a foreign `Origin` → 403 (REQ-SEC-008)
- [ ] CSP, HSTS, `X-Content-Type-Options: nosniff`, `frame-ancestors 'none'`, `Referrer-Policy` are set (REQ-SEC-012)
- [ ] `GET /api/me` returns 401 without a session (REQ-API-001)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k "auth or csrf or headers"`

## Out of scope
- Quotas (T058).
