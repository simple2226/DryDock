# T028 — Extra rule DD-JWT (token configuration)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-022)
Depends on: T004, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_jwt.py, packages/engine/tests/rules/dd_jwt/

## Goal
Flag hardcoded JWT secrets, tokens without `exp`, `verify_signature: False`, and expiry longer than 24 h. Built after the MVP gate.

## Acceptance
- [ ] Hardcoded JWT signing secret → flagged (REQ-ENG-022)
- [ ] Token encode without `exp` → flagged (REQ-ENG-022)
- [ ] `verify_signature: False` → flagged (REQ-ENG-022)
- [ ] Expiry > 24 h → flagged (REQ-ENG-022)
- [ ] At least 2 positive and 2 negative fixtures (REQ-ENG-022)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_jwt`

## Out of scope
- Token verification at runtime.
