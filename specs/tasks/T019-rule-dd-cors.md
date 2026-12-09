# T019 — Rule DD-CORS (static CORS misconfiguration)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-017); seed §4.2
Depends on: T004, T011, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_cors.py, packages/engine/tests/rules/dd_cors/

## Goal
Flag wildcard or everything-matching CORS origins combined with credentials, and the env default `'*'`.

## Acceptance
- [ ] `allow_origins` contains `"*"` and `allow_credentials=True` → `high` (REQ-ENG-017)
- [ ] `allow_origin_regex` matching everything with credentials → `high` (REQ-ENG-017)
- [ ] `os.environ.get('CORS_ORIGINS', '*')` → `medium` (REQ-ENG-017)
- [ ] Explicit origin list → no finding (negative fixture) (REQ-ENG-017)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_cors`

## Out of scope
- The live `Origin` reflection check (T056).
