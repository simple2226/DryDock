# ADR-009 — GitHub OAuth sign-in with no repository scope; public repos cloned anonymously

**Status:** Accepted · **Source:** seed §15 row 009, §2, §1.6

## Context
Sign-in is needed for owner scoping. Repository access tokens would let DryDock read private code or write to repositories.

## Decision
- A GitHub **OAuth App** is used for sign-in only, with no repository scope (REQ-SEC-009, REQ-OPS-002).
- The user's GitHub token is discarded after the identity lookup.
- Repositories are public and cloned anonymously over HTTPS, pinned to a commit SHA.

**Why:** smallest possible permission footprint. DryDock never holds a token that can read private code or write to any repo.

## Alternatives considered
- GitHub App with repository read: more scope than the MVP needs; private repos are a non-goal.
- Personal access tokens entered by users: worse secret handling.

## Consequences
- Private repositories are not supported (seed §1.6).
- Clone rate limits on anonymous access apply; size is checked via the API first (REQ-SEC-003).
