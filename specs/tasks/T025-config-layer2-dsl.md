# T025 — Config Layer 2 (declarative custom rules) compiler
Status: todo
Spec: specs/04-config-dsl.md (REQ-DSL-006 to REQ-DSL-012)
Depends on: T004, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/dsl.py, packages/engine/tests/dsl/

## Goal
Validate custom rules against the closed grammar and compile them to `Rule` objects with no code execution.

## Acceptance
- [ ] Entries accept only `id`, `title`, `severity`, `match`, `require`; extra keys fail (REQ-DSL-006)
- [ ] Ids with a `DD-` prefix fail at `custom_rules[i].id` (REQ-DSL-007)
- [ ] `match` keys `path`, `methods`, `mongo_call`, `collection`, `calls` each have a positive and negative case; all present keys must match (REQ-DSL-008)
- [ ] `require` clauses are OR-ed: a finding is emitted if any clause fails (REQ-DSL-009)
- [ ] `compile_rules` returns `Rule` instances; a grep test finds no `exec`, `eval` or `importlib` in `dsl.py` (REQ-DSL-010)
- [ ] `ACME-ADMIN-001` from `examples/acme-admin.yaml` produces a finding on a fixture route without `require_admin` (REQ-DSL-012)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dsl`

## Out of scope
- Layer 3 (plain-English compilation, post-deadline).
