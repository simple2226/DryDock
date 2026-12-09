# T080 — Detection eval runner (`make eval-detect`)
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-011, REQ-EVAL-013)
Depends on: T004, T010, T014, T032, T034, T036
Track: evals
Model/effort: opus/high
Touches: bench/eval_detect/, bench/tests/test_eval_detect.py, Makefile (target `eval-detect`)

## Goal
Run the engine over every corpus app and compute per-rule and overall metrics against labels.

## Acceptance
- [ ] Match rule: same `rule_id` and file, and overlapping lines or equal route (REQ-EVAL-011)
- [ ] Output per rule and overall: TP, FP, FN, precision, recall, F1 micro and macro, FP on the clean twin, runtime (REQ-EVAL-011)
- [ ] Runs deterministically: two runs give identical JSON (REQ-EVAL-012)
- [ ] Compares to the last recorded run and reports drops (REQ-EVAL-013)
- [ ] `make eval-detect RULE=<id>` reports only that rule's row and the clean-twin FP count for it. An unknown rule id exits 2 (REQ-OPS-010)
- [ ] Tests cite the REQ ids they prove

## Check
`make eval-detect`

## Out of scope
- The CI gate thresholds (T081).
