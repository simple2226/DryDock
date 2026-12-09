# T082 — Fix-eval runner (fresh containers, F2P/P2P)
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-014, REQ-EVAL-015, REQ-EVAL-016, REQ-EVAL-017); docs/decisions/ADR-006-never-execute-scanned-code.md
Depends on: T004, T031, T034, T036, T037, T038, T073
Track: evals
Model/effort: opus/high
Touches: bench/eval_fix/, bench/eval_fix/docker/, Makefile (target `eval-fix`)

## Goal
Run each fix task in a fresh `--network none` container with 1 CPU, 1 GB and a 120 s limit, tagged with a config hash.

## Acceptance
- [ ] Each task validates against `eval-task.schema.json` (REQ-EVAL-014)
- [ ] Every trial runs in a fresh container with `--network none`, `--cpus 1`, `--memory 1g`, 120 s timeout (REQ-EVAL-015)
- [ ] A network call inside the container fails (REQ-EVAL-015)
- [ ] Config hash over model, prompt version, graph version and budgets; runs with different hashes are never merged (REQ-EVAL-016)
- [ ] `--model claude` full run refused unless `--allow-full-claude` is set (REQ-EVAL-017)
- [ ] Gemini smoke is 20 tasks at k=1; full is 40 tasks at k=3 (REQ-EVAL-017)
- [ ] Tests cite the REQ ids they prove

## Check
`make eval-fix SUITE=smoke MODEL=gemini`

## Out of scope
- Metrics (T083) and cost guard (T085).
