# T038 — Fixture secret templating
Status: done
Spec: specs/06-evals.md (REQ-EVAL-010); docs/decisions/ADR-013-holdout-and-fixture-secrets.md
Depends on: T004, T030
Track: bench
Model/effort: sonnet/medium
Touches: bench/render_secrets.py, bench/vulnshop/**/*.tmpl (or placeholder form in place)

## Goal
Keep fixture secrets as placeholders in committed files and render them at eval time, so GitHub push protection does not block commits and rendered values still match DD-SECRET.

## Acceptance
- [x] Committed fixtures contain only placeholders such as `{{FAKE_STRIPE_LIVE}}` (REQ-EVAL-010)
- [x] `gitleaks` passes on the repository (REQ-EVAL-010)
- [x] The render step produces values that match the DD-SECRET regexes (REQ-EVAL-010)
- [x] Rendering happens only in the eval runner, never in the product (REQ-EVAL-010)
- [x] Tests cite the REQ ids they prove

## Check
`uv run python bench/render_secrets.py --check && gitleaks detect --no-git -s bench`

## Out of scope
- Holdout secrets (rendered from the holdout seed).
