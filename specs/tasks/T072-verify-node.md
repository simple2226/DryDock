# T072 — Deterministic verify node
Status: todo
Spec: specs/05-agents.md (REQ-AGT-022 to REQ-AGT-027); docs/decisions/ADR-007-verify-by-rescan.md
Depends on: T004, T010, T013, T014
Track: agents
Model/effort: opus/high
Touches: apps/worker/drydock_worker/agents/verify.py, apps/worker/tests/agents/test_verify.py

## Goal
Check a proposed diff without any LLM: apply it in memory, parse, rescan, check scope and size, and return structured errors.

## Acceptance
- [ ] Diff that does not apply → failure with the hunk error (REQ-AGT-022)
- [ ] Touched file that fails `ast.parse` → failure (REQ-AGT-023)
- [ ] Target fingerprint still present after rescan → failure (REQ-AGT-024)
- [ ] New finding of medium or higher not present before → failure (REQ-AGT-025)
- [ ] Path outside `allowed_files` → failure; 80 changed lines passes, 81 fails (REQ-AGT-026)
- [ ] Each failed check returned as a structured error for `reflect` (REQ-AGT-027)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k verify_node`

## Out of scope
- The LLM propose step (T073).
