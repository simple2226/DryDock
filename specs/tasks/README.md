# Task index

Generated from the `Depends on:` line of each task file (review of 2026-12-09). Regenerate after changing a dependency.

## Dependency rules
- A task depends on another only when its own code or tests import, call or run that task's implementation or data.
- Every task that writes application code depends on T004 (`contracts-v1`). After that gate, tracks code against `specs/02-contracts` and the T004 stubs, not against other tracks' implementations.
- Reading a frozen contract file is not a dependency; the contract is already written.
- Status values: `todo`, `in-progress`, `done`, `blocked`. The `Status:` line in each task file is the source of truth. PROGRESS.md is edited only on main.
- Infrastructure tasks depend only on what they configure.
- Gate edges (to T001 to T005) are not counted as cross-track. The cross-track list below holds every other edge that crosses a track boundary, so each one can be checked.

## Summary

- Tasks: 80
- Layers (waves): 11, numbered 0 to 10
- Critical path: 11 tasks: T001 -> T002 -> T004 -> T030 -> T032 -> T035 -> T036 -> T037 -> T082 -> T083 -> T086
- MVP tasks: 75 of 80 (cut: T023, T027, T028, T029, T076)
- Dependency edges: 212. Gate edges to T001 to T005: 75. Other cross-track edges: 44

## Critical path

- T001 (ops): Scaffold the monorepo and tooling
- T002 (ops): Contract schema tests
- T004 (ops): Engine type stubs and the contracts-v1 tag
- T030 (bench): Benchmark app: vulnshop (15 seeded vulnerabilities)
- T032 (bench): Clean twin: vulnshop-clean
- T035 (bench): Mutation templates A: AUTH-DROP, IDOR-DROP-OWNER, NOSQLI-RAWDICT, MASS-DUMP
- T036 (bench): Mutation templates B and the ≥100 variant target
- T037 (bench): Holdout generator and access denial
- T082 (evals): Fix-eval runner (fresh containers, F2P/P2P)
- T083 (evals): Fix-eval metrics and trajectory logging
- T086 (evals): Evals report and `eval_runs` storage

## Waves

### Wave 0 (1 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-ops: T001

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T001 | dd-ops | sonnet/medium | - | yes | Scaffold the monorepo and tooling |

### Wave 1 (4 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-ops: T002, T003, T005, T100

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T002 | dd-ops | sonnet/medium | T001 | yes | Contract schema tests |
| T003 | dd-ops | sonnet/medium | T001 | yes | OpenAPI contract tests |
| T005 | dd-ops | sonnet/medium | T001 | yes | CI guards and architectural boundaries |
| T100 | dd-ops | sonnet/medium | T001 | yes | Dockerfile: one image, two commands, non-root, read-only root |

### Wave 2 (2 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-ops: T004, T102

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T004 | dd-ops | opus/medium | T002, T003 | yes | Engine type stubs and the contracts-v1 tag |
| T102 | dd-ops | sonnet/medium | T100 | yes | Railway services: API and worker from one image |

### Wave 3 (10 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-bench: T030, T039
- dd-engine: T010, T013, T024
- dd-ops: T103
- dd-platform: T050, T054, T055
- dd-web: T090

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T010 | dd-engine | opus/high | T004 | yes | Route indexer core |
| T013 | dd-engine | opus/high | T004 | yes | Fingerprint, redaction and finding construction |
| T024 | dd-engine | opus/high | T004 | yes | Config Layer 1 (policy) loader and validation |
| T030 | dd-bench | sonnet/medium | T004 | yes | Benchmark app: vulnshop (15 seeded vulnerabilities) |
| T039 | dd-bench | sonnet/medium | T004 | yes | Prompt-injection fixture set |
| T050 | dd-platform | opus/medium | T004 | yes | Mongo client, repositories and index migrations |
| T054 | dd-platform | opus/medium | T004 | yes | SSRF-safe HTTP client and audit log |
| T055 | dd-platform | opus/medium | T004 | yes | Fetch stage (anonymous clone with caps) |
| T090 | dd-web | sonnet/medium | T004 | yes | Web scaffold, API client, CSRF header and polling hook |
| T103 | dd-ops | sonnet/medium | T004 | yes | JSON logs with request, scan and job ids; Sentry |

