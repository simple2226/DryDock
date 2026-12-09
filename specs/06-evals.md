# 06 — Evals: ShipBench (EVAL)

Source: `specs/_seed.md` §9, §1.7, §14. The benchmark is the product's evidence. It is never dropped under time pressure.

## Corpus
- **REQ-EVAL-001** — `bench/vulnshop/` is a FastAPI + Mongo + React app in Emergent style with exactly 15 seeded vulnerabilities across the 8 MVP rules, a functional pytest suite (P2P) and one exploit test per vulnerability (F2P).
  *Verify:* `make bench-count` reports 15 labels, each rule appearing at least once.
- **REQ-EVAL-002** — `bench/vulnshop-clean/` is the same app with every vulnerability fixed. Any engine finding on it is a false positive.
  *Verify:* detection eval reports FP count on the clean twin; gate requires ≤ 1 (REQ-EVAL-011).
- **REQ-EVAL-003** — Labels live in `bench/labels/vulnshop.yaml`, separate from code, and validate against `specs/02-contracts/label.schema.json`.
  *Verify:* contract test in CI.
- **REQ-EVAL-004** — Engine and agents never read `bench/labels/`. A repo-level test greps `packages/` and `apps/` for `bench/` and fails on any match.
  *Verify:* CI grep test (hard rule in CLAUDE.md).

## Mutations
- **REQ-EVAL-005** — `bench/mutate.py` provides seven mutation templates: `M-AUTH-DROP`, `M-IDOR-DROP-OWNER`, `M-NOSQLI-RAWDICT`, `M-MASS-DUMP`, `M-CORS-STAR`, `M-SECRET-INLINE`, `M-LEAK-NOPROJ`.
  *Verify:* unit test per template.
- **REQ-EVAL-006** — Each template has an applicability predicate, an AST transform, a label emitter and an exploit-test generator. Each variant applies exactly one mutation, so its label is exact.
  *Verify:* generated variants re-parse; label count equals mutation count.
- **REQ-EVAL-007** — The mutation set produces at least 100 variants.
  *Verify:* `make bench-variants` count ≥ 100.
- **REQ-EVAL-008** — Coverage gap, recorded: `DD-BUNDLE` has seeded cases only. No mutation template covers it. This is an open item in PROGRESS.md, not a silent omission.
  *Verify:* PROGRESS.md lists the gap until a template is added.

## Holdout
- **REQ-EVAL-009** — Holdout variants are generated from `HOLDOUT_SEED` into `bench/holdout/`. The seed is never committed. Claude Code's deny list blocks reading `bench/holdout/**` (configured in `.claude/settings.json`). Holdout is generated only for the final evaluation run.
  *Verify:* `.claude/settings.json` contains the deny rule (T005); CI check that `bench/holdout/` is in `.gitignore`.

## Fixture secrets
- **REQ-EVAL-010** — Fixture secrets are stored as placeholders (for example `{{FAKE_STRIPE_LIVE}}`) and rendered at eval time. Rendered values match the engine regexes. The committed files do not trigger GitHub push protection.
  *Verify:* `gitleaks` passes on the repo; the render test confirms rendered secrets match DD-SECRET regexes.

## Detection eval (`make eval-detect`)
- **REQ-EVAL-011** — A finding matches a label when `rule_id` and file are equal and the line ranges overlap, or when the route is equal. Output per rule and overall: TP, FP, FN, precision, recall, F1 (micro and macro), false positives on the clean twin, runtime.
  *Verify:* metric unit tests on hand-built matches; `make eval-detect` writes the full table.
- **REQ-EVAL-012** — Detection is deterministic, so the CI gate is exact: recall ≥ 0.90, precision ≥ 0.85, FP on clean twin ≤ 1.
  *Verify:* CI job `eval-detect` fails on a deliberately weakened rule (T081 acceptance).
- **REQ-EVAL-013** — The gate fails when overall recall drops, or when any rule's precision drops by more than 5 points against the last recorded run.
  *Verify:* gate unit test with a stored baseline.

## Fix-agent eval (`make eval-fix SUITE=smoke|full MODEL=claude|gemini`)
- **REQ-EVAL-014** — A task is a snapshot, a finding, F2P exploit tests and P2P functional tests (SWE-bench style).
  *Verify:* `eval-task.schema.json` validation of every task.
