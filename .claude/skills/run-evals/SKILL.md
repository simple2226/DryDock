---
name: run-evals
description: Run DryDock evaluation suites and summarise results.
disable-model-invocation: true
---
Suite: $ARGUMENTS (detect | fix-smoke | fix-full)
- detect: `make eval-detect`. Deterministic; compare with the last evals/report.md and flag any drop.
- fix-smoke / fix-full: first print the runner's cost estimate and remaining budget, and stop if over budget.
  Then `make eval-fix SUITE=<smoke|full> MODEL=<gemini|claude>`.
Summarise: per-rule P/R/F1 or resolve/false-fix/regression rates, cost in ₹, config hash, git SHA.
Never edit labels, thresholds or holdout files to make a run pass.