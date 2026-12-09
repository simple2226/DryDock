# ADR-015 — Railway (Docker) for API and worker, Vercel for the static frontend; no platform-specific code

**Status:** Accepted · **Source:** seed §15 row 015, §2, §13

## Context
The API and worker need long-running processes without sleep. The web app is static.

## Decision
- Web: static React build on Vercel, with a rewrite from `/api/*` to the API service.
- API and worker: two Railway services built from one Docker image, started with `api` and `worker` commands (REQ-OPS-003, REQ-OPS-004).
- No platform-specific code. A container that runs without Vercel or Railway environment variables works elsewhere.

**Why:** Vercel rewrites give same-origin (ADR-004); Railway runs Docker without sleep; nothing platform-specific in code.

## Alternatives considered
- Everything on Vercel: serverless functions are a poor fit for long scan jobs.
- A VPS: more operations for a student project.

## Consequences
- Two hosting accounts to manage.
- Moving hosts means changing the rewrite and the deploy config only.
