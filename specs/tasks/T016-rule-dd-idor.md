# T016 — Rule DD-IDOR (object access by path id)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-014); seed §4.2
Depends on: T004, T012, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_idor.py, packages/engine/tests/rules/dd_idor/

## Goal
Flag authenticated routes that read or change an object by path id without binding the owner field to the authenticated user.

## Acceptance
- [ ] Filter uses a path param and has no `owner_fields` key bound to the auth value → flagged (REQ-ENG-014)
- [ ] Each Mongo method in the list has a positive fixture (REQ-ENG-014)
- [ ] A post-fetch comparison of an owner field with the auth value that raises or returns suppresses the finding (REQ-ENG-014)
- [ ] Update or delete → `critical`; read → `high` (REQ-ENG-014)
- [ ] At least 2 positive and 2 negative fixtures (REQ-ENG-014)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_idor`

## Out of scope
- Cross-user live tests (post-deadline roadmap).
