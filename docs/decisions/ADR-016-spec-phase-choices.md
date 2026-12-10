# ADR-016 — Spec-phase choices not in the seed

**Status:** Accepted · **Source:** choices made while writing `specs/00`–`08`; recorded after review

The seed fixes the decisions in `specs/_seed.md`. The following five were not specified there. Each was a choice made during the spec phase, and each is recorded here so it can be revisited.

## 1. `llm_calls` retention: 90-day TTL
**Decision:** `llm_calls` documents expire after 90 days via a TTL index (`expireAfterSeconds: 7776000`). REQ-OPS-007.
**Context:** The seed names an index on `llm_calls.job_id` but no retention. Cost reporting needs history; raw prompt-level records do not need to live forever.
**Alternatives:** no expiry (unbounded growth); 30 days (shorter cost history for the metrics page).
**Consequences:** cost history older than 90 days is lost. Metrics that need longer windows must be aggregated into `eval_runs` before expiry.

## 2. Fix patches stored in `jobs.result`
**Decision:** a fix job stores its outcome, its patch text and its attempt summary in `jobs.result`. There is no separate patches collection. `mongo-schemas.md` (`jobs`).
**Context:** a patch is at most 80 changed lines (REQ-AGT-026), so it is small enough to live on the job document. The seed does not say where patches are stored.
**Alternatives:** a `patches` collection (one more collection and index to manage); object storage (unnecessary at this size).
**Consequences:** the job document can be read in one query. If the 80-line limit is ever raised, this decision must be revisited, because Mongo's 16 MB document limit then becomes relevant.

## 3. Page size above 100 is rejected with 422, not clamped
**Decision:** a list request with `limit` above 100 is rejected with `422` as `application/problem+json`. Nothing is clamped. REQ-API-010. This amends the earlier clamp decision; `openapi.yaml` (`maximum: 100`) was frozen at contracts-v1 and is unchanged.
**Context:** the seed says "maximum page size of 100" without saying what happens above it. The frozen contract already declares `maximum: 100`, so the contract decides the behaviour, and no v2 is needed.
**Alternatives:** clamp to 100 and report the clamped value (the earlier decision, dropped because it contradicts the frozen contract's validation); return 400 (rejected in favour of the 422 problem response the contract already uses for validation errors).
**Consequences:** clients that send a larger limit get an error they can fix, not a silently shorter page. The list operations in `openapi.yaml` do not list a 422 response yet; their `limit` maximum already implies one. Declaring it is a documentation change that needs its own decision.

## 4. `status` (classification) and `state` (lifecycle) are separate fields
**Decision:** `Finding.status` is the classification, `likely | confirmed | dismissed` as the seed defines it. The engine and the correlate stage set `likely` or `confirmed`. The API sets `dismissed` only when a user dismisses a finding, and in the same write sets `state = DISMISSED`. `Finding.state` is the lifecycle `OPEN | PATCH_PROPOSED | PATCH_VERIFIED | PATCH_FAILED | RESOLVED | FIXED_LIVE | DISMISSED` and is set by the API and the fix flow. `finding.schema.json` and `mongo-schemas.md` say the same.
**Context:** the seed uses "dismissed" in both the classification (§4.1) and the lifecycle (§7). Keeping them in one field would mix a detection result with a user action.
**Alternatives:** one combined field with a larger enum. Harder to reason about in the engine, which has no notion of lifecycle.
**Consequences:** the engine's output has no `state`; the API adds it. Dismissal is the one lifecycle event mirrored into `status`, so a query for dismissed findings can use either field, and the two agree. Nothing else is mirrored.

## 5. `users` and `sessions` lookups are a third exception to owner scoping
**Decision:** lookups of `users` (by `github_id` or `_id`) and `sessions` (by `token_hash`) are pre-auth: they establish the owner, so they carry no `owner_id` and are a third documented exception to REQ-API-011, alongside REQ-API-006 and REQ-API-007 (T050).

## Related removal
The approval interrupt in the fix graph was removed during review. The graph ends at `finalize` or `give_up`. Its REQ and its job fields are gone from the specs.
