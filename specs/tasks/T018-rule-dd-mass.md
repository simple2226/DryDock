# T018 — Rule DD-MASS (mass assignment)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-016); seed §4.2
Depends on: T004, T010, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_mass.py, packages/engine/tests/rules/dd_mass/

## Goal
Flag writes whose document comes from a whole request body without include/exclude, when the model is untyped or holds a protected field.

## Acceptance
- [ ] `{"$set": X}` and `insert_one(X)` with X from `body.dict()`, `model_dump()`, `**payload` or raw JSON are flagged (REQ-ENG-016)
- [ ] Flagged only when the model is untyped or contains a protected field: `role`, `is_admin`, `owner_id`, `user_id`, `credits`, `balance`, `plan` (REQ-ENG-016)
- [ ] `include`/`exclude` present → not flagged (REQ-ENG-016)
- [ ] At least 2 positive and 2 negative fixtures (REQ-ENG-016)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_mass`

## Out of scope
- Field-level type inference beyond the listed protected names.
