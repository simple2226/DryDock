# T027 — Extra rule DD-PAGE (unbounded results)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-021)
Depends on: T004, T010, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_page.py, packages/engine/tests/rules/dd_page/

## Goal
Flag unbounded `find()` calls and uncapped user-supplied `limit` values (API4). Built after the MVP gate.

## Acceptance
- [ ] `find()` with no `limit` on a route → flagged (REQ-ENG-021)
- [ ] `limit` taken from a request parameter with no maximum → flagged (REQ-ENG-021)
- [ ] Capped `limit` → not flagged (REQ-ENG-021)
- [ ] At least 2 positive and 2 negative fixtures (REQ-ENG-021)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_page`

## Out of scope
- Rate limiting (T029).
