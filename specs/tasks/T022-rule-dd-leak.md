# T022 — Rule DD-LEAK (sensitive fields returned)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-020); seed §4.2
Depends on: T004, T010, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_leak.py, packages/engine/tests/rules/dd_leak/

## Goal
Flag routes that return a collection's documents when those documents contain sensitive fields and no projection or response model removes them.

## Acceptance
- [ ] A route returning `find`/`find_one` results from a collection into which a document with `sensitive_fields` keys is inserted → flagged (REQ-ENG-020)
- [ ] Excluding projection present → not flagged (REQ-ENG-020)
- [ ] `response_model` omitting the sensitive fields → not flagged (REQ-ENG-020)
- [ ] Positive and both negative fixtures (REQ-ENG-020)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_leak`

## Out of scope
- Cross-module tracking of inserted documents.
