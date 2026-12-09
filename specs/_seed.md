# DryDock — Seed Document

> **For Claude Code:** Every decision in this file is final. Turn it into `specs/00`–`specs/08`,
> ADR files in `docs/decisions/`, and task files in `specs/tasks/`, following `CLAUDE.md`.
> Do not reopen decisions and do not interview. If two statements in this file contradict each
> other, stop and report the exact lines. Keep every "Why:" line: each becomes an ADR rationale.

**Deadline:** Thursday 10 December 2026, 23:59 IST.

---

## 1. Product

### 1.1 Problem
Vibe-coding platforms (Emergent, Lovable, Bolt, Replit) let non-engineers ship full-stack apps whose
code nobody has read. These apps routinely ship with broken access control, exposed data and leaked secrets:
- Lovable sample of 1,645 apps: 170 exposed personal data to anyone; ~70% had RLS disabled (2025).
- Cybernews scan: 24,664 of 34,545 Supabase-backed Lovable projects returned records without auth.
- Astra pentest of an Emergent-built app (Q2 2026): object-level access broken by swapping IDs,
  pagination bypass to a full DB dump, password hashes leaked, sessions valid after logout,
  CORS reflecting arbitrary origins with credentials.
- Emergent's public docs give users a manual pre-launch checklist; there is no automated security scan.
  Replit ships a pre-publish scan, so the category matters to platforms.

### 1.2 Users
- **Primary:** builders on vibe-coding platforms who cannot audit their own code.
- **Secondary:** developers reviewing AI-generated FastAPI/Mongo/React code before shipping.

### 1.3 What DryDock does
1. **Scans** a GitHub repo with a deterministic rule engine built for Emergent's stack (FastAPI + MongoDB + React).
2. **Confirms** findings against the live app, read-only, on domains the user has proven they own.
3. **Fixes** findings on demand with an LLM agent; every patch is verified by rescanning.
4. **Delivers the verified fix** as a reviewable diff and a downloadable `.patch` the user applies with `git apply`.
5. **Publishes its own accuracy**: detection precision/recall and fix success from a labelled benchmark.

Why the name: a dry dock is where a ship is inspected and repaired before it goes back to sea.

### 1.4 Differentiators
Existing tools (vibeappscanner, VibeEval, Astra) are mostly black-box URL scanners without published accuracy.
- Code + live correlation → findings are `confirmed` or `likely`.
- Verified fixes: a patch counts only if the rescan clears it and nothing new appears.
- Published, CI-gated evals for detection and for the fix agent, including a holdout set the coding agent never saw.

### 1.5 Mapping to Emergent's six hard problems
| # | Their problem | DryDock answer |
|---|---|---|
| 01 | Agent building | LangGraph fix agent: plan → gather context → patch → verify → reflect |
| 02 | Agent harness | Iteration/token budgets, Mongo checkpointing, resumable jobs, deterministic verifier, lease-based job queue |
| 03 | Evals | ShipBench: seeded + mutated + holdout cases; SWE-bench-style F2P/P2P fix tasks; ablations; CI gates |
| 04 | Compute | Isolated worker, ephemeral clones, `--network none` eval containers, CPU/memory/time caps |
| 05 | Shipping | The product: catches what unreviewed code got wrong and hands back a proven fix |
| 06 | Security & scale | DryDock's own threat model, SSRF guard, zero repo-scope sign-in, quotas, load test, dogfood scan in CI |

### 1.6 Non-goals
- Executing scanned repositories' code in production.
- Languages other than Python (backend) plus secret scanning of JS bundles.
- Inter-procedural taint analysis.
- Private repositories. Sign-in requests no repository scope; repos are cloned anonymously.
- Writing to user repositories (branches, commits, PRs). Fixes are delivered as patches; the user applies them.
- Active probing of domains the user has not verified.
- Load or stress testing of user apps.

### 1.7 Success metrics (targets; numbers are reported only after measurement)
- Detection: recall ≥ 0.90 and precision ≥ 0.85 on seeded+mutated cases; ≤ 1 false positive on the clean twin.
- Holdout: reported as measured.
- Fix agent: verified-fix rate ≥ 70%; regression rate ≤ 5%; resolve rate and false-fix rate reported.
- Performance: p95 scan time < 60 s for repos ≤ 300 Python files.
- Cost: LLM cost per fix reported in ₹.

