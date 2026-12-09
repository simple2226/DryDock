# T102 — Railway services: API and worker from one image
Status: todo
Spec: specs/08-api-web-ops.md (REQ-OPS-003, REQ-OPS-004); docs/decisions/ADR-015-railway-vercel-hosting.md
Depends on: T100
Track: ops
Model/effort: sonnet/medium
Touches: infra/railway/api.toml, infra/railway/worker.toml, infra/README.md

## Goal
Define two Railway services from the same image, with the env var list from REQ-OPS-001.

## Acceptance
- [ ] Two services: `api` with the api command, `worker` with the worker command (REQ-OPS-003)
- [ ] Env var names match REQ-OPS-001; no secret values in the repo (REQ-OPS-001)
- [ ] `LLM_ALLOW_FREE_TIER_FOR_USER_CODE=false` and `LLM_MODEL_TRIAGE=claude-haiku-5-5` set in production (REQ-AGT-001, REQ-AGT-008)
- [ ] Tests cite the REQ ids they prove

## Check
`uv run python infra/check_railway.py`

## Out of scope
- Creating the Railway project (manual step recorded in infra/README.md).
