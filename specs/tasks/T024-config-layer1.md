# T024 — Config Layer 1 (policy) loader and validation
Status: done
Spec: specs/04-config-dsl.md (REQ-DSL-001, REQ-DSL-002, REQ-DSL-004, REQ-DSL-005)
Depends on: T004
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/config/__init__.py, packages/engine/drydock_engine/config/layer1.py, packages/engine/tests/config/

## Goal
Load and validate `drydock.yaml` Layer 1 keys, including globs for `public_routes`, and produce `config_invalid` errors with exact paths.

## Acceptance
- [x] Only the seven allowed top-level keys are accepted; others fail with the key path (REQ-DSL-001)
- [x] `rules.<ID>` accepts `enabled` and `severity`; `DD-NOPE` fails (REQ-DSL-002)
- [x] `public_routes` glob: `*` matches one segment, `**` any number; `/api/auth/*` matches `/api/auth/login` and not `/api/auth/a/b` (REQ-DSL-004)
- [x] Invalid config produces `config_invalid` with the path and reason, and the scan stops before any stage (REQ-DSL-005). Engine side here: `ConfigError` before any policy exists, plus `config_invalid_problem`; the scan-level assertion is T062.
- [x] Tests cite the REQ ids they prove

## Check
`make test-engine -k config_layer1`

## Out of scope
- Layer 2 (T025) and precedence (T026).
