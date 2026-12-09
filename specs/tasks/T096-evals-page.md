# T096 — Public evals page
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-011)
Depends on: T004, T090
Track: web
Model/effort: sonnet/medium
Touches: apps/web/src/pages/Evals.tsx

## Goal
Show the latest full run: per-rule P/R/F1, fix metrics by model, ablation table, git SHA and run date.

## Acceptance
- [ ] Data from `GET /api/evals/latest` (REQ-WEB-011, REQ-API-007)
- [ ] Shows per-rule P/R/F1 and holdout values in their own section (REQ-WEB-011, REQ-PRD-013)
- [ ] Shows git SHA and run date (REQ-WEB-011)
- [ ] Shows which model produced which numbers (REQ-EVAL-017)
- [ ] Snapshot test over a fixture payload (REQ-WEB-011)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm test -- Evals`

## Out of scope
- Live runs from the page.
