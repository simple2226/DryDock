# T036 — Mutation templates B and the ≥100 variant target
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-005, REQ-EVAL-006, REQ-EVAL-007)
Depends on: T004, T035
Track: bench
Model/effort: sonnet/medium
Touches: bench/mutations/b_*.py, bench/tests/test_mutations_b.py, bench/mutate.py

## Goal
Add `M-CORS-STAR`, `M-SECRET-INLINE` and `M-LEAK-NOPROJ`, and generate at least 100 variants across all seven templates.

## Acceptance
- [ ] The three templates exist with predicate, transform, label emitter and exploit-test generator (REQ-EVAL-005, REQ-EVAL-006)
- [ ] `make bench-variants` reports ≥ 100 variants (REQ-EVAL-007)
- [ ] Label count equals the mutation count (REQ-EVAL-006)
- [ ] Tests cite the REQ ids they prove

## Check
`make bench-variants`

## Out of scope
- Holdout generation (T037).
