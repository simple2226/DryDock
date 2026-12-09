# T070 — LLM adapter: two providers, costs, throttle, budget and free-tier guard
Status: todo
Spec: specs/05-agents.md (REQ-AGT-001 to REQ-AGT-009); specs/02-contracts/mongo-schemas.md (llm_calls)
Depends on: T004, T050
Track: agents
Model/effort: opus/high
Touches: apps/worker/drydock_worker/llm/, apps/worker/tests/llm/

## Goal
One interface over Anthropic and Google with structured JSON output, cost logging, 429 retry, per-provider throttle, the daily budget kill-switch and the free-tier rule for user code.

## Acceptance
- [ ] Production env loads `claude-sonnet-5-5` and `claude-haiku-5-5` from `LLM_MODEL_FIX` and `LLM_MODEL_TRIAGE` (REQ-AGT-001)
- [ ] Triage model override to Gemini accepted only under `mode=eval` on bench corpus; refused otherwise (REQ-AGT-002)
- [ ] Returns validated JSON or raises `LLMSchemaError` (REQ-AGT-003)
- [ ] One `llm_calls` document per call, including failed ones (REQ-AGT-004)
- [ ] 429 retried up to 5 attempts with backoff and `retry-after` (REQ-AGT-005)
- [ ] Token-bucket throttle per provider; requests wait, none dropped (REQ-AGT-006)
- [ ] Budget ₹0 → zero outbound calls (REQ-AGT-007)
- [ ] `input_origin=user_code` to a `free_tier: true` provider in production → refused (REQ-AGT-008)
- [ ] Provider config requires `free_tier` (REQ-AGT-009)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k llm`

## Out of scope
- Prompts and redaction (T071).
