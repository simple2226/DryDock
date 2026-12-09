# T004 — Engine type stubs and the contracts-v1 tag
Status: done
Spec: specs/02-contracts/engine-api.md; specs/03-engine.md (REQ-ENG-001)
Depends on: T002, T003
Track: ops
Model/effort: opus/medium
Touches: packages/engine/drydock_engine/types.py, packages/engine/drydock_engine/api.py, packages/engine/drydock_engine/rules/base.py, packages/engine/drydock_engine/dsl.py (stubs only), packages/engine/drydock_engine/rules/__init__.py (package marker for rules/base.py, needed so the stub imports resolve), packages/engine/tests/contracts/test_engine_api.py (the signature test the acceptance requires; it sits with the other contract tests so `make test-contracts` runs it), specs/03-engine.md (REQ-ENG-001 verify line updated to that test path)

## Goal
Write the frozen dataclasses and function signatures from `engine-api.md` as stubs that raise `NotImplementedError`, then tag the repository `contracts-v1`. Tracks in T010 onward start from this tag.

## Acceptance
- [x] Every type and function in `engine-api.md` exists with the same name and signature (REQ-ENG-001)
- [x] `run_rules` and `index_routes` accept only `SourceFile`, `Config` and the index (REQ-ENG-001)
- [x] A test asserts the public API names match `engine-api.md` (REQ-ENG-001)
- [x] `git tag contracts-v1` is created on the commit that passes `make test-contracts` and `make test-openapi`
- [x] Tests cite the REQ ids they prove

## Check
`make test-contracts && make test-openapi && git tag --list contracts-v1`

## Out of scope
- Any working implementation.

## Notes
- The contract test parses every python block in engine-api.md and compares names, signatures, field annotations and defaults with the stub modules by AST. It fails on a missing or changed member and on a public name the contract does not list. A negative test proves that comparison catches drift.
- `ConfigError` has an `__init__(path, reason)` in the stub, so the contract constructor is usable. Underscore names are not part of the contract.
- Stubs raise NotImplementedError; behaviour arrives in T010 onward (index_routes, run_rules, fingerprint, redact) and T024 (compile_rules).