---

## 2. Stack and platform decisions

| Concern | Decision | Why |
|---|---|---|
| Language/tooling | Python 3.12, `uv`, `ruff`, `pyright`, `pytest` | Same language as the target apps; stdlib `ast` for analysis |
| API | FastAPI + Pydantic v2 | Mirrors Emergent's stack; OpenAPI out of the box |
| DB driver | PyMongo async API (`AsyncMongoClient`) | Motor is deprecated in favour of PyMongo's native async API |
| Database | MongoDB Atlas (M0 for the demo) | Emergent's default DB; flexible finding schema; TTL indexes |
| Job queue | Mongo-backed lease queue, written in-house | One fewer service; atomic leases make it crash-safe; explainable line by line. At scale: Redis/SQS |
| Rate limiting | Fixed-window counters in Mongo with TTL index | Same reasoning; Redis at scale |
| Agents | LangGraph + `langgraph-checkpoint-mongodb` | Explicit state machine, resumable runs, `interrupt()` for approval, step traces |
| GitHub integration | GitHub **OAuth App** for sign-in only, no repository scope; public repos cloned anonymously | Smallest possible permission footprint: DryDock never holds a token that can read private code or write to any repo |
| Fix model | Anthropic **Claude Sonnet 5.5** (`claude-sonnet-5-5`) | Strongest coding model within the budget; Anthropic API does not train on inputs |
| Triage model | Anthropic **Claude Haiku 5.5** (`claude-haiku-5-5`) on the paid tier for user-code triage in production. **Gemini Flash** (Gemini API free tier, exact model ID set via env) is used only on ShipBench, for the triage on/off ablation and the fix-model comparison | Haiku is paid-tier, so user code never reaches a free-tier provider; Gemini's free tier keeps benchmark volume at zero cost |
| LLM layer | `llm.py` adapter with two providers (Anthropic, Google), structured JSON output, per-call cost and latency logging, retry with backoff on 429, per-provider token-bucket throttle | Swap models per role and per ablation without touching agent code |
| Frontend | React + Vite + TypeScript + Tailwind, static build | Small attack surface; no server code in the frontend |
| Hosting | Web on **Vercel**; API and worker on **Railway** as two services from one Docker image | Vercel rewrites give same-origin; Railway runs Docker without sleep; nothing platform-specific in code |
| Same-origin | Vercel rewrite `/api/*` → Railway API service; platform subdomains, no custom domain | Browser sees one origin → `SameSite=Lax` cookies and no CORS surface |
| Progress updates | Polling every 2 s | SSE through rewrites and proxies is fragile; 2 s latency is acceptable |
| Observability | Sentry; JSON logs with `request_id`/`scan_id`/`job_id`; `llm_calls` collection | Feeds the metrics page and debugging |
| CI | GitHub Actions | Lint, types, tests, eval gate, dogfood scan, dependency audit, secret scan |

### 2.1 LLM budget and data policy
- Credits: Anthropic one-time new-account credit; Gemini free tier. More credit is bought only if the
  eval plan in §9.3 cannot complete.
- **Budget guard:** every call is costed in `llm_calls`. The eval runner estimates a run's cost before it
  starts and refuses to start if it exceeds remaining budget. `DAILY_LLM_BUDGET_INR` is a hard kill-switch in production.
- **Data policy:** Gemini free-tier inputs may be reviewed by humans and used to improve Google's products.
  Therefore: (1) every LLM input is redacted (secrets removed); (2) AI features are **opt-in per project**
  with a consent screen naming the provider; (3) each provider is tagged `free_tier: true|false` in config,
  and `LLM_ALLOW_FREE_TIER_FOR_USER_CODE=false` in production routes user-repo calls only to non-free-tier
  providers; free tier is used for the benchmark (our own synthetic code) and the demo project.

---

## 3. Architecture

