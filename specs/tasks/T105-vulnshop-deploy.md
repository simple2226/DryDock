# T105 — Deploy vulnshop as the labelled demo target
Status: todo
Spec: specs/06-evals.md (§9.1 live demo target); specs/08-api-web-ops.md (REQ-OPS-004)
Depends on: T030, T102
Track: ops
Model/effort: sonnet/medium
Touches: bench/vulnshop/infra/, bench/vulnshop/README.md

## Goal
Deploy `vulnshop` separately, labelled as deliberately vulnerable, with fake seed data only, reset on every deploy, and the domain-verification file served.

## Acceptance
- [ ] Page title and banner say the app is deliberately vulnerable (seed §9.1)
- [ ] Seed data is fake; a check fails on any real-looking personal data (seed §9.1)
- [ ] Database resets on every deploy (seed §9.1)
- [ ] Domain-verification file for the demo project is served (seed §9.1, REQ-API-002)
- [ ] Tests cite the REQ ids they prove

## Check
`curl -fsS "$VULNSHOP_URL/api/healthz"`

## Out of scope
- Making the demo target a real service for users.
