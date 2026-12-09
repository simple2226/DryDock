# T012 — Auth dependency detection
Status: todo
Spec: specs/03-engine.md (REQ-ENG-007, REQ-ENG-008); specs/04-config-dsl.md (REQ-DSL-001 for `auth_dependencies`)
Depends on: T004, T010
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/auth.py, packages/engine/tests/auth/

## Goal
Decide which dependencies authenticate a request, by configured name or by body inspection, and lower confidence when only the name matches.

## Acceptance
- [ ] Each default name (`get_current_user`, `get_current_active_user`, `require_user`, `require_admin`, `verify_token`, `current_user`) is detected as auth (REQ-ENG-007)
- [ ] A dependency whose body calls `jwt.decode` is auth even under an unknown name (REQ-ENG-007)
- [ ] A dependency using `OAuth2PasswordBearer` or `HTTPBearer` is auth (REQ-ENG-007)
- [ ] A name-only match with no token logic is auth with `auth_confidence = low` (REQ-ENG-008)
- [ ] Names from `config.auth_dependencies` are added to the defaults (REQ-ENG-007)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k auth`

## Out of scope
- Rules that consume auth results.
