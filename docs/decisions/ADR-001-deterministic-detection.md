# ADR-001 — Deterministic rule engine for detection; LLM only for triage and fixes

**Status:** Accepted · **Source:** seed §15 row 001, §2

## Context
DryDock must produce findings that can be gated in CI and reproduced exactly. Benchmark recall and precision need to be stable run to run.

## Decision
Detection is a deterministic rule engine (`packages/engine`, pure Python). LLMs are used only for user-code triage (opt-in) and for proposing fixes. Neither produces findings.

**Why:** a CI gate on detection needs exact, reproducible output (06-evals REQ-EVAL-012).

## Alternatives considered
- LLM-based scanning: non-deterministic, costs per scan, cannot be gated exactly.
- Off-the-shelf SAST: does not model FastAPI dependency injection or Mongo filter semantics well enough for the target stack.

## Consequences
- Recall is bounded by the rule catalog. Limits are stated in README (REQ-ENG-025).
- Triage can change severity but cannot create or remove findings (REQ-AGT-029).
