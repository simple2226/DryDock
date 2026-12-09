# T034 — Labels for vulnshop and label validation
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-003, REQ-EVAL-004); specs/02-contracts/label.schema.json
Depends on: T004, T030, T031
Track: bench
Model/effort: sonnet/medium (labels reviewed by an opus reviewer before merge)
Touches: bench/labels/vulnshop.yaml, bench/labels/check.py

## Goal
Write one label per seeded vulnerability, separate from the code, and validate them against the label schema.

## Acceptance
- [ ] `bench/labels/vulnshop.yaml` has 15 labels, each with rule, file, route, lines, severity, exploit_test (REQ-EVAL-003)
- [ ] Every label validates against `label.schema.json` (REQ-EVAL-003)
- [ ] Every `exploit_test` path resolves to a test that exists (REQ-EVAL-003)
- [ ] Labels reviewed by an opus reviewer, with the review noted in the PR (process requirement from seed §14)
- [ ] Engine and agents do not read `bench/labels/` (REQ-EVAL-004)
- [ ] Tests cite the REQ ids they prove

## Check
`make bench-count && uv run python bench/labels/check.py`

## Out of scope
- Mutation labels (generated with the variants).
