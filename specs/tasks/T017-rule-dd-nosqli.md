# T017 — Rule DD-NOSQLI (operator injection)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-015); seed §4.2
Depends on: T004, T010, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_nosqli.py, packages/engine/tests/rules/dd_nosqli/

## Goal
Track untyped request data into Mongo filters and `$match` stages.

## Acceptance
- [ ] Sources: `await request.json()`, parameters annotated `dict`, `Dict`, `Any` or untyped `Body()`, and `json.loads(...)` (REQ-ENG-015)
- [ ] Sinks: filter args of find, count, update and delete calls, and `$match` in `aggregate` (REQ-ENG-015)
- [ ] `str` and `int` parameters are not sources (REQ-ENG-015)
- [ ] At least 2 positive and 2 negative fixtures, including one `str`-typed negative (REQ-ENG-015)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_nosqli`

## Out of scope
- Inter-procedural taint (non-goal).
