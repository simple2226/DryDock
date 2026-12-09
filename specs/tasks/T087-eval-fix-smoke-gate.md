# T087 — Fix-eval smoke gate in CI (path-filtered)
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-029); specs/08-api-web-ops.md (REQ-OPS-005)
Depends on: T004, T082, T083
Track: evals
Model/effort: opus/high
Touches: .github/workflows/ci.yml (eval-fix job), bench/eval_gate_fix.py

## Goal
On PRs touching agent code, run the Gemini smoke suite and fail when resolve rate drops by more than 5 points or any out-of-scope edit appears.

## Acceptance
- [ ] Job runs only when the PR touches `apps/worker/drydock_worker/agents/**` (REQ-EVAL-029, REQ-OPS-005)
- [ ] Resolve rate drop over 5 points fails (REQ-EVAL-029)
- [ ] Any out-of-scope edit fails (REQ-EVAL-029)
- [ ] Runs after the other CI jobs (REQ-OPS-005)
- [ ] Tests cite the REQ ids they prove

## Check
`make ci-local`

## Out of scope
- Claude runs in CI.
