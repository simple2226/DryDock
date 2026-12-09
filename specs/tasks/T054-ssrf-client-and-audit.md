# T054 — SSRF-safe HTTP client and audit log
Status: todo
Spec: specs/07-security.md (REQ-SEC-001, REQ-SEC-002); specs/02-contracts/mongo-schemas.md (audit_log); docs/decisions/ADR-008-owner-verified-probing.md
Depends on: T004
Track: platform
Model/effort: opus/medium
Touches: packages/probe/drydock_probe/client.py, packages/probe/drydock_probe/ranges.py, packages/probe/tests/

## Goal
The only HTTP client the probe and bundle stages may use. It refuses private destinations, re-checks every redirect, connects to the validated IP, and writes an audit record per request.

## Acceptance
- [ ] Only http and https on ports 80 and 443 (REQ-SEC-001)
- [ ] Private, loopback, link-local, CGNAT and metadata ranges refused, including `169.254.169.254` and IPv6 equivalents, plus `::ffff:169.254.169.254`, `0x7f000001`, `2130706433`; table of 30+ addresses (REQ-SEC-001)
- [ ] DNS-rebinding fake (public then private) is refused (REQ-SEC-001)
- [ ] Redirects re-validated, max 3 (REQ-SEC-001)
- [ ] 5 s timeout and 1 MB body cap (REQ-SEC-001)
- [ ] Each request writes an `audit_log` document with method, URL, resolved IP and refusal reason (REQ-SEC-002)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k ssrf`

## Out of scope
- Probe checks (T056).
