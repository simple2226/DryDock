# ADR-012 — AI features opt-in per project; free-tier LLMs barred from user code in production

**Status:** Accepted (amended 2026-12-09: triage uses paid-tier Haiku) · **Source:** seed §15 row 012, §2.1, §8.3, §10

## Context
Gemini's free tier may use inputs to improve Google's products, and may be reviewed by humans. User code must not reach it.

## Decision
- AI features (triage and fix generation) are opt-in per project with a consent screen naming the provider (REQ-AGT-028, REQ-SEC-011).
- Every LLM input is redacted before sending (REQ-AGT-010).
- Each provider is tagged `free_tier: true|false`.
- `LLM_ALLOW_FREE_TIER_FOR_USER_CODE=false` in production. Any call tagged `input_origin=user_code` to a free-tier provider is refused (REQ-AGT-008).
- Free tier is used only for ShipBench (our own synthetic code) and the demo project.
- Production user-code triage uses paid-tier Claude Haiku 5.5 (ADR-011). This was the amendment from the contradiction found at Step 1.

## Alternatives considered
- Free-tier triage on user code with a warning: a consent screen cannot make a free tier's data use acceptable after the fact.
- No AI features for users: removes the fix product.

## Consequences
- Production cost is bounded by the budget guard (REQ-AGT-007) and per-user quotas (REQ-SEC-010).
- Consent text must name the paid provider accurately.
