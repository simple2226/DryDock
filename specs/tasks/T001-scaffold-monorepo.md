# T001 — Scaffold the monorepo and tooling
Spec: specs/01-architecture.md#stack-constraints (REQ-ARCH-012)
Depends on: none
Track: ops
Model/effort: sonnet/medium
Touches: pyproject.toml, uv.lock, Makefile, packages/engine/, packages/probe/, apps/api/, apps/worker/, apps/web/, .gitignore, .env.example

## Goal
Create the uv workspace with `packages/engine`, `packages/probe`, `apps/api`, `apps/worker`, plus ruff, pyright and pytest configuration, and a Makefile whose targets every later task uses.

## Acceptance
- [ ] Python 3.12 is pinned; `uv sync` succeeds on a clean checkout (REQ-ARCH-012)
- [ ] `make check` runs ruff, pyright and pytest and exits 0 on the empty scaffold (REQ-ARCH-012)
- [ ] Makefile defines targets: `check`, `test`, `test-contracts`, `test-openapi`, `test-engine`, `eval-detect`, `eval-fix`, `bench-count`, `bench-variants`, `ci-local` (each may be a stub that exits 0 until its task lands)
- [ ] `.env.example` contains the variable names from REQ-OPS-001 with placeholder values only (REQ-OPS-001)
- [ ] Tests cite the REQ ids they prove

## Check
`make check`

## Out of scope
- Any application logic.
- CI workflow files (T005).
