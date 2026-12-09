# T062 — Scan pipeline orchestrator and report stage
Status: todo
Spec: specs/01-architecture.md (REQ-ARCH-005, REQ-ARCH-006, REQ-ARCH-007); specs/00-product.md (REQ-PRD-003)
Depends on: T004, T010, T014, T024, T026, T050, T055, T056, T057, T061
Track: platform
Model/effort: opus/medium
Touches: apps/worker/drydock_worker/pipeline.py, apps/worker/drydock_worker/stages/report.py, apps/worker/tests/test_pipeline.py

## Goal
Run the stages in order, record each stage's status and duration, skip `bundle`/`probe` when not applicable, run `triage` only when opted in, and write the final report.

## Acceptance
- [ ] Stage order: fetch, index, static, bundle, probe, correlate, triage, report (REQ-ARCH-005)
- [ ] Re-running a stage for the same `(scan_id, stage)` does not duplicate findings (REQ-ARCH-006)
- [ ] Every stage writes `duration_ms` and status to `scans.stages[]` (REQ-ARCH-007)
- [ ] Invalid config stops the scan before any stage with `config_invalid` (REQ-DSL-005)
- [ ] Scan ends `done` or `failed` (REQ-PRD-003)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k pipeline`

## Out of scope
- Individual stage logic.