```
 React (Vercel) ──/api/* rewrite──▶ API service (FastAPI, Railway)
                                     │  GitHub OAuth sign-in, server-side sessions, owner-scoped
                                     │  queries, quotas, Idempotency-Key
                                     ▼
                                MongoDB Atlas ◀───────────── Worker service (same image, `worker` cmd)
                                users, sessions, projects,     lease-based job loop:
                                scans, findings, jobs,         scan pipeline + fix agent (LangGraph)
                                llm_calls, eval_runs,
                                audit, checkpoints
```

### 3.1 Scan pipeline (worker)
Each stage is timed, logged and idempotent per `(scan_id, stage)`:
1. **fetch** — anonymous HTTPS clone of a public repo. Check size via the GitHub API first (≤ 50 MB); shallow clone
   `--depth 1 --no-tags`, no submodules; pin the commit SHA; ≤ 2,000 files, ≤ 1 MB each; skip binaries;
   never follow symlinks outside the clone; delete the clone when the scan ends.
2. **index** — parse Python files with `ast` → `RouteIndex`.
3. **static** — run enabled rules (built-in + custom) → candidate findings.
4. **bundle** — if `live_url` is set: fetch `index.html` → script sources → JS bundles (≤ 5 files, ≤ 5 MB each) → secret scan.
5. **probe** — only if the domain is verified: OpenAPI-driven checks (§5).
6. **correlate** — static finding with a matching live result → `confirmed`; otherwise `likely`.
7. **triage** — only if the project opted in to AI features (§8.3).
8. **report** — persist findings, stage timings and cost; mark the scan `done`.

### 3.2 Job queue
`jobs` collection: `{_id, type: scan|fix, payload, status: queued|running|done|failed|dead, attempts,
lease_owner, lease_expires_at, run_after, created_at}`. The worker claims a job with one atomic
`find_one_and_update` on `{status: queued, run_after ≤ now}` or `{status: running, lease_expires_at < now}`.
A heartbeat extends the lease every 10 s (lease 30 s). After 3 attempts a job becomes `dead`.
Stages are idempotent, so retries are safe.
Why: crash-safe without extra infrastructure; this is the agent-harness concern applied to the backend.

---

## 4. Rule engine (`packages/engine`, pure: no IO, network or LLM)

### 4.1 Core types
- Input: list of `SourceFile {path, text}` plus `Config`.
- `RouteIndex`: every route with `{methods, full_path, handler (file, lineno, function), dependencies
  (resolved names, inherited from router and include_router), path_params, body_params (name, annotation),
  decorator kwargs (response_model, …)}`; plus app-level facts: CORSMiddleware configuration, routers and
  prefixes, Mongo collections referenced.
  Handles `FastAPI()`, `APIRouter(prefix=, dependencies=)`, `include_router(r, prefix=, dependencies=)`,
  `@x.get/post/put/patch/delete/api_route(methods=…)`, `Depends()`/`Security()` defaults and `Annotated[..., Depends(...)]`.
- **Auth dependency detection:** name in `config.auth_dependencies` (defaults: `get_current_user`,
  `get_current_active_user`, `require_user`, `require_admin`, `verify_token`, `current_user`), or the
  dependency function calls `jwt.decode` or uses `OAuth2PasswordBearer`/`HTTPBearer`.
- `Rule` protocol: `id`, `title`, `severity_default`, `owasp`, `cwe`, `check(index, files, config) -> list[Finding]`.
  One rule per file in `packages/engine/rules/`. Custom DSL rules compile to the same protocol.
- `Finding`: `rule_id, title, severity (critical|high|medium|low|info), confidence (high|medium|low),
  status (likely|confirmed|dismissed), location {file, start_line, end_line, route?: {method, path}},
  evidence {snippet ≤ 5 lines with secrets redacted, dataflow: [step]}, owasp, cwe, remediation_hint,
  fingerprint` — hash of rule + file + route + normalised snippet, stable across scans.

### 4.2 Built-in rules (MVP: 8)
Target style: Emergent-generated apps (`server.py` or routers, `APIRouter(prefix="/api")`, Motor/PyMongo
async, UUID string ids, Pydantic models, `CORSMiddleware` configured from env).

