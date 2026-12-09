# Task index

Generated from the `Depends on:` lines in each task file. Wave = longest dependency chain: a task in wave N depends only on tasks in waves below N, so every task in one wave can run in parallel once the previous waves are done. Tasks in wave 0 have no dependencies. Tracks start after `contracts-v1` (T004), which sits in wave 2.

## Waves

### Wave 0 (1 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T001 | ops | sonnet/medium | — | Scaffold the monorepo and tooling |

### Wave 1 (6 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T002 | ops | sonnet/medium | T001 | Contract schema tests |
| T003 | ops | sonnet/medium | T001 | OpenAPI contract tests |
| T005 | ops | sonnet/medium | T001 | CI guards and architectural boundaries |
| T054 | platform | opus/medium | T001 | SSRF-safe HTTP client and audit log |
| T100 | ops | sonnet/medium | T001 | Dockerfile: one image, two commands, non-root, read-only root |
| T103 | ops | sonnet/medium | T001 | JSON logs with request, scan and job ids; Sentry |

### Wave 2 (2 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T004 | ops | opus/medium | T002, T003 | Engine type stubs and the contracts-v1 tag |
| T090 | web | sonnet/medium | T001, T003 | Web scaffold, API client, CSRF header and polling hook |

### Wave 3 (4 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T010 | engine | opus/high | T004 | Route indexer core |
| T013 | engine | opus/high | T004 | Fingerprint, redaction and finding construction |
| T030 | bench | sonnet/medium | T004 | Benchmark app: vulnshop (15 seeded vulnerabilities) |
| T050 | platform | opus/medium | T001, T004 | Mongo client, repositories and index migrations |

### Wave 4 (12 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T011 | engine | opus/high | T010 | App-level facts: CORS, routers, Mongo collections |
| T012 | engine | opus/high | T010 | Auth dependency detection |
| T014 | engine | opus/high | T013 | Rule protocol, registry and run_rules |
| T031 | bench | sonnet/medium | T030 | vulnshop test suite (P2P) and exploit tests (F2P) |
| T032 | bench | sonnet/medium | T030 | Clean twin: vulnshop-clean |
| T038 | bench | sonnet/medium | T030 | Fixture secret templating |
| T039 | bench | sonnet/medium | T030 | Prompt-injection fixture set |
| T051 | platform | opus/medium | T050, T003 | GitHub OAuth, sessions, CSRF and security headers |
| T053 | platform | opus/medium | T050 | Lease-based job queue |
| T070 | agents | opus/high | T050, T002 | LLM adapter: two providers, costs, throttle, budget and free-tier guard |
| T074 | agents | opus/high | T010, T013 | Agent read-only tools and allowed-file scope |
| T102 | ops | sonnet/medium | T100, T050 | Railway services: API and worker from one image |

### Wave 5 (22 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T015 | engine | opus/high | T012, T014 | Rule DD-AUTH (route without auth) |
| T016 | engine | opus/high | T012, T014 | Rule DD-IDOR (object access by path id) |
| T017 | engine | opus/high | T010, T014 | Rule DD-NOSQLI (operator injection) |
| T018 | engine | opus/high | T010, T014 | Rule DD-MASS (mass assignment) |
| T019 | engine | opus/high | T011, T014 | Rule DD-CORS (static CORS misconfiguration) |
| T020 | engine | opus/high | T014 | Rule DD-SECRET (hardcoded secrets) and the secret catalog |
| T022 | engine | opus/high | T010, T014 | Rule DD-LEAK (sensitive fields returned) |
| T023 | engine | opus/high | T014 | Rules DD-HEADERS and DD-DOCS (deferred behind the MVP gate) |
| T024 | engine | opus/high | T002, T014 | Config Layer 1 (policy) loader and validation |
| T025 | engine | opus/high | T002, T014 | Config Layer 2 (declarative custom rules) compiler |
| T027 | engine | opus/high | T010, T014 | Extra rule DD-PAGE (unbounded results) |
| T028 | engine | opus/high | T014 | Extra rule DD-JWT (token configuration) |
| T029 | engine | opus/high | T014 | Extra rule DD-RATE (no limiter on auth or LLM endpoints) |
| T033 | bench | sonnet/medium | T031, T050 | Bench database acceptance and the ADR-014 decision |
| T034 | bench | sonnet/medium (labels reviewed by an opus reviewer before merge) | T002, T031, T032 | Labels for vulnshop and label validation |
| T052 | platform | opus/medium | T051 | Projects API and domain verification |
| T055 | platform | opus/medium | T053, T004 | Fetch stage (anonymous clone with caps) |
| T072 | agents | opus/high | T013, T014 | Deterministic verify node |
| T085 | evals | opus/high | T070 | Eval cost estimator and budget guard |
| T091 | web | sonnet/medium | T090, T051 | Sign-in and projects list pages |
| T101 | ops | sonnet/medium | T090, T102 | Vercel rewrite and static web config |
| T105 | ops | sonnet/medium | T030, T102 | Deploy vulnshop as the labelled demo target |

