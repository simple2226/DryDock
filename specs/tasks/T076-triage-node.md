# T076 — Triage node (opt-in, Claude Haiku 5.5 in production)
Status: todo
Spec: specs/05-agents.md (REQ-AGT-028 to REQ-AGT-030); docs/decisions/ADR-011-model-per-role.md; docs/decisions/ADR-012-ai-opt-in-and-free-tier-policy.md
Depends on: T004, T050, T070, T071
Track: agents
Model/effort: opus/high
Touches: apps/worker/drydock_worker/agents/triage.py, apps/worker/tests/agents/test_triage.py

## Goal
Explain exploitability for each finding in a project that opted in, using `LLM_MODEL_TRIAGE` (Claude Haiku 5.5 in production). Built last; may be dropped under time pressure without affecting the benchmark.

## Acceptance
- [ ] Runs only when `ai_opt_in` is true and the provider matches the consent screen (REQ-AGT-028)
- [ ] Project without opt-in: zero LLM calls (REQ-AGT-028)
- [ ] Severity lowered by at most one level, never below `low`, never changes `critical` (REQ-AGT-029)
- [ ] Changes marked `ai_adjusted: true` with `ai_original_severity` and `ai_rationale` (REQ-AGT-030)
- [ ] Production uses `claude-haiku-5-5`; a Gemini provider on user code is refused (REQ-AGT-008, REQ-AGT-002)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k triage`

## Out of scope
- The ablation that disables triage (T084).