### Wave 4 (20 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-agents: T070
- dd-bench: T031, T032, T038
- dd-engine: T011, T012, T014
- dd-ops: T101, T105
- dd-platform: T051, T053, T056, T057, T064
- dd-web: T091, T092, T093, T094, T095, T096

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T011 | dd-engine | opus/high | T004, T010 | yes | App-level facts: CORS, routers, Mongo collections |
| T012 | dd-engine | opus/high | T004, T010 | yes | Auth dependency detection |
| T014 | dd-engine | opus/high | T004, T010, T013 | yes | Rule protocol, registry and run_rules |
| T031 | dd-bench | sonnet/medium | T004, T030 | yes | vulnshop test suite (P2P) and exploit tests (F2P) |
| T032 | dd-bench | sonnet/medium | T004, T030 | yes | Clean twin: vulnshop-clean |
| T038 | dd-bench | sonnet/medium | T004, T030 | yes | Fixture secret templating |
| T051 | dd-platform | opus/medium | T004, T050 | yes | GitHub OAuth, sessions, CSRF and security headers |
| T053 | dd-platform | opus/medium | T004, T050 | yes | Lease-based job queue |
| T056 | dd-platform | opus/medium | T004, T054 | yes | Probe stage (OpenAPI-driven checks, CORS reflection) |
| T057 | dd-platform | opus/medium | T004, T054 | yes | Bundle stage (passive JS fetch and secret scan) |
| T064 | dd-platform | sonnet/medium | T004, T050 | yes | Public endpoints: evals, health and readiness |
| T070 | dd-agents | opus/high | T004, T050 | yes | LLM adapter: two providers, costs, throttle, budget and free-tier guard |
| T091 | dd-web | sonnet/medium | T004, T090 | yes | Sign-in and projects list pages |
| T092 | dd-web | sonnet/medium | T004, T090 | yes | Project detail: domain verification, AI opt-in and policy editor |
| T093 | dd-web | sonnet/medium | T004, T090 | yes | Scan view: stage progress and filterable findings |
| T094 | dd-web | sonnet/medium | T004, T090 | yes | Finding detail: evidence, diff viewer, verification and patch download |
| T095 | dd-web | sonnet/medium | T004, T090 | yes | Shared report page (public, redacted) |
| T096 | dd-web | sonnet/medium | T004, T090 | yes | Public evals page |
| T101 | dd-ops | sonnet/medium | T090, T102 | yes | Vercel rewrite and static web config |
| T105 | dd-ops | sonnet/medium | T030, T102 | yes | Deploy vulnshop as the labelled demo target |

