# ADR-008 — Live probing only on owner-verified domains, read-only, SSRF-guarded, budgeted

**Status:** Accepted · **Source:** seed §15 row 008, §5, §10

## Context
Live checks make requests to a real app. Without controls DryDock could be used to probe third parties or reach internal addresses.

## Decision
- Active checks run only when the domain is verified: the owner serves a token file at `/.well-known/drydock-<project_id>.txt`.
- Unverified domains get only the passive bundle fetch, which any browser also performs.
- GET, HEAD and OPTIONS only. At most 2 requests/s and 200 per scan. Identifying User-Agent. Every request logged to `audit_log`.
- SSRF-safe client: http/https on ports 80 and 443; private, loopback, link-local, CGNAT and metadata ranges refused; redirects re-validated; connect to the validated IP (REQ-SEC-001, REQ-SEC-002).

## Alternatives considered
- Unverified probing with a warning: lets DryDock be used against third parties.
- Full active scanning (POST, fuzzing): out of scope and riskier.

## Consequences
- The MVP cannot confirm findings on apps the owner has not verified. The `likely` status covers the rest.
- Verification adds one step for the user.