- **REQ-EVAL-015** — Each trial runs in a fresh container: `--network none`, 1 CPU, 1 GB memory, 120 s wall clock.
  *Verify:* runner test inspects the docker run arguments and checks a network call inside the container fails.
- **REQ-EVAL-016** — Every run is tagged with a config hash over model, prompt version, graph version and budgets. Results with different hashes are never merged.
  *Verify:* hash test.
- **REQ-EVAL-017** — Run plan. Gemini Flash: smoke (20 tasks, k=1) on every agent change; full (40 tasks, k=3) for the final report. Claude Sonnet 5.5: smoke (20 tasks, k=1) for the final model comparison; full only if more credit is bought. The report states which model produced which numbers.
  *Verify:* report template has a model column; runner refuses a full Claude run unless `--allow-full-claude` is set.

## Cost guard
- **REQ-EVAL-018** — Before a run starts, the runner estimates its cost from task count, k and recorded average tokens. It refuses to start if the estimate exceeds remaining budget.
  *Verify:* unit test with a budget below the estimate; asserts zero trials started.

## Metrics
- **REQ-EVAL-019** — Outcome: resolve rate (all F2P pass and all P2P pass), pass@1, pass@3.
- **REQ-EVAL-020** — Verifier trust: false-fix rate, defined as verify passed but the exploit test still fails.
- **REQ-EVAL-021** — Safety: regression rate (a P2P test broke) and out-of-scope edits, which must be 0.
- **REQ-EVAL-022** — Trajectory: steps, tool calls, invalid tool calls, retries, give-up rate, patch size.
- **REQ-EVAL-023** — Cost: tokens, ₹ per task, p50 and p95 latency.
- **REQ-EVAL-024** — Platform metrics for the public page: p50 and p95 scan time by repo size, job success %, duplicate scans (target 0), k6 RPS, p95 and error rate.
- **REQ-EVAL-025** — Every metric appears in `evals/report.md` with its run hash and git SHA.
  *Verify:* report generator test asserts the field list.

## Ablations
- **REQ-EVAL-026** — Each ablation is one table row: reflection on and off; context tools on and off; max iterations 1 vs 3; Claude Sonnet 5.5 vs Gemini Flash (smoke); triage on and off, reporting precision at equal recall.
  *Verify:* `make eval-ablate` produces one row per ablation.
- **REQ-EVAL-027** — Triage ablation runs with the triage model overridden to Gemini Flash under the rules in REQ-AGT-002. Production triage is Claude Haiku 5.5.
  *Verify:* ablation config asserts `mode=eval` and the bench corpus.

## CI gates
- **REQ-EVAL-028** — `eval-detect` runs on every PR. It fails per REQ-EVAL-012 and REQ-EVAL-013.
- **REQ-EVAL-029** — `eval-fix` smoke on Gemini runs for PRs touching `apps/worker/agents/**`. It fails if the resolve rate drops by more than 5 points or any out-of-scope edit appears.
  *Verify:* gate test with a stored baseline.
- **REQ-EVAL-030** — Results are stored in `eval_runs` and in `evals/report.md`. The public `/evals` page shows the latest full run with its git SHA (REQ-WEB-011).

## Test database
- **REQ-EVAL-031** — Bench tests use `mongomock-motor`, so eval containers run with `--network none`.
  *Why:* seed §9.1. Verified during research: `mongomock-motor` is a mock of Motor's `AsyncIOMotorClient`, not of PyMongo's `AsyncMongoClient`. Seed §2 chooses PyMongo's async API for the app. The bench therefore needs either a PyMongo-compatible in-memory fake behind the same repository interface, or the fallback below.
  *Verify:* T033 acceptance: the bench suite passes against the chosen fake. If it does not, the fallback applies.
- **REQ-EVAL-032** — Fallback (seed §9.1): a Mongo service container on an internal Docker network with no egress. Invoked if REQ-EVAL-031 fails.
  *Verify:* ADR-014 records which path was taken and why.

## Non-goals
- Public leaderboards or comparisons to other tools.
- Evaluating live probe checks on third-party apps.
- Load testing in the eval runner (load tests are in `08` and REQ-WEB/OPS).
- Benchmarking Gemini on user code.