### Wave 6 (8 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T021 | engine | opus/high | T020 | Rule DD-BUNDLE (secrets shipped to browsers) |
| T026 | engine | opus/high | T024, T025 | Config precedence across default, file and UI |
| T035 | bench | sonnet/medium | T032, T034 | Mutation templates A: AUTH-DROP, IDOR-DROP-OWNER, NOSQLI-RAWDICT, MASS-DUMP |
| T056 | platform | opus/medium | T054, T052, T053 | Probe stage (OpenAPI-driven checks, CORS reflection) |
| T058 | platform | opus/medium | T053, T051, T052 | Scans API, idempotency keys and quotas |
| T071 | agents | opus/high | T070, T020 | Redaction and untrusted-content wrapping for LLM inputs |
| T080 | evals | opus/high | T034, T014 | Detection eval runner (`make eval-detect`) |
| T092 | web | sonnet/medium | T052, T090 | Project detail: domain verification, AI opt-in and policy editor |

### Wave 7 (6 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T036 | bench | sonnet/medium | T035 | Mutation templates B and the ≥100 variant target |
| T057 | platform | opus/medium | T054, T053, T021 | Bundle stage (passive JS fetch and secret scan) |
| T059 | platform | opus/medium | T058, T051 | Findings API: dismiss and verify-live |
| T073 | agents | opus/high | T070, T071, T072, T074 | Fix agent graph (LangGraph), budgets, checkpointer and prompts |
| T081 | evals | opus/high | T080 | Detection CI gate |
| T093 | web | sonnet/medium | T058, T090 | Scan view: stage progress and filterable findings |

### Wave 8 (5 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T037 | bench | sonnet/medium | T036 | Holdout generator and access denial |
| T061 | platform | opus/medium | T056, T057, T014 | Correlate stage (confirmed vs likely) |
| T063 | platform | opus/medium | T059 | Share links and redacted public reports |
| T075 | agents | opus/high | T073, T059 | Fix job endpoints and patch delivery |
| T082 | evals | opus/high | T035, T034, T038, T073 | Fix-eval runner (fresh containers, F2P/P2P) |

### Wave 9 (4 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T062 | platform | opus/medium | T055, T061, T014, T024 | Scan pipeline orchestrator and report stage |
| T083 | evals | opus/high | T082 | Fix-eval metrics and trajectory logging |
| T094 | web | sonnet/medium | T075, T093 | Finding detail: evidence, diff viewer, verification and patch download |
| T095 | web | sonnet/medium | T063, T093 | Shared report page (public, redacted) |

### Wave 10 (5 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T076 | agents | opus/high | T070, T071, T062 | Triage node (opt-in, Claude Haiku 5.5 in production) |
| T086 | evals | opus/high | T080, T083 | Evals report and `eval_runs` storage |
| T087 | evals | opus/high | T082, T083 | Fix-eval smoke gate in CI (path-filtered) |
| T104 | ops | sonnet/medium | T062, T100, T005 | Dogfood scan in CI |
| T106 | ops | sonnet/medium | T062, T102 | Load test: scan time and API throughput |

### Wave 11 (2 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T064 | platform | sonnet/medium | T050, T086 | Public endpoints: evals, health and readiness |
| T084 | evals | opus/high | T082, T076, T085 | Ablation runner |

### Wave 12 (1 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T096 | web | sonnet/medium | T064, T090 | Public evals page |

### Wave 13 (1 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T097 | web | sonnet/medium | T091, T092, T093, T094, T095, T096 | Browser smoke tests and phone-width layout |

### Wave 14 (1 tasks)

| Task | Track | Model/effort | Depends on | Title |
|---|---|---|---|---|
| T107 | ops | sonnet/medium | T081, T097, T104 | README, threat model and acceptance checks |

## Tasks per track

- agents: 7
- bench: 10
- engine: 20
- evals: 8
- ops: 13
- platform: 14
- web: 8

