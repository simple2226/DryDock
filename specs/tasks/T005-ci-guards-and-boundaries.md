# T005 — CI guards and architectural boundaries
Status: done
Spec: specs/01-architecture.md (REQ-ARCH-001, REQ-ARCH-002, REQ-ARCH-013); specs/06-evals.md (REQ-EVAL-004, REQ-EVAL-009); specs/08-api-web-ops.md (REQ-OPS-005); specs/07-security.md (REQ-SEC-013)
Depends on: T001
Track: ops
Model/effort: sonnet/medium
Touches: .github/workflows/ci.yml, pyproject.toml and uv.lock (import-linter in the root dev group, and the `[tool.importlinter]` contract section), .claude/settings.json (no change needed; its deny rule is checked by a test), .gitignore, scripts/guards.py, scripts/tests/ (tests for the guards and the CI order; the task's acceptance needs them, so they are added here), Makefile (target `ci-local` only; it runs the guards and the import contract)
# Widening note: the task requires the import contract and a `make ci-local` check, which need the dependency, the Makefile target and a test directory. Each is listed above.

## Goal
Enforce the hard rules in CI: import boundaries, no Motor dependency, no bench access from product code, holdout denied to Claude Code, and the CI job order from REQ-OPS-005.

## Acceptance
- [x] Import-linter contract: `apps/api` may not import `drydock_engine`, `probe` or `apps.worker` (REQ-ARCH-001, REQ-ARCH-002)
- [x] `uv tree --package <name>` for each product package (`drydock-api`, `drydock-worker`, `drydock-engine`, `drydock-probe`, `drydock-common`) containing `motor` fails the build; the bench group is exempt (REQ-ARCH-013)
- [x] Grep guard fails if `packages/` or `apps/` reference `bench/labels` (REQ-EVAL-004)
- [x] `.claude/settings.json` denies `Read(./bench/holdout/**)`. No Grep or Glob rule is added: `Grep(path)` and `Glob(path)` rules never match, and Read deny rules already apply to Grep and Glob (REQ-EVAL-009)
- [x] `.gitignore` contains `bench/holdout/`; `git check-ignore bench/holdout/x` succeeds (REQ-EVAL-009)
- [x] `HOLDOUT_SEED` is listed only in `.env.example` with a placeholder, never as a value in the repository (REQ-EVAL-009, REQ-OPS-001)
- [x] `.github/workflows/ci.yml` runs jobs in this order: lint and types, unit tests, eval-detect gate (stub until T081), dogfood (stub until T104), pip-audit, npm audit, gitleaks (REQ-OPS-005, REQ-SEC-013)
- [x] Tests cite the REQ ids they prove

## Check
`make ci-local`

## Out of scope
- The real eval gate (T081) and dogfood job (T104); these are stubs here.

## Notes
- REQ-EVAL-004 says the grep looks for `bench/`, while the acceptance line says `bench/labels`. The guard checks the stricter `bench/` string, so any product reference to the bench tree fails.
- `.claude/settings.json` already had the holdout deny rule from earlier work. The guard checks for it and adds no Grep or Glob rule, as the acceptance says.
- `ci-local` sets `PYTHONUTF8=1`. Without it, import-linter's rich output raises a cp1252 `UnicodeEncodeError` when stdout is redirected, so a passing contract exits non-zero (found on Windows).
- The CI workflow's eval-detect and dogfood jobs are stubs that print "not yet implemented" until T081 and T104. The pip-audit and npm-audit jobs run for real.
- Review fixes: the HOLDOUT_SEED guard skips its own files and matches `=` and YAML `:` forms with a real value only. CI's lint job runs `make ci-local`, so the import contract and guards run in CI. The pip-audit job audits the locked runtime dependencies (`uv export`), not pip-audit's own environment. The dogfood stub line is quoted, since its unquoted colon made the workflow invalid YAML.
- REQ-OPS-005's path-filtered `eval-fix` smoke after gitleaks is not in T005. Decision: it belongs to T104, which now depends on T082. Open: T087 already lists a path-filtered eval-fix smoke gate in CI, so the two must be consolidated.