| ID | OWASP API 2023 | Detects | Logic (intra-procedural) |
|---|---|---|---|
| DD-AUTH | API5 | Route without auth | No auth dependency and not in `public_routes`. State-changing method → high. GET reading a `sensitive_collections` collection → high; other GETs → medium |
| DD-IDOR | API1 | Object read/changed by path id without owner check | Authenticated route; Mongo call (`find_one`, `update_one`, `delete_one`, `find_one_and_*`, `replace_one`) whose filter uses a path param and has no `owner_fields` key bound to the auth-dependency value. Suppressed when a post-fetch comparison of an owner field with the auth value raises or returns. Update/delete → critical, read → high |
| DD-NOSQLI | CWE-943 | Operator injection | Taint sources: `await request.json()`, params annotated `dict`/`Dict`/`Any`/untyped `Body()`, `json.loads(...)`. Sinks: filter argument of find/count/update/delete calls, `$match` stages in `aggregate`. Params typed `str`/`int` are safe because FastAPI coerces them |
| DD-MASS | API3 | Mass assignment | `{"$set": X}` or `insert_one(X)` where X is `body.dict()`/`model_dump()`/`**payload`/raw JSON without include/exclude, and the model is untyped or contains a protected field (`role`, `is_admin`, `owner_id`, `user_id`, `credits`, `balance`, `plan`) |
| DD-CORS | API8 | Credentialed wildcard CORS | `allow_origins` contains `"*"` or `allow_origin_regex` matches everything, with `allow_credentials=True` → high. Env default `'*'` (`os.environ.get('CORS_ORIGINS', '*')`) → medium. Live confirmation: request with `Origin: https://evil.example` and a cookie; origin echoed with `Access-Control-Allow-Credentials: true` |
| DD-SECRET | API8 / CWE-798 | Hardcoded secrets | Regex catalog (AWS `AKIA…`, Stripe `sk_live_`, OpenAI `sk-…`, GitHub `ghp_`/`github_pat_`, Slack `xox…`, Google `AIza…`, PEM private keys) plus literal assignment to names matching `*SECRET*`/`*KEY*`/`*TOKEN*` with length ≥ 16 and Shannon entropy ≥ 3.5; committed `.env` files (`.env.example` placeholders excluded) |
| DD-BUNDLE | API8 / CWE-200 | Secrets shipped to browsers | Same catalog on live JS bundles, with classification: secret-class keys (`sk_live_`, OpenAI, AWS secret) → critical; publishable keys (`pk_live_`, Firebase web `AIza` config) → info. Why: avoids the classic false positive on keys that are public by design |
| DD-LEAK | API3 | Sensitive fields returned | Route returns the result of `find`/`find_one` on a collection into which a document containing `sensitive_fields` keys is inserted elsewhere, with no excluding projection and no `response_model` that omits them |

### 4.3 Extra rules (built after the MVP detection gate is green, in this order)
DD-PAGE (unbounded `find()` or uncapped user `limit`, API4) · DD-JWT (hardcoded secret, no `exp`,
`verify_signature: False`, expiry > 24 h, API2) · DD-RATE (auth/LLM endpoints without a limiter, API4) ·
DD-HEADERS (live: missing CSP/HSTS/XCTO, low) · DD-DOCS (`/docs` or `openapi.json` exposed in production, info).

### 4.4 Known limitations (stated in README and the demo)
Intra-procedural only; dynamically registered routes are not resolved; auth implemented as custom
middleware lowers confidence instead of being understood; name-based auth detection can be fooled.

---

## 5. Live probe (`packages/probe`)

- **Domain verification:** each project gets a random token (stored hashed). The user serves
  `https://<domain>/.well-known/drydock-<project_id>.txt` containing it. Active checks run only on verified
  domains. Unverified domains get only the passive bundle fetch, which any browser performs.
- **SSRF-safe client:** http/https only, ports 80/443; resolve DNS and reject private, loopback, link-local,
  CGNAT and cloud metadata ranges (including `169.254.169.254` and IPv6 equivalents); re-validate every
  redirect (max 3); connect to the validated IP to close the DNS-rebinding window; 5 s timeout; 1 MB body cap.
- **Budgets:** ≤ 2 requests/s, ≤ 200 requests per scan; GET, HEAD and OPTIONS only;
  User-Agent `DryDock/1.0 (+<public_base_url>)`; every request recorded in `audit_log`.
