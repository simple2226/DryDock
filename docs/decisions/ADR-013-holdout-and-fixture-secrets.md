# ADR-013 — Holdout benchmark the coding agent cannot read; fixture secrets rendered at eval time

**Status:** Accepted · **Source:** seed §15 row 013, §9.1

## Context
A benchmark the coding agent can read becomes a training target. Also, committed fake secrets trigger GitHub push protection.

## Decision
- Holdout variants are generated from `HOLDOUT_SEED` (never committed) into `bench/holdout/`. Claude Code is denied read access to that path through `.claude/settings.json`.
- Holdout is generated only for final evaluation runs (REQ-EVAL-009).
- Fixture secrets are stored as placeholders such as `{{FAKE_STRIPE_LIVE}}` and rendered at eval time. Rendered values still match the engine regexes (REQ-EVAL-010).

## Alternatives considered
- Committing holdout data and trusting the agent not to read it: not verifiable.
- Committing real-looking secrets with allowlists in GitHub: fragile.

## Consequences
- Holdout numbers are reported separately (REQ-PRD-013).
- The deny rule is a control against accidental reads, not against a determined agent with shell access. The report says so.
