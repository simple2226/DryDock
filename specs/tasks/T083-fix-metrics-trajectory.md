# T083 — Fix-eval metrics and trajectory logging
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-019 to REQ-EVAL-023)
Depends on: T004, T082
Track: evals
Model/effort: opus/high
Touches: bench/eval_fix/metrics.py, bench/tests/test_fix_metrics.py

## Goal
Compute resolve rate, pass@k, false-fix rate, safety, trajectory, cost and latency from trial results.

## Acceptance
- [ ] Resolve rate: all F2P pass and all P2P pass (REQ-EVAL-019)
- [ ] pass@1 and pass@3 computed from k trials (REQ-EVAL-019)
- [ ] False-fix rate: verifier passed but an F2P test still fails (REQ-EVAL-020)
- [ ] Regression rate and out-of-scope edit count (must be 0) (REQ-EVAL-021)
- [ ] Steps, tool calls, invalid tool calls, retries, give-up rate, patch size (REQ-EVAL-022)
- [ ] Tokens, ₹ per task, p50 and p95 latency (REQ-EVAL-023)
- [ ] Tests cite the REQ ids they prove

## Check
`uv run pytest bench/tests/test_fix_metrics.py -q`

## Out of scope
- Report rendering (T086).
