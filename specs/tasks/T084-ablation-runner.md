# T084 — Ablation runner
Status: todo
Spec: specs/06-evals.md (REQ-EVAL-026, REQ-EVAL-027); seed §9.5
Depends on: T004, T076, T082, T085
Track: evals
Model/effort: opus/high
Touches: bench/eval_fix/ablate.py, bench/tests/test_ablate.py, Makefile (target `eval-ablate`)

## Goal
Produce one table row per ablation: reflection on and off, context tools on and off, max iterations 1 and 3, Sonnet vs Gemini smoke, and triage on and off.

## Acceptance
- [ ] Each ablation is one config variant, hashed separately (REQ-EVAL-026)
- [ ] The triage ablation overrides triage to Gemini under `mode=eval` on the bench corpus (REQ-EVAL-027)
- [ ] Triage ablation reports precision at equal recall (REQ-EVAL-026)
- [ ] `make eval-ablate` writes one row per ablation (REQ-EVAL-026)
- [ ] Tests cite the REQ ids they prove

## Check
`make eval-ablate SUITE=smoke`

## Out of scope
- Full-suite Claude runs (requires `--allow-full-claude`).
