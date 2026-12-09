# T056 — Probe stage (OpenAPI-driven checks, CORS reflection)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-017 live part, REQ-ENG-024); specs/07-security.md (REQ-SEC-002); seed §5
Depends on: T004, T054
Track: platform
Model/effort: opus/medium
Touches: packages/probe/drydock_probe/checks/, apps/worker/drydock_worker/stages/probe.py, apps/worker/tests/stages/test_probe.py

## Goal
For verified domains only: fetch `/openapi.json`, call each parameter-free GET without auth, and test CORS reflection with `Origin: https://evil.example` and a cookie.

## Acceptance
- [ ] Unverified domain → zero active requests (REQ-SEC-002)
- [ ] Only GET, HEAD and OPTIONS are sent; POST is never sent (REQ-SEC-002)
- [ ] 200 requests per scan is the maximum; the 201st is refused and recorded (REQ-SEC-002)
- [ ] 2 requests per second maximum (REQ-SEC-002)
- [ ] User-Agent is `DryDock/1.0 (+<public_base_url>)` (REQ-SEC-002)
- [ ] Origin reflected with `Access-Control-Allow-Credentials: true` confirms DD-CORS as `confirmed` (REQ-ENG-017)
- [ ] Every request appears in `audit_log` (REQ-SEC-002)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k probe`

## Out of scope
- Bundle scan (T057).
