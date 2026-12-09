# T004 — Engine type stubs and the contracts-v1 tag
Status: todo
Spec: specs/02-contracts/engine-api.md; specs/03-engine.md (REQ-ENG-001)
Depends on: T002, T003
Track: ops
Model/effort: opus/medium
Touches: packages/engine/drydock_engine/types.py, packages/engine/drydock_engine/api.py, packages/engine/drydock_engine/rules/base.py, packages/engine/drydock_engine/dsl.py (stubs only)

## Goal
Write the frozen dataclasses and function signatures from `engine-api.md` as stubs that raise `NotImplementedError`, then tag the repository `contracts-v1`. Tracks in T010 onward start from this tag.

## Acceptance
- [ ] Every type and function in `engine-api.md` exists with the same name and signature (REQ-ENG-001)
- [ ] `run_rules` and `index_routes` accept only `SourceFile`, `Config` and the index (REQ-ENG-001)
- [ ] A test asserts the public API names match `engine-api.md` (REQ-ENG-001)
- [ ] `git tag contracts-v1` is created on the commit that passes `make test-contracts` and `make test-openapi`
- [ ] Tests cite the REQ ids they prove

## Check
`make test-contracts && make test-openapi && git tag --list contracts-v1`

## Out of scope
- Any working implementation.
