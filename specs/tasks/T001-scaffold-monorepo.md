# T001 — Scaffold the monorepo and tooling
Status: done
Spec: specs/01-architecture.md#stack-constraints (REQ-ARCH-012); specs/08-api-web-ops.md (REQ-OPS-001, REQ-OPS-008 to REQ-OPS-013)
Depends on: none
Track: ops
Model/effort: sonnet/medium
Touches: pyproject.toml, uv.lock, .python-version, Makefile, docker-compose.yml, packages/engine/, packages/probe/, packages/common/, apps/api/, apps/worker/, .gitignore, .env.example

## Goal
Create the uv workspace with the five Python product packages (`drydock-engine`, `drydock-probe`, `drydock-common`, `drydock-api`, `drydock-worker`), ruff, pyright and pytest configuration, a local MongoDB compose file, and a Makefile whose targets every later task uses.

## Acceptance
- [ ] Python 3.12 is pinned in `.python-version` and `requires-python` (REQ-ARCH-012)
- [ ] `make setup` runs `uv sync` and succeeds on a clean checkout (REQ-OPS-008)
- [ ] `make check-fast` runs ruff check, ruff format --check, pyright on the product packages, and `pytest -m "not slow"`. It exits 0 on the scaffold and finishes in under 30 s (REQ-OPS-008)
- [ ] `make check` runs `check-fast` plus every other suite that exists (test, test-contracts, test-openapi, test-engine, bench-count, ci-local). It exits 0 on the scaffold (REQ-OPS-009)
- [ ] `make test` runs pytest. Exit code 5 (no tests collected) counts as success until T002 lands (REQ-OPS-009)
- [ ] `make eval-detect` accepts optional `RULE=<id>`. Until T080 lands it prints `not yet implemented (T080)` and exits 0 (REQ-OPS-010)
- [ ] `make eval-fix` requires `SUITE=smoke|full` and `MODEL=gemini|claude`. Missing or other values exit 2. Until T082 lands it prints `not yet implemented (T082)` after validating (REQ-OPS-011)
- [ ] `make bench-labels` is declared here and implemented in T035 (REQ-OPS-012)
- [ ] `make up` runs `docker compose up -d mongo`; `make down` stops it. `docker-compose.yml` defines one `mongo` service with a named volume (REQ-OPS-013)
- [ ] `.env.example` contains the variable names from REQ-OPS-001 with placeholder values only (REQ-OPS-001)
- [ ] Every target above exists in the Makefile: `make -n <target>` succeeds for each (REQ-OPS-008 to REQ-OPS-013)
- [ ] Tests cite the REQ ids they prove

## Check
`make setup && make check`

## Notes
- Cross-platform fix (after review): the scaffold tests locate `make` with `shutil.which`, inherit `os.environ` for the child process (Windows needs SystemRoot and ComSpec), and skip with "make not installed" when `make` is missing. With `CI=true` a missing `make` fails the test instead of skipping. The Stop hook (`scripts/hooks/stop_check.py`) follows the same rule: no `make` on PATH prints one line and exits 2.

## Out of scope
- Any application logic.
- CI workflow files (T005).
