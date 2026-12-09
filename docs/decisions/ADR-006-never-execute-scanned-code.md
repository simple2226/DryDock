# ADR-006 — Never execute scanned code in production; tests only in `--network none` eval containers

**Status:** Accepted · **Source:** seed §15 row 006, §1.6, §7

## Context
Scanned repositories are untrusted. Running their tests would run untrusted code on our infrastructure.

## Decision
- Production never runs a user's tests, imports their modules, or `exec`s their code. The engine parses with `ast` only.
- Tests run only in the eval harness, in fresh containers with `--network none`, 1 CPU, 1 GB memory and a 120 s wall clock (REQ-EVAL-015).
- The DSL never executes user code (REQ-DSL-010).

**Why:** the scanner never executes code from scanned repositories (CLAUDE.md hard rule).

## Alternatives considered
- Running user tests as a verification step: gives stronger verification but needs a sandbox we would have to secure and operate.
- Running user tests in production containers: still untrusted execution on our side.

## Consequences
- Verification of a patch is a static rescan (ADR-007). F2P and P2P tests measure verifier trust only in evals.
- Some fixes that a test run would catch are not caught in production.
