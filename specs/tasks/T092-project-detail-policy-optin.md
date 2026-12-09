# T092 — Project detail: domain verification, AI opt-in and policy editor
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-002, REQ-WEB-009); specs/04-config-dsl.md (REQ-DSL-003)
Depends on: T004, T090
Track: web
Model/effort: sonnet/medium
Touches: apps/web/src/pages/ProjectDetail.tsx, apps/web/src/components/PolicyEditor.tsx, apps/web/src/components/AiConsent.tsx

## Goal
Show the repository and live URL, domain verification steps with a copy button, the AI opt-in with a provider disclosure, and a policy editor.

## Acceptance
- [ ] Shows repo, live URL, and verification instructions with a copy button (REQ-WEB-002)
- [ ] AI opt-in shows the consent text naming `Anthropic` and the paid tier (REQ-SEC-011, ADR-012)
- [ ] Policy editor validates against `config.schema.json` client-side and shows server errors by path (REQ-DSL-005)
- [ ] Token shown once is masked afterward (REQ-WEB-009)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm test -- ProjectDetail`

## Out of scope
- Scan actions (T093).
