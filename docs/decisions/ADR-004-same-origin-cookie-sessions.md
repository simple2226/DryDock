# ADR-004 — Same-origin through Vercel rewrite; cookie sessions with `SameSite=Lax`

**Status:** Accepted · **Source:** seed §15 row 004, §2

## Context
The web app (Vercel) and the API (Railway) live on different hosts. Cross-origin cookies and CORS add attack surface.

## Decision
The browser calls `/api/*` on the web origin. Vercel rewrites that path to the API service. Sessions are server-side, in a cookie with `HttpOnly; Secure; SameSite=Lax`. CSRF protection is `SameSite=Lax`, an Origin check and a required `X-DryDock-CSRF` header (REQ-SEC-007, REQ-SEC-008).

**Why:** the browser sees one origin, so `SameSite=Lax` cookies work and there is no CORS surface for the API.

## Alternatives considered
- Separate API origin with CORS and `SameSite=None`: needs a credentialed CORS allowlist, which is the exact class of bug DD-CORS detects.
- Bearer tokens in `localStorage`: exposed to XSS.

## Consequences
- The rewrite config is a deployment dependency (REQ-OPS-004).
- Local development needs a proxy that mirrors the rewrite.