### Wave 5 (23 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-agents: T072, T074
- dd-bench: T033, T034, T035
- dd-engine: T015, T016, T017, T018, T019, T020, T022, T023, T025, T027, T028, T029
- dd-evals: T085
- dd-platform: T052, T058, T059, T061, T063

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T015 | dd-engine | opus/high | T004, T012, T014 | yes | Rule DD-AUTH (route without auth) |
| T016 | dd-engine | opus/high | T004, T012, T014 | yes | Rule DD-IDOR (object access by path id) |
| T017 | dd-engine | opus/high | T004, T010, T014 | yes | Rule DD-NOSQLI (operator injection) |
| T018 | dd-engine | opus/high | T004, T010, T014 | yes | Rule DD-MASS (mass assignment) |
| T019 | dd-engine | opus/high | T004, T011, T014 | yes | Rule DD-CORS (static CORS misconfiguration) |
| T020 | dd-engine | opus/high | T004, T013, T014 | yes | Rule DD-SECRET (hardcoded secrets) and the secret catalog |
| T022 | dd-engine | opus/high | T004, T010, T014 | yes | Rule DD-LEAK (sensitive fields returned) |
| T023 | dd-engine | opus/high | T004, T014 | no | Rules DD-HEADERS and DD-DOCS (deferred behind the MVP gate) |
| T025 | dd-engine | opus/high | T004, T014 | yes | Config Layer 2 (declarative custom rules) compiler |
| T027 | dd-engine | opus/high | T004, T010, T014 | no | Extra rule DD-PAGE (unbounded results) |
| T028 | dd-engine | opus/high | T004, T014 | no | Extra rule DD-JWT (token configuration) |
| T029 | dd-engine | opus/high | T004, T014 | no | Extra rule DD-RATE (no limiter on auth or LLM endpoints) |
| T033 | dd-bench | sonnet/medium | T004, T031 | yes | vulnshop database acceptance on mongomock-motor |
| T034 | dd-bench | sonnet/medium (labels reviewed by an opus reviewer before merge) | T004, T030, T031 | yes | Labels for vulnshop and label validation |
| T035 | dd-bench | sonnet/medium | T004, T032 | yes | Mutation templates A: AUTH-DROP, IDOR-DROP-OWNER, NOSQLI-RAWDICT, MASS-DUMP |
| T052 | dd-platform | opus/medium | T004, T050, T051, T054 | yes | Projects API and domain verification |
| T058 | dd-platform | opus/medium | T004, T050, T051, T053 | yes | Scans API, idempotency keys and quotas |
| T059 | dd-platform | opus/medium | T004, T050, T051, T053 | yes | Findings API: dismiss and verify-live |
| T061 | dd-platform | opus/medium | T004, T056 | yes | Correlate stage (confirmed vs likely) |
| T063 | dd-platform | opus/medium | T004, T013, T050, T051 | yes | Share links and redacted public reports |
| T072 | dd-agents | opus/high | T004, T010, T013, T014 | yes | Deterministic verify node |
| T074 | dd-agents | opus/high | T004, T010, T014 | yes | Agent read-only tools and allowed-file scope |
| T085 | dd-evals | opus/high | T004, T070 | yes | Eval cost estimator and budget guard |

### Wave 6 (4 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-agents: T071
- dd-bench: T036
- dd-engine: T021, T026

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T021 | dd-engine | opus/high | T004, T014, T020 | yes | Rule DD-BUNDLE (secrets shipped to browsers) |
| T026 | dd-engine | opus/high | T004, T024, T025 | yes | Config precedence across default, file and UI |
| T036 | dd-bench | sonnet/medium | T004, T035 | yes | Mutation templates B and the ≥100 variant target |
| T071 | dd-agents | opus/high | T004, T020 | yes | Redaction and untrusted-content wrapping for LLM inputs |

### Wave 7 (5 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-agents: T073, T076
- dd-bench: T037
- dd-evals: T080
- dd-platform: T062

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T037 | dd-bench | sonnet/medium | T004, T035, T036 | yes | Holdout generator and access denial |
| T062 | dd-platform | opus/medium | T004, T010, T014, T024, T026, T050, T055, T056, T057, T061 | yes | Scan pipeline orchestrator and report stage |
| T073 | dd-agents | opus/high | T004, T050, T070, T071, T072, T074 | yes | Fix agent graph (LangGraph), budgets, checkpointer and prompts |
| T076 | dd-agents | opus/high | T004, T050, T070, T071 | no | Triage node (opt-in, Claude Haiku 5.5 in production) |
| T080 | dd-evals | opus/high | T004, T010, T014, T032, T034, T036 | yes | Detection eval runner (`make eval-detect`) |

