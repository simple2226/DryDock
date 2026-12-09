# ADR-007 — Fix verified by rescan + scope checks; F2P/P2P tests measure verifier trust in evals

**Status:** Accepted · **Source:** seed §15 row 007, §7, §9.3

## Context
A fix agent can claim success without fixing anything. Production cannot run tests (ADR-006), so verification has to be deterministic and static.

## Decision
A patch is accepted only if the verify node (`05-agents.md` REQ-AGT-022 to REQ-AGT-026) passes:
- The diff applies in memory.
- Every touched file parses.
- The target fingerprint is gone from a rescan.
- No new finding of severity medium or higher appears.
- Changed paths are inside the allowed files, and changed lines are at most 80.

In the eval harness, F2P (exploit) and P2P (functional) tests measure whether the verifier is right. The **false-fix rate** (verifier passes, exploit still passes) is reported as its own metric (REQ-EVAL-020).

## Alternatives considered
- Trusting the model's self-report: unmeasurable.
- Running tests in production: ADR-006.

## Consequences
- The false-fix rate is published. If it is high, the verifier is weak and that is shown, not hidden.
- Production verification cannot prove behaviour is preserved, only that the rescan and scope checks pass.
