# ADR-010 — Fixes delivered as verified `.patch` files; GitHub App PR flow is a roadmap item

**Status:** Accepted · **Source:** seed §15 row 010, §1.6, §7, §6.3

## Context
DryDock needs to hand a fix to the user. Opening PRs requires write access to the user's repository.

## Decision
- A verified fix is shown as a diff and offered as a `.patch` download with `git apply` instructions (REQ-PRD-007, REQ-API-005).
- DryDock never writes to user repositories.
- A GitHub App that opens draft PRs is post-deadline roadmap.

## Alternatives considered
- GitHub App PRs now: needs write permissions and a review flow, and dilutes the MVP (seed §6.3).
- Copy-paste diffs only: works, but a `.patch` is directly usable.

## Consequences
- The user applies the patch manually. One extra step, stated in the UI.
- The write-permission risk is avoided entirely for the MVP.
