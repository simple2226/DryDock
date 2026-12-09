# T081 — Detection CI gate
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-012, REQ-EVAL-013, REQ-EVAL-028); specs/00-product.md (REQ-PRD-011)
Depends on: T004, T080
Track: evals
Model/effort: opus/high
Touches: .github/workflows/ci.yml (eval-detect job), bench/eval_gate.py, bench/tests/test_gate.py

## Goal
Fail CI when detection drops below targets or when a rule's precision drops more than 5 points.

## Acceptance
- [ ] Recall ≥ 0.90, precision ≥ 0.85, FP on clean twin ≤ 1 (REQ-EVAL-012, REQ-PRD-011)
- [ ] Recall drop versus baseline fails; any rule's precision drop over 5 points fails (REQ-EVAL-013)
- [ ] Deliberately weakened rule fails the job (acceptance test in CI) (REQ-EVAL-012)
- [ ] Job runs on every PR (REQ-EVAL-028)
- [ ] Tests cite the REQ ids they prove

## Check
`uv run pytest bench/tests/test_gate.py -q && make eval-detect`

## Out of scope
- Fix gates (T087).
