# T026 — Config precedence across default, file and UI
Status: todo
Spec: specs/04-config-dsl.md (REQ-DSL-003)
Depends on: T004, T024, T025
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/config/merge.py, packages/engine/tests/config/

## Goal
Merge built-in defaults, the repository `drydock.yaml` and UI project settings with UI highest.

## Acceptance
- [ ] For each key, the highest-precedence source that sets it wins; unset keys inherit (REQ-DSL-003)
- [ ] Table-driven test covers all three sources, including a key set in only one of them (REQ-DSL-003)
- [ ] The merged result is validated again after merging (REQ-DSL-005)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k precedence`

## Out of scope
- The UI editor (T092).
