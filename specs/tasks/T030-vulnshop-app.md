# T030 — Benchmark app: vulnshop (15 seeded vulnerabilities)
Status: done
Spec: specs/06-evals.md (REQ-EVAL-001); seed §9.1
Depends on: T004
Track: bench
Model/effort: sonnet/medium
Touches: bench/vulnshop/ (backend, frontend, README)

## Goal
Build a small FastAPI + Mongo + React app in Emergent style with exactly 15 seeded vulnerabilities across the 8 MVP rules.

## Acceptance
- [x] Exactly 15 vulnerabilities, each mapped to one of DD-AUTH, DD-IDOR, DD-NOSQLI, DD-MASS, DD-CORS, DD-SECRET, DD-BUNDLE, DD-LEAK (REQ-EVAL-001)
- [x] Every MVP rule appears at least once (REQ-EVAL-001)
- [x] DD-BUNDLE has at least 2 seeded cases in the frontend bundle (REQ-EVAL-008)
- [x] Secrets are placeholders like `{{FAKE_STRIPE_LIVE}}`, not literal values (REQ-EVAL-010)
- [x] Tests cite the REQ ids they prove

## Check
`make bench-count`

## Out of scope
- Labels (T034), tests (T031), clean twin (T032).
