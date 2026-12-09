# 00 — Product requirements (PRD)

Source: `specs/_seed.md` §1, §7. Every REQ below is testable: the behaviour is observable, and the Verify line names how it is checked.

## Users and problem
- **REQ-PRD-001** — DryDock is aimed at builders of apps on vibe-coding platforms (primary) and developers reviewing AI-generated FastAPI/MongoDB/React code (secondary).
  *Why:* builders cannot audit their own code; the category is under-served by automated scanning.
  *Verify:* review of this document against seed §1.2 (doc check in T107).
- **REQ-PRD-002** — DryDock performs five functions: scan a public GitHub repo, confirm findings against an owner-verified live app, fix findings on demand, deliver verified fixes as a `.patch`, and publish its own detection and fix accuracy.
  *Verify:* each function has at least one end-to-end test in the acceptance suite (T107).

## Scan
- **REQ-PRD-003** — A scan of a public repository runs the stages in `01-architecture.md` §Scan pipeline and ends with `scans.status = done` or `failed`.
  *Verify:* integration test on `vulnshop` asserts the stage list and terminal status.
- **REQ-PRD-004** — Each finding carries `status` of `likely` (static only) or `confirmed` (matched by a live check). Confirmed means a live check on a verified domain produced the same route and rule.
  *Verify:* unit test on the correlate stage (T061); seed §3.1 step 6.
- **REQ-PRD-005** — A scan of a repository with no `live_url` produces no live findings and makes no network requests to the app.
  *Verify:* test with a fake HTTP client that records zero calls.

## Fix and delivery
- **REQ-PRD-006** — A fix is delivered only when the verify node passes (see `05-agents.md`). An unverified patch is never offered as a fix.
  *Verify:* eval `false-fix rate` and API test that `PATCH_FAILED` jobs return no downloadable patch.
- **REQ-PRD-007** — Delivery is a diff viewer plus a `.patch` download with `git apply` instructions. DryDock never writes to a user repository.
  *Why:* seed §1.6 non-goal; fixes are delivered as patches, the user applies them.
  *Verify:* the platform has no code path that calls a GitHub write endpoint (grep test in T075) and the `.patch` endpoint returns `text/x-patch`.
- **REQ-PRD-008** — Finding lifecycle follows seed §7: `OPEN → PATCH_PROPOSED → PATCH_VERIFIED → RESOLVED → FIXED_LIVE`, with `PATCH_FAILED` and `DISMISSED` as side states. Transitions not in the diagram are rejected with HTTP 409.
  *Verify:* state-machine unit test enumerating all pairs.
- **REQ-PRD-009** — A finding moves to `RESOLVED` when the next scan of the same repo no longer contains its fingerprint.
  *Verify:* integration test: scan, patch, rescan, assert state.
- **REQ-PRD-010** — `FIXED_LIVE` is set only when the matching probe check passes after redeploy (`verify-live`).
  *Verify:* API test with a fake probe returning pass/fail.

## Accuracy publication
- **REQ-PRD-011** — Detection accuracy targets: recall ≥ 0.90 and precision ≥ 0.85 on seeded and mutated cases; at most 1 false positive on `vulnshop-clean`.
  *Verify:* `make eval-detect` gate (see `06-evals.md`). Numbers are reported only after measurement.
- **REQ-PRD-012** — Fix targets: verified-fix rate ≥ 70%, regression rate ≤ 5%. Resolve rate, false-fix rate and cost per fix are always reported, including when they miss target.
  *Verify:* `evals/report.md` contains all five metrics after a full run.
- **REQ-PRD-013** — Holdout results are reported separately from the seeded and mutated results, using the same metrics.
  *Verify:* report template has a holdout section (T086).

## Performance and cost
- **REQ-PRD-014** — p95 scan time is under 60 s for repositories with at most 300 Python files (static and bundle stages; live probe excluded).
  *Verify:* load script on a 300-file fixture in CI nightly (T106).
- **REQ-PRD-015** — LLM cost per fix is recorded in ₹ from `llm_calls` and shown on the `/evals` page.
  *Verify:* API returns `cost_inr` per fix job; eval report contains the field.

## Non-goals
- Executing scanned repositories' code in production (seed §1.6).
- Languages other than Python for the backend, plus secret scanning of JS bundles.
- Inter-procedural taint analysis.
- Private repositories. Sign-in requests no repository scope; repositories are cloned anonymously.
- Writing to user repositories (branches, commits, PRs). Patches only.
- Active probing of domains the user has not verified.
- Load or stress testing of user apps.
- Live assertions with test accounts and plain-English rule compilation (post-deadline roadmap, seed §6.3).
- A GitHub App that opens draft PRs (post-deadline roadmap).
