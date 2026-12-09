# T029 — Extra rule DD-RATE (no limiter on auth or LLM endpoints)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-023)
Depends on: T004, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_rate.py, packages/engine/tests/rules/dd_rate/

## Goal
Flag auth and LLM endpoints that have no rate limiter decorator. Built after the MVP gate.

## Acceptance
- [ ] An auth route (login, token) without a limiter decorator → flagged (REQ-ENG-023)
- [ ] A route calling an LLM client without a limiter → flagged (REQ-ENG-023)
- [ ] A route with `limiter.limit` in its decorators → not flagged (REQ-ENG-023)
- [ ] At least 2 positive and 2 negative fixtures (REQ-ENG-023)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_rate`

## Out of scope
- Platform rate limiting for DryDock's own API (T058).
