# T037 — Holdout generator and access denial
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-009); docs/decisions/ADR-013-holdout-and-fixture-secrets.md
Depends on: T004, T035, T036
Track: bench
Model/effort: sonnet/medium
Touches: bench/holdout_gen.py, .claude/settings.json (deny rule already from T005), .gitignore

## Goal
Generate holdout variants from `HOLDOUT_SEED` into `bench/holdout/`, only for the final evaluation run. The seed is never committed.

## Acceptance
- [ ] Generation reads `HOLDOUT_SEED` from env and fails with a clear error if it is missing (REQ-EVAL-009)
- [ ] Output goes to `bench/holdout/`, which is git-ignored (REQ-EVAL-009)
- [ ] Generation is refused unless `--final-run` is passed (REQ-EVAL-009)
- [ ] The final run deletes `bench/holdout/` when it exits, including on failure (REQ-EVAL-009)
- [ ] Nothing outside the final run reads `HOLDOUT_SEED` or writes `bench/holdout/` (REQ-EVAL-009)
- [ ] The Claude Code deny rule for `bench/holdout/**` is present and tested (REQ-EVAL-009)
- [ ] Tests cite the REQ ids they prove

## Check
`git check-ignore bench/holdout/x && grep -q "holdout" .claude/settings.json`

## Out of scope
- Running the holdout eval (T080).
