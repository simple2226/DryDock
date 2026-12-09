# T106 — Load test: scan time and API throughput
Status: todo
Spec: specs/00-product.md (REQ-PRD-014); specs/06-evals.md (REQ-EVAL-024)
Depends on: T062, T102
Track: ops
Model/effort: sonnet/medium
Touches: bench/load/ (k6 scripts), bench/load/fixtures/300-files/

## Goal
Measure p95 scan time on a 300-file repository and API RPS, p95 and error rate with k6.

## Acceptance
- [ ] A 300-file fixture repository completes a scan with p95 under 60 s, excluding the live probe (REQ-PRD-014)
- [ ] k6 records RPS, p95 and error rate for the public and owner-scoped endpoints (REQ-EVAL-024)
- [ ] Results go to `eval_runs` with the git SHA (REQ-EVAL-024, REQ-EVAL-025)
- [ ] Load is against DryDock's own API only, never user apps (non-goal in seed §1.6)
- [ ] Tests cite the REQ ids they prove

## Check
`k6 run bench/load/api.js && uv run python bench/load/scan_time.py --max-p95 60`

## Out of scope
- Load testing user apps (non-goal).
