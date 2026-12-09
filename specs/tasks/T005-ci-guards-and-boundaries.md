# T005 — CI guards and architectural boundaries
Status: todo
Spec: specs/01-architecture.md (REQ-ARCH-001, REQ-ARCH-002, REQ-ARCH-013); specs/06-evals.md (REQ-EVAL-004, REQ-EVAL-009); specs/08-api-web-ops.md (REQ-OPS-005); specs/07-security.md (REQ-SEC-013)
Depends on: T001
Track: ops
Model/effort: sonnet/medium
Touches: .github/workflows/ci.yml, .importlinter (or pyproject section), .claude/settings.json, .gitignore, scripts/guards.py

## Goal
Enforce the hard rules in CI: import boundaries, no Motor dependency, no bench access from product code, holdout denied to Claude Code, and the CI job order from REQ-OPS-005.

## Acceptance
- [ ] Import-linter contract: `apps/api` may not import `drydock_engine`, `probe` or `apps.worker` (REQ-ARCH-001, REQ-ARCH-002)
- [ ] `uv tree --package <name>` for each product package (`drydock-api`, `drydock-worker`, `drydock-engine`, `drydock-probe`, `drydock-common`) containing `motor` fails the build; the bench group is exempt (REQ-ARCH-013)
- [ ] Grep guard fails if `packages/` or `apps/` reference `bench/labels` (REQ-EVAL-004)
- [ ] `.claude/settings.json` denies `Read(./bench/holdout/**)`. No Grep or Glob rule is added: `Grep(path)` and `Glob(path)` rules never match, and Read deny rules already apply to Grep and Glob (REQ-EVAL-009)
- [ ] `.gitignore` contains `bench/holdout/`; `git check-ignore bench/holdout/x` succeeds (REQ-EVAL-009)
- [ ] `HOLDOUT_SEED` is listed only in `.env.example` with a placeholder, never as a value in the repository (REQ-EVAL-009, REQ-OPS-001)
- [ ] `.github/workflows/ci.yml` runs jobs in this order: lint and types, unit tests, eval-detect gate (stub until T081), dogfood (stub until T104), pip-audit, npm audit, gitleaks (REQ-OPS-005, REQ-SEC-013)
- [ ] Tests cite the REQ ids they prove

## Check
`make ci-local`

## Out of scope
- The real eval gate (T081) and dogfood job (T104); these are stubs here.
