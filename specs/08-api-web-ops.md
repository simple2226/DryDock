# 08 — API, web and operations (API / WEB / OPS)

Source: `specs/_seed.md` §3, §11, §12, §13. Surface is frozen in `specs/02-contracts/openapi.yaml`.

## API (AREA = API)
- **REQ-API-001** — Auth endpoints: `GET /api/auth/github/login`, `GET /api/auth/github/callback`, `POST /api/auth/logout`, `GET /api/me`.
  *Verify:* OpenAPI contract test lists them; integration test runs the OAuth flow against a fake GitHub.
- **REQ-API-002** — Project endpoints: `POST`, `GET` (list), `GET /{id}`, `PATCH /{id}` (AI opt-in, policy), `DELETE /{id}`, `POST /{id}/verify-domain`.
  *Verify:* contract test; PATCH with unknown field returns 422.
- **REQ-API-003** — Scan endpoints: `POST /api/projects/{id}/scans` returns 202 and requires `Idempotency-Key`. `GET /api/scans/{id}`, `GET /api/scans/{id}/findings`.
  *Verify:* missing key returns 400; same key twice returns the same scan id without a second job.
- **REQ-API-004** — Finding endpoints: `POST /api/findings/{id}/fix` (202), `POST /{id}/dismiss` (requires reason), `POST /{id}/verify-live`.
  *Verify:* dismiss without reason returns 422; fix on a `PATCH_FAILED` finding returns 409.
- **REQ-API-005** — Fix job endpoints: `GET /api/fix-jobs/{id}`, `GET /api/fix-jobs/{id}/patch` (served as `text/x-patch` with `Content-Disposition: attachment`).
  *Verify:* content-type and disposition test.
- **REQ-API-006** — Share endpoints: `POST /api/scans/{id}/share` returns a token. `GET /api/r/{share_token}` is public, returns the redacted report, and is revocable (`DELETE /api/scans/{id}/share`).
  *Verify:* public access without a cookie succeeds; after revoke returns 404; payload has no secret values (REQ-SEC-005).
- **REQ-API-007** — `GET /api/evals/latest` is public and returns the latest full run with git SHA.
  *Verify:* unauthenticated test.
- **REQ-API-008** — `GET /api/healthz` returns 200 when the process is up. `GET /api/readyz` returns 200 only when Mongo responds to a ping.
  *Verify:* readyz test with Mongo stopped returns 503.
- **REQ-API-009** — All errors use RFC 9457 `application/problem+json` with `type`, `title`, `status`, `detail`, and `instance`.
  *Verify:* every error path in the test suite asserts the content type.
- **REQ-API-010** — Lists are cursor-based with a maximum page size of 100. A `limit` above 100 is rejected with `422` as `application/problem+json`; it is not clamped. This matches `maximum: 100` in `openapi.yaml`.
  *Verify:* pagination tests across 250 records.
- **REQ-API-011** — Every query filters by `owner_id` (REQ-SEC-006), except the two public endpoints in REQ-API-006 and REQ-API-007.
  *Verify:* cross-user tests.

## Web pages (AREA = WEB)
- **REQ-WEB-001** — Pages: sign in, projects list, project detail, scan view, finding detail, shared report, evals.
  *Verify:* Playwright smoke test visits each route.
- **REQ-WEB-002** — Project detail shows repo, live URL, domain verification instructions with a copy button, the AI opt-in with provider disclosure, and the policy editor.
  *Verify:* component tests and the Playwright smoke test.
- **REQ-WEB-003** — Scan view shows stage progress and a findings table filterable by severity, status and rule.
  *Verify:* filter test.
- **REQ-WEB-004** — Finding detail shows code evidence, dataflow, a confirmed or likely badge, triage rationale when present, a Fix button, a diff viewer, verification results, and a patch download with `git apply` instructions.
  *Verify:* snapshot test with a fixture finding.
- **REQ-WEB-005** — The shared report is public and shows only redacted content.
  *Verify:* see REQ-API-006.
- **REQ-WEB-006** — Polling every 2 s while a scan or fix job is `queued` or `running`. Polling stops at a terminal state.
  *Verify:* fake-timer test asserts 2 s cadence and that polling stops.
- **REQ-WEB-007** — Every state-changing request sends `X-DryDock-CSRF`.
  *Verify:* client test asserts the header.
- **REQ-WEB-008** — The layout works at phone width with a 16 px side gutter and no horizontal page scroll.
  *Verify:* Playwright visual check at 375 px.
