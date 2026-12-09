# T032 — Clean twin: vulnshop-clean
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-002); seed §9.1
Depends on: T004, T030
Track: bench
Model/effort: sonnet/medium
Touches: bench/vulnshop-clean/

## Goal
Produce the same app with every vulnerability fixed. Any engine finding on it is a false positive.

## Acceptance
- [ ] Same file layout and route list as `vulnshop` (REQ-EVAL-002)
- [ ] Every seeded vulnerability is fixed in the same place (REQ-EVAL-002)
- [ ] The functional suite passes (REQ-EVAL-002)
- [ ] Tests cite the REQ ids they prove

## Check
`cd bench/vulnshop-clean && uv run pytest tests/ -q`

## Out of scope
- Mutations (T035, T036) are applied to this twin, not hand-edited here.
