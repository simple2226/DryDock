# ADR-005 — Polling instead of SSE for progress

**Status:** Accepted · **Source:** seed §15 row 005, §2

## Context
The UI shows scan and fix progress. Server-sent events are the obvious choice but pass through Vercel rewrites and proxies.

## Decision
Poll every 2 s while a job is `queued` or `running` (REQ-WEB-006, REQ-ARCH-014).

**Why:** SSE through rewrites and proxies is fragile; 2 s latency is acceptable.

## Alternatives considered
- SSE: buffering in intermediaries can silently stall the stream.
- WebSockets: more infrastructure for one progress bar.

## Consequences
- Up to 2 s lag on progress. Acceptable.
- Request volume is bounded by the 2 s interval and the number of open tabs. Rate limiting covers abuse.