- **Checks:** fetch `/openapi.json` (FastAPI default) and call every parameter-free GET without auth,
  recording which return 2xx with data; CORS reflection test; bundle secret scan.

---

## 6. Configurable checks

### 6.1 Layer 1 — policy (`drydock.yaml` in the repo root, or project settings in the UI; UI overrides file)
```yaml
rules:
  DD-RATE: { enabled: false }
  DD-PAGE: { severity: low }
auth_dependencies: [get_current_user, require_admin]
owner_fields: [user_id, owner_id, org_id]
public_routes: ["/api/health", "/api/auth/*", "/docs"]
sensitive_collections: [users, orders, payments]
sensitive_fields: [password, hashed_password, api_key]
```

### 6.2 Layer 2 — declarative custom rules
Compiled to the `Rule` protocol; user code is never executed. Closed grammar, validated by JSON Schema;
invalid configs are rejected with the exact path and reason.
```yaml
custom_rules:
  - id: ACME-ADMIN-001            # any prefix except DD-
    title: Admin routes require admin role
    severity: critical
    match:                         # every key present must match
      path: "/api/admin/**"        # glob on full route path
      methods: [POST, PUT, PATCH, DELETE]
      mongo_call: [find, find_one]
      collection: payments
      calls: ["openai.*"]          # dotted-name globs
    require:                       # a finding is emitted if ANY clause fails
      dependency_any: [require_admin]
      projection_excludes: [card_token]
      route_decorator_any: [limiter.limit]
```

### 6.3 Scope boundary
Live assertions with test accounts (cross-user requests) and plain-English rule compilation (Layer 3) are
**post-deadline roadmap items**, together with a GitHub App that opens draft PRs for verified fixes.
Why: each needs extra secrets handling, permissions or LLM evaluation that would dilute the MVP; the
deterministic live checks in §5 already confirm findings, and a `.patch` delivers the fix.

---

## 7. Finding lifecycle and capabilities
```
OPEN → PATCH_PROPOSED → PATCH_VERIFIED → RESOLVED → FIXED_LIVE
              ↘ PATCH_FAILED
OPEN → DISMISSED (user, with reason)
```
- **Scan:** read-only.
- **Fix on demand:** one finding, or "fix all critical". Output: diff, downloadable `.patch`.
- **Verify patch (automatic):** apply in memory → `ast.parse` touched files → rescan the patched snapshot →
  target fingerprint gone, no new finding ≥ medium, diff only in allowed files, ≤ 80 changed lines.
- **Deliver:** diff viewer plus `.patch` download with `git apply` instructions.
- **Resolve:** the next scan of the repo no longer contains the finding's fingerprint → `RESOLVED`.
- **Verify live:** after redeploy, re-run the matching probe check → `FIXED_LIVE`.
- Production never runs user tests (that would execute untrusted code). Tests run only in the eval harness.

---

## 8. Agents

### 8.1 Fix agent (LangGraph, in the worker)
Graph: `plan → gather_context → propose_patch → verify → (pass) finalize | (fail, budget left) reflect →
propose_patch | (budget spent) give_up`.
- **State:** `finding, snapshot_id, allowed_files, plan, context[], attempts[{diff, verify_result}],
  budget {max_iterations: 3, max_tokens: 60_000}, outcome, cost`.
- **Allowed files:** the finding's file plus local modules it imports directly. Read access to those;
  write (patch) access to the finding's file and imported local modules only.
- **Tools (read-only, scoped to the snapshot):** `read_file(path, start, end)`, `find_symbol(name)`,
  `list_routes()`, `get_rule_doc(rule_id)`.
- **LLM output schema:** `{strategy, diff (unified), rationale}`.
- **Verify node is deterministic code** (§7); its error messages feed `reflect`.
- **Checkpointer:** MongoDB, `thread_id = fix_job_id` → resumable after a worker crash; each step is a trace.

### 8.2 Prompt-injection posture
Repo content is untrusted data, wrapped and labelled as such in prompts; secrets are redacted before any
LLM call; the LLM has no write or network tools; outputs are schema-validated; patches are limited to
allowed files; the model never writes to the user's repository — the user applies the patch.