### Wave 8 (4 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-agents: T075
- dd-evals: T081, T082
- dd-ops: T106

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T075 | dd-agents | opus/high | T004, T050, T051, T053, T058, T073 | yes | Fix job endpoints and patch delivery |
| T081 | dd-evals | opus/high | T004, T080 | yes | Detection CI gate |
| T082 | dd-evals | opus/high | T004, T031, T034, T036, T037, T038, T073 | yes | Fix-eval runner (fresh containers, F2P/P2P) |
| T106 | dd-ops | sonnet/medium | T062, T102 | yes | Load test: scan time and API throughput |

### Wave 9 (4 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-evals: T083, T084
- dd-ops: T104
- dd-web: T097

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T083 | dd-evals | opus/high | T004, T082 | yes | Fix-eval metrics and trajectory logging |
| T084 | dd-evals | opus/high | T004, T076, T082, T085 | yes | Ablation runner |
| T097 | dd-web | sonnet/medium | T004, T051, T052, T058, T062, T063, T064, T075, T091, T092, T093, T094, T095, T096 | yes | Browser smoke tests and phone-width layout |
| T104 | dd-ops | sonnet/medium | T005, T062, T082, T100 | yes | Dogfood scan in CI (and the eval-fix smoke gate, see T104) |

### Wave 10 (3 tasks)

Lanes (one worktree per track; tasks in one lane run one after another in that worktree, lanes run in parallel):

- dd-evals: T086, T087
- dd-ops: T107

| Task | Worktree | Model/effort | Depends on | MVP | Title |
|---|---|---|---|---|---|
| T086 | dd-evals | opus/high | T004, T080, T083 | yes | Evals report and `eval_runs` storage |
| T087 | dd-evals | opus/high | T004, T082, T083 | yes | Fix-eval smoke gate in CI (path-filtered) |
| T107 | dd-ops | sonnet/medium | T081, T097, T104 | yes | README, threat model and acceptance checks |

## Cross-track edges

- T062 (platform) -> T010 (engine)
- T062 (platform) -> T014 (engine)
- T062 (platform) -> T024 (engine)
- T062 (platform) -> T026 (engine)
- T063 (platform) -> T013 (engine)
- T070 (agents) -> T050 (platform)
- T071 (agents) -> T020 (engine)
- T072 (agents) -> T010 (engine)
- T072 (agents) -> T013 (engine)
- T072 (agents) -> T014 (engine)
- T073 (agents) -> T050 (platform)
- T074 (agents) -> T010 (engine)
- T074 (agents) -> T014 (engine)
- T075 (agents) -> T050 (platform)
- T075 (agents) -> T051 (platform)
- T075 (agents) -> T053 (platform)
- T075 (agents) -> T058 (platform)
- T076 (agents) -> T050 (platform)
- T080 (evals) -> T010 (engine)
- T080 (evals) -> T014 (engine)
- T080 (evals) -> T032 (bench)
- T080 (evals) -> T034 (bench)
- T080 (evals) -> T036 (bench)
- T082 (evals) -> T031 (bench)
- T082 (evals) -> T034 (bench)
- T082 (evals) -> T036 (bench)
- T082 (evals) -> T037 (bench)
- T082 (evals) -> T038 (bench)
- T082 (evals) -> T073 (agents)
- T084 (evals) -> T076 (agents)
- T085 (evals) -> T070 (agents)
- T097 (web) -> T051 (platform)
- T097 (web) -> T052 (platform)
- T097 (web) -> T058 (platform)
- T097 (web) -> T062 (platform)
- T097 (web) -> T063 (platform)
- T097 (web) -> T064 (platform)
- T097 (web) -> T075 (agents)
- T101 (ops) -> T090 (web)
- T104 (ops) -> T062 (platform)
- T104 (ops) -> T082 (evals), for the eval-fix smoke gate in CI
- T105 (ops) -> T030 (bench)
- T106 (ops) -> T062 (platform)
- T107 (ops) -> T081 (evals)
- T107 (ops) -> T097 (web)

## Tasks per track

- agents: 7
- bench: 10
- engine: 20
- evals: 8
- ops: 13
- platform: 14
- web: 8
