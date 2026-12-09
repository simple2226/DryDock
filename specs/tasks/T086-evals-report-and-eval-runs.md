# T086 — Evals report and `eval_runs` storage
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-025, REQ-EVAL-030); specs/00-product.md (REQ-PRD-013); specs/08-api-web-ops.md (REQ-WEB-011)
Depends on: T004, T080, T083
Track: evals
Model/effort: opus/high
Touches: bench/report/, evals/report.md, apps/api/drydock_api/evals_store.py

## Goal
Write `evals/report.md` and store each run in `eval_runs`, with the git SHA, config hash and holdout results in their own section.

## Acceptance
- [ ] Every metric in REQ-EVAL-025 appears with its run hash and git SHA (REQ-EVAL-025)
- [ ] Holdout results have their own section with the same metrics (REQ-PRD-013)
- [ ] `eval_runs` document written per run (REQ-EVAL-030)
- [ ] The report states which model produced which numbers (REQ-EVAL-017)
- [ ] Tests cite the REQ ids they prove

## Check
`make eval-detect && uv run python bench/report/render.py && grep -q "Holdout" evals/report.md`

## Out of scope
- The public page (T096).
