# T094 — Finding detail: evidence, diff viewer, verification and patch download
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-004); specs/00-product.md (REQ-PRD-006, REQ-PRD-007)
Depends on: T004, T090
Track: web
Model/effort: sonnet/medium
Touches: apps/web/src/pages/FindingDetail.tsx, apps/web/src/components/DiffViewer.tsx

## Goal
Show everything the user needs to judge a finding and its fix, and download the patch with `git apply` instructions.

## Acceptance
- [ ] Shows code evidence, dataflow, `confirmed` or `likely` badge, triage rationale when present (REQ-WEB-004)
- [ ] Fix button calls `POST /findings/{id}/fix` (REQ-API-004)
- [ ] Diff viewer shows the patch; verification results shown per check (REQ-WEB-004, REQ-AGT-027)
- [ ] Patch download appears only for `verified` outcome and includes `git apply` instructions (REQ-PRD-006, REQ-PRD-007)
- [ ] Snapshot test with a fixture finding (REQ-WEB-004)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npm test -- FindingDetail`

## Out of scope
- Shared view (T095).
