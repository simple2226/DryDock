# ADR-011 — Claude Sonnet 5.5 for fixes, Claude Haiku 5.5 for user-code triage, Gemini Flash for benchmark comparison only; provider adapter with budget guard

**Status:** Accepted (amended 2026-12-09 after the triage contradiction was found) · **Source:** seed §15 row 011, §2, §2.1, §8.3

## Context
Three roles need a model: fixing code, explaining exploitability of a user's findings, and comparing models in evals. The seed originally put Gemini Flash on the free tier in the triage role. That conflicted with the production data policy: free-tier providers may use inputs to improve their products, so user code cannot go to them.

## Decision
| Role | Model | Tier | Where |
|---|---|---|---|
| Fix agent | `claude-sonnet-5-5` | paid | Production and eval |
| User-code triage | `claude-haiku-5-5` | paid | Production, opt-in per project |
| Benchmark comparison and triage on/off ablation | Gemini Flash | free | ShipBench only |

- Model IDs come from env (`LLM_MODEL_FIX`, `LLM_MODEL_TRIAGE`). Production sets `LLM_MODEL_TRIAGE=claude-haiku-5-5`.
- The eval runner may override the triage model to Gemini. The override is refused outside `mode=eval` on the bench corpus (REQ-AGT-002).
- A single provider adapter with budget guard serves all three (REQ-AGT-003 to REQ-AGT-009).

**Why:** the fix model is the strongest coding model within budget. Haiku is paid-tier, so user code never reaches a free-tier provider (ADR-012). Gemini's free tier keeps benchmark volume at zero cost.

## Alternatives considered
- Gemini Flash for triage on user code: contradicts the data policy (seed §2.1).
- Sonnet for triage: works, but costs more per finding than the triage task needs.
- Dropping triage from the MVP: kept as an option if time runs short; triage stays in the "built last" group.

## Consequences
- Production triage has a paid cost per project; `DAILY_LLM_BUDGET_INR` covers it.
- Triage ablation numbers come from Gemini, not from the production model. The report states this.
