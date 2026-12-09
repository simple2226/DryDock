# T093 — Scan view: stage progress and filterable findings
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-003, REQ-WEB-006)
Depends on: T004, T090
Track: web
Model/effort: sonnet/medium
Touches: apps/web/src/pages/Scan.tsx, apps/web/src/components/FindingsTable.tsx

## Goal
Show stage progress with polling, and a findings table filterable by severity, status and rule.

## Acceptance
- [ ] Stage list shows `status` and `duration_ms` for each stage (REQ-WEB-003)
- [ ] Filters for severity, status and rule update the table (REQ-WEB-003)
- [ ] Polling at 2 s while running (REQ-WEB-006)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm test -- Scan`

## Out of scope
- Finding detail (T094).