- **REQ-WEB-009** — Sensitive values are displayed masked (store prefix and last four characters only).
  *Verify:* component test with a fixture secret.
- **REQ-WEB-010** — The web build has no server code, and all API calls go to `/api/*`.
  *Verify:* see REQ-ARCH-004.
- **REQ-WEB-011** — The `/evals` page shows per-rule P/R/F1, fix metrics by model, the ablation table, the git SHA and the run date, all from `GET /api/evals/latest`.
  *Verify:* snapshot test over a fixture payload.

## Operations (AREA = OPS)
- **REQ-OPS-001** — Environment variables: `MONGO_URL`, `SESSION_SECRET`, `PUBLIC_BASE_URL`, `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `LLM_MODEL_FIX`, `LLM_MODEL_TRIAGE`, `LLM_ALLOW_FREE_TIER_FOR_USER_CODE`, `DAILY_LLM_BUDGET_INR`, `SENTRY_DSN`, and `HOLDOUT_SEED` (eval only). `.env.example` is committed with placeholders only.
  *Verify:* config loader test lists the required set; `gitleaks` passes on `.env.example`.
- **REQ-OPS-002** — GitHub OAuth App env vars are named `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`. The OAuth App has no repository scope.
  *Verify:* login URL test (REQ-SEC-009).
- **REQ-OPS-003** — One Docker image. `api` and `worker` commands. The worker runs non-root with a read-only root filesystem (REQ-SEC-003).
  *Verify:* Docker test in T100.
- **REQ-OPS-004** — Deployment: web on Vercel with `/api/*` rewrite to the Railway API service; API and worker as two Railway services from the image. No platform-specific code.
  *Verify:* the rewrite config file is present (T101); the image runs without Vercel or Railway environment variables.
- **REQ-OPS-005** — CI order: lint and types, unit tests, `eval-detect` gate, dogfood scan, `pip-audit`, `npm audit`, `gitleaks`, then path-filtered `eval-fix` smoke.
  *Verify:* workflow file order test (T005 and T104).
- **REQ-OPS-006** — JSON logs with `request_id`, `scan_id` and `job_id` where applicable. Sentry is enabled when `SENTRY_DSN` is set.
  *Verify:* log-format test; Sentry init test with and without the DSN.
- **REQ-OPS-007** — The `llm_calls` collection feeds the metrics page and is retained for 90 days (TTL index).
  *Verify:* index test.

- **REQ-OPS-008** — `make setup` runs `uv sync` and succeeds on a clean checkout. `make check-fast` runs ruff check, ruff format --check, pyright on the product packages, and `pytest -m "not slow"`. It exits 0 on a green tree and finishes in under 30 s.
  *Verify:* `make setup` on a clean clone; `make check-fast` timed in CI, failing if over 30 s.
- **REQ-OPS-009** — `make check` runs `check-fast` plus every other suite that exists (test, test-contracts, test-openapi, test-engine, bench-count, ci-local). `make test` runs pytest. Pytest exit code 5 (no tests collected) counts as success until the first test lands.
  *Verify:* `make check` exits 0 on the scaffold and fails when a suite fails.
- **REQ-OPS-010** — `make eval-detect` runs the detection eval. With `RULE=<id>` it reports only that rule's row. An unknown rule id exits 2.
  *Verify:* `make eval-detect RULE=DD-AUTH` prints one rule row; `RULE=DD-NOPE` exits 2.
- **REQ-OPS-011** — `make eval-fix SUITE=smoke|full MODEL=gemini|claude` runs the fix eval. Missing or other values exit 2. The runner prints its cost estimate and remaining budget before it starts, and refuses to start over budget (REQ-EVAL-018).
  *Verify:* `make eval-fix` with no arguments exits 2 and starts no containers.
- **REQ-OPS-012** — `make bench-labels` regenerates every mutation variant and its label from the templates. The output is deterministic: running it twice changes nothing. Labels are never edited by hand.
  *Verify:* run twice and diff; a hand-edited label fails `bench/labels/check.py`.
- **REQ-OPS-013** — `make up` starts local MongoDB with `docker compose up -d mongo`. `make down` stops it. The compose file defines one `mongo` service with a named volume.
  *Verify:* `make up`, then a ping to the port succeeds, then `make down`.

## Non-goals
- Custom domains (platform subdomains only, seed §2).
- Multi-tenant admin console.
- Email notifications.
- SLA-backed uptime commitments.
