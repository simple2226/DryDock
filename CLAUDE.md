# DryDock

Security scanner for FastAPI + MongoDB + React apps: static analysis, live probing of owner-verified domains, and an LLM fix agent whose patches are verified by rescanning.

# Phase
BUILD. Specs in `specs/` are the source of truth. Requirement ids are `REQ-<AREA>-<nnn>`.
Work follows `specs/tasks/README.md`: one task at a time, through `/do-task <id>`.
Each task file's `Status:` line is the source of truth (`todo | in-progress | done | blocked`).
PROGRESS.md is updated only on main.

# Layout
- `packages/engine` (drydock_engine): pure rule engine.
- `packages/probe` (drydock_probe): SSRF-safe HTTP client and live checks.
- `packages/common` (drydock_common): shared logging and Sentry helpers.
- `apps/api` (drydock_api): FastAPI service. `apps/worker` (drydock_worker): job loop, scan pipeline, fix agent.
- `apps/web`: React + Vite frontend (added by T090).
- `bench/`: ShipBench corpus (vulnshop, labels, mutations).
- `specs/02-contracts/`: frozen interfaces (JSON Schema, OpenAPI, Mongo, engine API).
- `docs/decisions/`: ADRs.

# Commands
Run make from Git Bash (or inside Claude Code). PowerShell is not supported.
GNU make must be installed (winget package `ezwinports.make`).

- `make setup`: `uv sync` the workspace.
- `make check-fast`: ruff check and format, pyright, `pytest -m "not slow"`. Under 30 s. Runs on every stop.
- `make check`: check-fast plus every suite that exists.
- `make test`: full pytest.
- Single test: `uv run pytest packages/common/tests/test_scaffold.py::test_check_fast_runs_the_four_gates -q`
- `make eval-detect [RULE=DD-AUTH]`: detection eval, optionally one rule.
- `make eval-fix SUITE=smoke|full MODEL=gemini|claude`: fix eval. Full runs with Claude need the user's go-ahead.
- `make bench-labels`: regenerate mutation variants and labels (T035).
- `make up` / `make down`: local MongoDB via docker compose.

A suite that is not built yet prints `not yet implemented (Txxx)` and exits 0.

# Hard rules
- The scanner never executes code from scanned repositories.
- `packages/engine` is pure: no IO, no network, no LLM calls.
- Engine and agents never read bench labels or special-case fixture paths.
- Every Mongo query in the API is scoped by `owner_id`.
- Full secret values are never logged or persisted.
- `bench/holdout/` is read only by the final eval run. Never commit `.env`.

# Conventions
- Every test docstring cites the REQ ids it proves.
- Edit only inside a task's `Touches` paths. If another file must change, stop and say why.
- Commits: `<id>: <title>`, REQ ids in the body, Co-Authored-By trailer. Do not push unless asked.
- Hooks: PostToolUse formats and lint-fixes edited `.py` files. Stop runs `make check-fast` and blocks on failure.
- Permission deny rules live in `.claude/settings.json`. Do not loosen them.