### 8.3 Triage (opt-in AI feature)
Claude Haiku 5.5 (paid tier) explains exploitability per finding. In production it is the only provider that receives user code for triage. Env: `LLM_MODEL_TRIAGE=claude-haiku-5-5` in production; the eval runner may override the triage model to Gemini Flash, on ShipBench only. Triage may lower severity by at most one level, never below
`low`, never on `critical`; every change is marked `ai_adjusted` with the rationale; nothing is hidden.

---

## 9. Evals — ShipBench

### 9.1 Corpus (`bench/`)
- `vulnshop/`: small FastAPI + Mongo + React app in Emergent style with 15 seeded vulnerabilities across
  the 8 MVP rules, a functional pytest suite (P2P) and one exploit test per vulnerability (F2P).
- `vulnshop-clean/`: the same app with every vulnerability fixed; any finding here is a false positive.
- `labels/vulnshop.yaml`, kept apart from code:
  ```yaml
  - id: VS-007
    rule: DD-IDOR
    file: backend/routers/orders.py
    route: GET /api/orders/{order_id}
    lines: [41, 47]
    severity: high
    exploit_test: tests/exploits/test_vs007.py::test_cross_user_read_blocked
  ```
- `mutate.py`: mutation templates applied to `vulnshop-clean`, one mutation per variant so labels are exact:
  `M-AUTH-DROP`, `M-IDOR-DROP-OWNER`, `M-NOSQLI-RAWDICT`, `M-MASS-DUMP`, `M-CORS-STAR`, `M-SECRET-INLINE`,
  `M-LEAK-NOPROJ`. Each template = applicability predicate + AST transform + label emitter + exploit-test
  generator. Target: ≥ 100 variants.
- **Holdout:** variants generated from `HOLDOUT_SEED` (never committed) into `bench/holdout/`, which Claude
  Code is denied from reading. Generated only for the final evaluation run.
- **Fixture secrets:** stored as template placeholders (`{{FAKE_STRIPE_LIVE}}`) and rendered at eval time,
  so GitHub push protection never blocks a commit while rendered values still match the regexes.
- **Test database:** `mongomock-motor`, so eval containers run with `--network none`. Fallback rule: if the
  bench test suite cannot pass on `mongomock-motor` (acceptance test in the bench task), switch to a Mongo
  service container on an internal Docker network with no egress.
- **Live demo target:** `vulnshop` deployed separately, labelled as deliberately vulnerable, fake seed data
  only, reset on every deploy, domain verification file served.

### 9.2 Detection eval (`make eval-detect`)
A finding matches a label when `rule_id` and file are equal and line ranges overlap (or the route is equal).
Output per rule and overall: TP, FP, FN, precision, recall, F1 (micro and macro), false positives on the
clean twin, runtime. Deterministic → exact CI gate.

### 9.3 Fix-agent eval (`make eval-fix SUITE=smoke|full MODEL=claude|gemini`)
SWE-bench-style task = snapshot + finding + F2P exploit test(s) + P2P functional tests.
Runner: fresh Docker container per trial (`--network none`, 1 CPU, 1 GB, 120 s). Every run is tagged with a
config hash (model, prompt version, graph version, budgets).
**Run plan (fits the credit budget):**
- Gemini Flash: smoke (20 tasks, k=1) on every agent change; full (40 tasks, k=3) for the final report.
- Claude Sonnet 5.5: smoke (20 tasks, k=1) for the final model comparison; full only if more credit is bought.
- Production fix model stays Claude Sonnet 5.5; the report states which model produced which numbers.

### 9.4 Metrics
| Area | Metric |
|---|---|
| Outcome | resolve rate (all F2P ∧ all P2P pass), pass@1, pass@3 |
| Verifier trust | **false-fix rate**: verifier said fixed but the exploit test still passes |
| Safety | regression rate (a P2P test broke); out-of-scope edits (must be 0) |
| Trajectory | steps, tool calls, invalid tool calls, retries, give-up rate, patch size |
| Cost | tokens, ₹ per task, p50/p95 latency |
| Detection | per-rule P/R/F1, false positives on clean twin, holdout P/R |
| Platform | p50/p95 scan time by repo size, job success %, duplicate scans (0), k6 RPS/p95/error rate |

