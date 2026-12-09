# DryDock
Security scanner for FastAPI + MongoDB + React apps: static code analysis, live probing of
owner-verified domains, and an LLM fix agent whose patches are verified by rescanning.

# Phase
SPEC PHASE. No application code yet. Work only inside specs/ and docs/.

# Spec conventions
- specs/ is the source of truth. Every requirement gets an id: REQ-<AREA>-<nnn>
  (AREA ∈ PRD, ARCH, ENG, DSL, AGT, EVAL, SEC, API, WEB, OPS).
- Each requirement must be testable: state the observable behaviour and how it is verified.
- Non-goals are written explicitly in each spec.
- Task files live in specs/tasks/Txxx-<slug>.md and use the template in specs/tasks/_TEMPLATE.md.
- Deviations from a spec are recorded as ADRs in docs/decisions/ADR-nnn-<slug>.md.

# Hard rules (apply in every phase)
- The scanner never executes code from scanned repositories.
- packages/engine is pure: no IO, no network, no LLM calls.
- Engine and agents must never read bench labels or special-case fixture paths.
- Every Mongo query in the API is scoped by owner_id.
- Full secret values are never logged or persisted.