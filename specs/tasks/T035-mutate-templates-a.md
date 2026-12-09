# T035 — Mutation templates A: AUTH-DROP, IDOR-DROP-OWNER, NOSQLI-RAWDICT, MASS-DUMP
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-005, REQ-EVAL-006, REQ-EVAL-007)
Depends on: T004, T032
Track: bench
Model/effort: sonnet/medium
Touches: bench/mutate.py, bench/mutations/a_*.py, bench/tests/test_mutations_a.py

## Goal
Implement four mutation templates applied to `vulnshop-clean`. Each template has an applicability predicate, an AST transform, a label emitter and an exploit-test generator.

## Acceptance
- [ ] `M-AUTH-DROP`, `M-IDOR-DROP-OWNER`, `M-NOSQLI-RAWDICT`, `M-MASS-DUMP` exist (REQ-EVAL-005)
- [ ] Each template applies one mutation per variant, so the label is exact (REQ-EVAL-006)
- [ ] Variants re-parse with `ast.parse` (REQ-EVAL-006)
- [ ] Each template generates its exploit test (REQ-EVAL-006)
- [ ] Unit test per template (REQ-EVAL-005)
- [ ] `make bench-labels` is implemented here. It regenerates every mutation variant and its label from the templates, deterministically, and fails if a label differs from its generated form (REQ-OPS-012). T036 extends it to all seven templates
- [ ] Makefile target `bench-labels` is added to the Makefile that T001 created (Touches includes `Makefile`)
- [ ] Tests cite the REQ ids they prove

## Check
`uv run pytest bench/tests/test_mutations_a.py -q`

## Out of scope
- Remaining templates (T036) and variant count (T036).
