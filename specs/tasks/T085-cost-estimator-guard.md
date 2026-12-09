# T085 — Eval cost estimator and budget guard
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-018); specs/02-contracts/mongo-schemas.md (llm_calls); seed §2.1
Depends on: T004, T070
Track: evals
Model/effort: opus/high
Touches: bench/eval_fix/cost.py, bench/tests/test_cost.py

## Goal
Estimate a run's cost before it starts and refuse to start when it exceeds the remaining budget.

## Acceptance
- [ ] Estimate uses task count, k and recorded average tokens per model (REQ-EVAL-018)
- [ ] Budget below the estimate → zero trials started (REQ-EVAL-018)
- [ ] Estimate and actual are both written to `eval_runs` (REQ-EVAL-023)
- [ ] Tests cite the REQ ids they prove

## Check
`uv run pytest bench/tests/test_cost.py -q`

## Out of scope
- Procurement of more credit.
