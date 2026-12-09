# T014 — Rule protocol, registry and run_rules
Status: todo
Spec: specs/03-engine.md (REQ-ENG-001, REQ-ENG-009); specs/02-contracts/engine-api.md
Depends on: T004, T010, T013
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/base.py, packages/engine/drydock_engine/rules/__init__.py, packages/engine/drydock_engine/api.py

## Goal
Implement the `Rule` protocol, a registry that discovers one rule per file in `rules/`, and `run_rules` with deterministic ordering.

## Acceptance
- [ ] Each rule module exposes `id`, `title`, `severity_default`, `owasp`, `cwe`, `check` (REQ-ENG-009)
- [ ] A registry test fails if a rule module lacks any protocol member (REQ-ENG-009)
- [ ] `run_rules` skips rules disabled in `config.rules` (REQ-DSL-002)
- [ ] Output is sorted by `(file, start_line, rule_id)` and identical across two runs (REQ-ENG-001)
- [ ] Engine banned-import lint: no `socket`, `http`, `urllib`, `requests`, `httpx`, `os.environ`, `open(` (REQ-ENG-001)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k "registry or run_rules"`

## Out of scope
- Individual rules.
