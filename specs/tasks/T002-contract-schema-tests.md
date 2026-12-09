# T002 — Contract schema tests
Status: done
Spec: specs/02-contracts/README.md; specs/04-config-dsl.md (REQ-DSL-011); specs/03-engine.md (REQ-ENG-012); specs/05-agents.md (REQ-AGT-012); specs/06-evals.md (REQ-EVAL-003, REQ-EVAL-014)
Depends on: T001
Track: ops
Model/effort: sonnet/medium
Touches: packages/engine/tests/contracts/, Makefile (target `test-contracts`), pyproject.toml (root dev group: jsonschema and pyyaml only), uv.lock (lock entries for those two dev dependencies only; needed by the pyproject change), specs/02-contracts/finding.schema.json (two corrections, see acceptance)

## Goal
Make every JSON Schema in `specs/02-contracts/` a tested artifact: valid schemas, examples that validate, and negative cases that must fail.

## Acceptance
- [x] `finding.schema.json`, `config.schema.json`, `label.schema.json`, `eval-task.schema.json`, `fix_output.schema.json` each pass the 2020-12 meta-schema check (REQ-DSL-011)
- [x] `examples/acme-admin.yaml` validates against `config.schema.json` (REQ-DSL-012)
- [x] A config with an unknown top-level key fails with the key path in the error (REQ-DSL-001)
- [x] A custom rule id starting with `DD-` fails at `custom_rules[0].id` (REQ-DSL-007)
- [x] A `match` object with no keys fails (REQ-DSL-011)
- [x] A finding with a 6-line snippet fails validation (REQ-ENG-011 bound)
- [x] A label with `lines` of length 1 fails (REQ-EVAL-003)
- [x] A fix output with an extra key fails (REQ-AGT-012)
- [x] Contract correction: `finding.schema.json` `owasp` accepts only an OWASP API id (`APIn:2023`) or empty; a CWE id is rejected (REQ-ENG-012)
- [x] Contract correction: `finding.schema.json` `evidence.snippet` is limited to five lines, not only by length, for LF, CRLF and CR-only line endings, with one optional trailing line break. The pattern ends with `(?![\s\S])`, not `$`, because Python's `$` also matches before a final LF and would accept only LF trailing breaks. Parametrized tests cover every ending with and without the trailing break (REQ-ENG-011)
- [x] Tests cite the REQ ids they prove

## Check
`make test-contracts`

## Out of scope
- Engine behaviour (T010 onward).
