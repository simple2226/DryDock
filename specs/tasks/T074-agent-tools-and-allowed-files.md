# T074 — Agent read-only tools and allowed-file scope
Status: todo
Spec: specs/05-agents.md (REQ-AGT-013, REQ-AGT-016, REQ-AGT-017)
Depends on: T004, T010, T014
Track: agents
Model/effort: opus/high
Touches: apps/worker/drydock_worker/agents/tools.py, apps/worker/drydock_worker/agents/scope.py, apps/worker/tests/agents/test_tools.py

## Goal
Provide the four read-only tools scoped to the snapshot, and compute the allowed file set: the finding's file plus its direct local imports.

## Acceptance
- [ ] Tool set is exactly `read_file`, `find_symbol`, `list_routes`, `get_rule_doc` (REQ-AGT-013, REQ-AGT-016)
- [ ] `read_file("../x")` is rejected as invalid (REQ-AGT-016)
- [ ] Calls outside the snapshot are counted as invalid tool calls (REQ-AGT-016)
- [ ] Allowed files: the finding's file and direct local imports, read-only for imports, writable for the finding's file and imports (REQ-AGT-017)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k agent_tools`

## Out of scope
- Graph wiring (T073).
