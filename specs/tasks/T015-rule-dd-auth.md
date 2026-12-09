# T015 — Rule DD-AUTH (route without auth)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-013); seed §4.2
Depends on: T004, T012, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_auth.py, packages/engine/tests/rules/dd_auth/

## Goal
Flag routes without an auth dependency (unless public), graded by method and by sensitive-collection reads.

## Acceptance
- [ ] No auth and not in `public_routes`, state-changing method → `high` (REQ-ENG-013)
- [ ] GET reading a `sensitive_collections` collection → `high` (REQ-ENG-013)
- [ ] Other GETs without auth → `medium` (REQ-ENG-013)
- [ ] At least 2 positive and 2 negative fixtures; negatives include a public route and a protected twin (REQ-ENG-013)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_auth`

## Out of scope
- Live confirmation (probe stage).
