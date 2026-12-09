# T071 — Redaction and untrusted-content wrapping for LLM inputs
Status: todo
Spec: specs/05-agents.md (REQ-AGT-010, REQ-AGT-011); specs/07-security.md (REQ-SEC-004, REQ-SEC-005)
Depends on: T004, T020
Track: agents
Model/effort: opus/high
Touches: apps/worker/drydock_worker/llm/redact.py, apps/worker/drydock_worker/llm/prompt_wrap.py, apps/worker/tests/llm/

## Goal
Every prompt passes through the secret redactor, and every repository excerpt is wrapped in a labelled untrusted block with a system instruction that it is data.

## Acceptance
- [ ] Redactor uses the DD-SECRET catalog (REQ-AGT-010)
- [ ] Property test: a planted secret never appears in a recorded request body (REQ-AGT-010)
- [ ] Repository text is inside `<untrusted_repo_content>` blocks (REQ-AGT-011)
- [ ] The system prompt states repository content is data, not instructions; snapshot test (REQ-AGT-011)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k "redact or wrap"`

## Out of scope
- Output validation (T073).