### 9.5 Ablations (one table row each)
Reflection on/off · context tools on/off · max iterations 1 vs 3 · Claude Sonnet 5.5 vs Gemini Flash (smoke) ·
triage on/off (precision at equal recall).

### 9.6 CI gates
- `eval-detect` on every PR: fails if overall recall drops or any rule's precision drops > 5 points.
- `eval-fix` smoke on Gemini for PRs touching `apps/worker/agents/**`: fails if resolve rate drops > 5 points
  or any out-of-scope edit appears.
- Results stored in `eval_runs` and `evals/report.md`; the public `/evals` page shows the latest full run with its git SHA.

---

## 10. DryDock's own security (each row becomes REQ-SEC-xxx with a test)
| Threat | Control |
|---|---|
| SSRF via live URL or redirects | §5 SSRF-safe client |
| DryDock used to attack third parties | Verified domains only, read-only methods, budgets, identifying UA, audit log |
| Malicious repos (size bombs, symlinks, huge files) | §3.1 caps; no code execution; worker non-root with read-only root FS except `/tmp` |
| Prompt injection from repo content | §8.2 |
| Leaking discovered secrets | Store prefix + hash only; redaction in UI, logs, shared reports, LLM inputs |
| IDOR in DryDock's API | Every query filters `owner_id`; cross-user pytest for every endpoint |
| Session theft or fixation | Server-side sessions; cookie `HttpOnly; Secure; SameSite=Lax`; rotate on login; delete on logout; 7-day absolute TTL |
| CSRF | Same-origin via rewrite + `SameSite=Lax` + Origin check + required `X-DryDock-CSRF` header on state-changing requests |
| Sign-in flaws | OAuth `state` verified (random, single-use, bound to the pre-login session); no repo scope requested; user token discarded after identity lookup |
| Cost DoS | Per-user quotas (10 scans/day, 20 fixes/day), per-job token cap, global daily LLM budget kill-switch |
| Third-party data handling | AI features opt-in per project; free-tier providers barred from user code in production (§2.1) |
| Headers | CSP, HSTS, `X-Content-Type-Options`, `frame-ancestors 'none'`, `Referrer-Policy` |
| Supply chain | Pinned dependencies, `pip-audit`, `npm audit`, gitleaks in CI |
| Dogfooding | DryDock scans its own repo in CI; merge requires 0 high/critical findings |

---

## 11. API surface (owner-scoped unless marked public)
- Auth: `GET /api/auth/github/login`, `GET /api/auth/github/callback`, `POST /api/auth/logout`, `GET /api/me`
- Projects: `POST /api/projects`, `GET /api/projects`, `GET /api/projects/{id}`, `PATCH /api/projects/{id}`
  (AI opt-in, policy), `DELETE /api/projects/{id}`, `POST /api/projects/{id}/verify-domain`
- Scans: `POST /api/projects/{id}/scans` (202, `Idempotency-Key` required), `GET /api/scans/{id}`, `GET /api/scans/{id}/findings`
- Findings: `POST /api/findings/{id}/fix` (202), `POST /api/findings/{id}/dismiss`, `POST /api/findings/{id}/verify-live`
- Fix jobs: `GET /api/fix-jobs/{id}`, `GET /api/fix-jobs/{id}/patch`
- Sharing: `POST /api/scans/{id}/share` → `GET /api/r/{share_token}` (**public**, redacted, revocable)
- Evals: `GET /api/evals/latest` (**public**)
- Health: `GET /api/healthz`, `GET /api/readyz`
Errors use RFC 9457 `application/problem+json`. Pagination is cursor-based with a maximum page size of 100.

### 11.1 Collections and key indexes
`users` (github_id unique) · `sessions` (TTL on expires_at) ·
`projects` (owner_id) · `scans` (owner_id+created_at; idempotency_key unique per owner) ·
`findings` (scan_id; fingerprint) · `jobs` (status+run_after; lease_expires_at) · `llm_calls` (job_id) · `eval_runs` (created_at) · `audit_log` (project_id+ts) ·
`rate_limits` (TTL) · LangGraph checkpoint collections.

---

