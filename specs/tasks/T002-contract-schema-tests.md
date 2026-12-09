# T002 — Contract schema tests
Status: todo
Spec: specs/02-contracts/README.md; specs/04-config-dsl.md (REQ-DSL-011); specs/03-engine.md (REQ-ENG-012); specs/05-agents.md (REQ-AGT-012); specs/06-evals.md (REQ-EVAL-003, REQ-EVAL-014)
Depends on: T001
Track: ops
Model/effort: sonnet/medium
Touches: packages/engine/tests/contracts/, Makefile (target `test-contracts`)

## Goal
Make every JSON Schema in `specs/02-contracts/` a tested artifact: valid schemas, examples that validate, and negative cases that must fail.

## Acceptance
- [ ] `finding.schema.json`, `config.schema.json`, `label.schema.json`, `eval-task.schema.json`, `fix_output.schema.json` each pass the 2020-12 meta-schema check (REQ-DSL-011)
- [ ] `examples/acme-admin.yaml` validates against `config.schema.json` (REQ-DSL-012)
- [ ] A config with an unknown top-level key fails with the key path in the error (REQ-DSL-001)
- [ ] A custom rule id starting with `DD-` fails at `custom_rules[0].id` (REQ-DSL-007)
- [ ] A `match` object with no keys fails (REQ-DSL-011)
- [ ] A finding with a 6-line snippet fails validation (REQ-ENG-011 bound)
- [ ] A label with `lines` of length 1 fails (REQ-EVAL-003)
- [ ] A fix output with an extra key fails (REQ-AGT-012)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-contracts`

## Out of scope
- Engine behaviour (T010 onward).
