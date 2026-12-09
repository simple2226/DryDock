---
name: run-evals
description: Run DryDock evaluation suites and summarise results.
disable-model-invocation: true
---
Suite: $ARGUMENTS (detect | fix-smoke | fix-full)

- detect: `make eval-detect` (optional `RULE=DD-<X>` for one rule). It is deterministic. Compare with the last evals/report.md and flag any drop.
- fix-smoke: `make eval-fix SUITE=smoke MODEL=<gemini|claude>`.
- fix-full: `make eval-fix SUITE=full MODEL=<gemini|claude>`.

MODEL is required (REQ-OPS-011). If the user did not name it, ask. The runner prints its cost estimate and remaining budget before it starts, and it refuses to start over budget (REQ-EVAL-018). Show that output to the user and do not work around a refusal. Full runs with Claude need the user's explicit go-ahead, because of credit (specs/06-evals.md REQ-EVAL-017).

Summarise: per-rule P/R/F1, or resolve, false-fix and regression rates; cost in ₹; config hash; git SHA. Holdout numbers come only from the final run (REQ-EVAL-009).

Never edit labels, thresholds or holdout files to make a run pass.
