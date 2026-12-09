# T107 — README, threat model and acceptance checks
Status: todo
Spec: specs/00-product.md (REQ-PRD-002); specs/03-engine.md (REQ-ENG-025); seed §14
Depends on: T081, T097, T104
Track: ops
Model/effort: sonnet/medium
Touches: README.md, docs/threat-model.md, scripts/doc_checks.py

## Goal
Write the README with architecture, threat model, eval tables and an "AI vs me" section, and check that every stated limitation and function appears.

## Acceptance
- [ ] README states each limitation in REQ-ENG-025 (REQ-ENG-025)
- [ ] Each of the five functions in REQ-PRD-002 has an end-to-end test reference (REQ-PRD-002)
- [ ] Eval tables pull from `evals/report.md` (REQ-EVAL-025)
- [ ] Threat model maps every row of seed §10 to a REQ-SEC id (REQ-SEC-001 to REQ-SEC-014)
- [ ] Tests cite the REQ ids they prove

## Check
`uv run python scripts/doc_checks.py`

## Out of scope
- Blog posts or launch material.
