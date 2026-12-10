# Developer entry points (REQ-OPS-008 to REQ-OPS-013). Recipes run under POSIX sh.
# On Windows, run make from Git Bash (or inside Claude Code). PowerShell is not supported.
# Git Bash does not ship GNU make; install it (winget package ezwinports.make) and open a new shell.
SHELL := sh
.DEFAULT_GOAL := check-fast

PRODUCT := packages/engine packages/probe packages/common apps/api apps/worker

.PHONY: setup check-fast check test test-contracts test-openapi test-engine bench-count test-bench-db bench-variants bench-labels eval-detect eval-fix ci-local up down

# REQ-OPS-008: install the workspace.
setup:
	uv sync

# REQ-OPS-008: fast gate, budget under 30 s. Pytest exit 5 (no tests collected) is a pass.
check-fast:
	uv run ruff check $(PRODUCT)
	uv run ruff format --check $(PRODUCT)
	uv run pyright
	uv run pytest -q -m "not slow" || { rc=$$?; [ $$rc -eq 5 ] || exit $$rc; }

# REQ-OPS-009: everything that exists.
check: check-fast
	$(MAKE) test test-contracts test-openapi test-engine bench-count ci-local

# REQ-OPS-009: full pytest run.
test:
	uv run pytest -q || { rc=$$?; [ $$rc -eq 5 ] || exit $$rc; }

# REQ-DSL-011, REQ-ENG-012, REQ-EVAL-003, REQ-AGT-012: contract schemas are valid and enforced.
test-contracts:
	uv run pytest packages/engine/tests/contracts -q

# REQ-API-001 to REQ-API-011: the OpenAPI contract is valid and complete.
test-openapi:
	uv run pytest apps/api/tests/contract -q

test-engine:
	@echo "test-engine: not yet implemented (T010)"

# REQ-EVAL-001, REQ-EVAL-008, REQ-EVAL-010: vulnshop has 15 seeds across the 8 MVP rules.
bench-count:
	uv run python bench/vulnshop/count_seeds.py

# REQ-EVAL-031: vulnshop's DB layer runs on mongomock-motor through its Motor client. Runs the
# backend acceptance tests, vulnshop's functional suite and the whole clean twin (vulnshop's
# exploit tests are left out: they fail on vulnshop by design).
test-bench-db:
	cd bench/vulnshop && uv run pytest tests/test_db_backend.py tests/test_functional.py -q
	cd bench/vulnshop-clean && uv run pytest tests/ -q

bench-variants:
	@echo "bench-variants: not yet implemented (T036)"

# REQ-OPS-012: regenerate mutation variants and labels (implemented in T035).
bench-labels:
	@echo "bench-labels: not yet implemented (T035)"

# REQ-OPS-010: detection eval; RULE=<id> reports one rule only (implemented in T080).
eval-detect:
	@echo "eval-detect$(if $(RULE), RULE=$(RULE),): not yet implemented (T080)"

# REQ-OPS-011: fix eval; SUITE and MODEL are validated before anything starts.
eval-fix:
	@case "$(SUITE)" in smoke|full) ;; *) echo "SUITE must be smoke or full (got '$(SUITE)')" >&2; exit 2 ;; esac
	@case "$(MODEL)" in gemini|claude) ;; *) echo "MODEL must be gemini or claude (got '$(MODEL)')" >&2; exit 2 ;; esac
	@echo "eval-fix SUITE=$(SUITE) MODEL=$(MODEL): not yet implemented (T082)"

# REQ-ARCH-001, REQ-ARCH-002, REQ-ARCH-013, REQ-EVAL-004, REQ-EVAL-009: boundaries and guards.
# PYTHONUTF8: import-linter's rich output crashes with a cp1252 error on Windows when stdout is
# redirected, which turned a passing contract into a failed exit code.
ci-local:
	PYTHONUTF8=1 uv run lint-imports
	uv run python scripts/guards.py
	uv run pytest scripts/tests -q

# REQ-OPS-013: local MongoDB.
up:
	docker compose up -d mongo

down:
	docker compose down
