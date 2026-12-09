# T097 — Browser smoke tests and phone-width layout
Status: todo
Spec: specs/08-api-web-ops.md (REQ-WEB-001, REQ-WEB-008)
Depends on: T004, T051, T052, T058, T062, T063, T064, T075, T091, T092, T093, T094, T095, T096
Track: web
Model/effort: sonnet/medium
Touches: apps/web/e2e/, apps/web/src/styles/

## Goal
A Playwright smoke test that visits every route, and a layout check at phone width.

## Acceptance
- [ ] Every route in REQ-WEB-001 loads in the smoke test (REQ-WEB-001)
- [ ] At 375 px: 16 px side gutter and no horizontal scroll (REQ-WEB-008)
- [ ] Tests cite the REQ ids they prove

## Check
`cd apps/web && npx playwright test`

## Out of scope
- Visual regression baselines beyond the mobile check.
