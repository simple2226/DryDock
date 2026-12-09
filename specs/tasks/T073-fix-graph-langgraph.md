# T073 — Fix agent graph (LangGraph), budgets, checkpointer and prompts
Spec: specs/05-agents.md (REQ-AGT-012, REQ-AGT-015, REQ-AGT-018 to REQ-AGT-021, REQ-AGT-031)
Depends on: T070, T071, T072, T074
Track: agents
Model/effort: opus/high
Touches: apps/worker/drydock_worker/agents/graph.py, apps/worker/drydock_worker/agents/prompts/, apps/worker/tests/agents/test_graph.py

## Goal
Build the state machine `plan → gather_context → propose_patch → verify → (pass) finalize | (fail, budget left) reflect → propose_patch | (budget spent) give_up`, with a MongoDB checkpointer and budget limits.

## Acceptance
- [ ] State matches REQ-AGT-015 and is checkpointed after every node (REQ-AGT-015)
- [ ] LLM output validated against `fix_output.schema.json`; invalid output is a failed attempt (REQ-AGT-012)
- [ ] Max 3 `propose_patch` attempts and 60,000 tokens per job; a fake model that always fails gives exactly 3 attempts then `give_up` (REQ-AGT-020)
- [ ] `give_up` leaves the finding `OPEN` with `fix_outcome = gave_up` and no patch (REQ-AGT-021)
- [ ] Checkpointer is MongoDB with `thread_id = fix_job_id`. Confirm the class name against the installed `langgraph-checkpoint-mongodb` package before coding; record the name used in this task's PR (REQ-AGT-018)
- [ ] Crash after `propose_patch` and resume gives the same outcome (REQ-AGT-018)
- [ ] `interrupt()` at finalize when `approval: true`; resume with `Command(resume=...)` on the same thread (REQ-AGT-019)
- [ ] The LLM is given only the four read tools; no write or network tool (REQ-AGT-013)
- [ ] Prompts are versioned files with a version string used in the config hash (REQ-AGT-031)
- [ ] Prompts follow the outline in `05-agents.md` (plan, propose, reflect, triage) (REQ-AGT-031)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k fix_graph`

## Out of scope
- The triage node (T076).
- Job endpoints (T075).
