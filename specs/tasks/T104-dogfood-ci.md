# T104 — Dogfood scan in CI
Status: todo
Spec: specs/07-security.md (REQ-SEC-014); specs/08-api-web-ops.md (REQ-OPS-005)
Depends on: T005, T062, T082, T100
Track: ops
Model/effort: sonnet/medium
Touches: .github/workflows/ci.yml (dogfood job), scripts/dogfood.py

## Goal
DryDock scans its own repository in CI and the merge gate requires zero high or critical findings.

## Acceptance
- [ ] Job runs the pipeline against the repo checkout and writes a report (REQ-SEC-014)
- [ ] Any high or critical finding fails the job (REQ-SEC-014)
- [ ] Runs in the CI order from REQ-OPS-005 (REQ-OPS-005)
- [ ] CI runs a path-filtered `make eval-fix SUITE=smoke` after gitleaks, for PRs that touch the fix agent paths (REQ-OPS-005, REQ-EVAL-029). It depends on T082, which makes the eval-fix target real
- [ ] Tests cite the REQ ids they prove

## Check
`uv run python scripts/dogfood.py --fail-on high`

## Out of scope
- Scanning other repositories.
