# T023 — Rules DD-HEADERS and DD-DOCS (deferred behind the MVP gate)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-024)
Depends on: T004, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_docs.py, packages/engine/drydock_engine/rules/dd_headers.py, packages/engine/tests/rules/

## Goal
Add the two probe-stage rules that read live responses as data. Built only after the MVP detection gate (T081) is green.

## Acceptance
- [ ] DD-HEADERS flags a response missing CSP, HSTS or `X-Content-Type-Options` → `low` (REQ-ENG-024)
- [ ] DD-DOCS flags `/docs` or `/openapi.json` exposed in production → `info` (REQ-ENG-024)
- [ ] Both take recorded response fixtures, not network calls (REQ-ENG-001)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k "dd_headers or dd_docs"`

## Out of scope
- Making the HTTP requests (T056).