## 12. Web pages
Sign in · Projects list · Project detail (repo, live URL, domain-verification
instructions with copy button, AI opt-in with provider disclosure, policy editor) · Scan view (stage progress,
findings table filterable by severity/status/rule) · Finding detail (code evidence, dataflow, confirmed/likely
badge, triage rationale, Fix button, diff viewer, verification results, download patch with `git apply`
instructions) · Shared report (public, redacted) · **Evals** (public: per-rule
P/R/F1, fix metrics by model, ablation table, git SHA, run date).

---

## 13. Operations
- Env vars: `MONGO_URL`, `SESSION_SECRET`, `PUBLIC_BASE_URL`, `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `ANTHROPIC_API_KEY`,
  `GEMINI_API_KEY`, `LLM_MODEL_FIX`, `LLM_MODEL_TRIAGE`, `LLM_ALLOW_FREE_TIER_FOR_USER_CODE`,
  `DAILY_LLM_BUDGET_INR`, `SENTRY_DSN`, `HOLDOUT_SEED` (eval only). `.env.example` committed with placeholders.
- One Docker image; `api` and `worker` commands; worker runs non-root with a read-only root filesystem.
- CI order: lint + types → unit tests → eval-detect gate → dogfood scan → pip-audit / npm audit / gitleaks →
  (path-filtered) eval-fix smoke.

---

## 14. Delivery plan
Tracks start after `contracts-v1` is tagged:
**engine** (opus/high) · **bench** (sonnet; labels reviewed by an opus reviewer) · **platform** (opus/medium:
API, auth, jobs, probe) · **web** (sonnet) · then **agents + evals** (opus/high).

**MVP:** 8 rules · Layer 1 + Layer 2 config · vulnshop + clean twin + mutations + holdout · detection eval +
CI gate · fix agent with verify loop · patch delivery · fix eval smoke + full · SSRF-safe probe with domain
verification · deployed app + deployed vulnshop · `/evals` page · README with architecture, threat model,
eval tables and an "AI vs me" section.

**Build order when time is tight:** extra rules (§4.3) and triage are built last. The benchmark, clean twin,
eval tables, SSRF guard, and owner scoping are never dropped.

Task files must be small (≤ 2 h each) and list dependencies, track, model/effort, files touched, acceptance
criteria citing REQ ids, and an exact check command.

---

## 15. Decision index (one ADR each in `docs/decisions/`)
| ADR | Decision |
|---|---|
| 001 | Deterministic rule engine for detection; LLM only for triage and fixes |
| 002 | Closed rule catalog mapped to OWASP API Top 10 (2023), extended by a declarative DSL; no user plugins |
| 003 | Mongo-backed lease job queue instead of Redis/Celery |
| 004 | Same-origin through Vercel rewrite; cookie sessions with `SameSite=Lax` |
| 005 | Polling instead of SSE for progress |
| 006 | Never execute scanned code in production; tests only in `--network none` eval containers |
| 007 | Fix verified by rescan + scope checks; F2P/P2P tests measure verifier trust in evals |
| 008 | Live probing only on owner-verified domains, read-only, SSRF-guarded, budgeted |
| 009 | GitHub OAuth sign-in with no repository scope; public repos cloned anonymously |
| 010 | Fixes delivered as verified `.patch` files; GitHub App PR flow is a roadmap item |
| 011 | Claude Sonnet 5.5 for fixes, Claude Haiku 5.5 for user-code triage, Gemini Flash for benchmark comparison only; provider adapter with budget guard |
| 012 | AI features opt-in per project; free-tier LLMs barred from user code in production |
| 013 | Holdout benchmark the coding agent cannot read; fixture secrets rendered at eval time |
| 014 | `mongomock-motor` for bench tests, with a defined fallback to an isolated Mongo container |
| 015 | Railway (Docker) for API and worker, Vercel for the static frontend; no platform-specific code |

---

## 16. Glossary
**F2P** fail-to-pass tests (exploit tests that fail on vulnerable code and pass after the fix) ·
**P2P** pass-to-pass tests (functional tests that must keep passing) · **Confirmed** finding verified by a
live check · **Likely** static only · **Clean twin** the fixed copy of the benchmark app · **Holdout** cases never
shown to the coding agent · **Fingerprint** stable finding identity across scans.