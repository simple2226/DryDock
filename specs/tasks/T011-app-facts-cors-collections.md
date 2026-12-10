# T011 — App-level facts: CORS, routers, Mongo collections
Status: done
Spec: specs/03-engine.md (REQ-ENG-006)
Depends on: T004, T010
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/indexer/app_facts.py, packages/engine/tests/indexer/

## Goal
Index the app-level facts the rules need: `CORSMiddleware` configuration, routers and their prefixes, and the Mongo collections referenced.

## Acceptance
- [x] `CORSMiddleware(allow_origins=..., allow_origin_regex=..., allow_credentials=...)` is captured with literal values; non-literal values are recorded as `None` (REQ-ENG-006)
- [x] `os.environ.get('CORS_ORIGINS', '*')` is captured with default `'*'` (needed by DD-CORS, REQ-ENG-017)
- [x] Routers and prefixes are listed (REQ-ENG-006)
- [x] Collection names are taken from `db["name"]` and `db.name` accesses (REQ-ENG-006)
- [x] Snapshot tests cover one app file per shape (REQ-ENG-006)
- [x] Tests cite the REQ ids they prove

## Check
`make test-engine -k app_facts`

Note: `make` takes `-k` itself, so this line does not work as written; it was run as
`uv run pytest packages/engine/tests/indexer -k app_facts`.

## Out of scope
- Rule logic that uses these facts.

## Resolution (2026-12-10)
The contract gap was decided as option (a): contracts-v2 (ADR-017). `CorsConfig.allow_origins` is
`None` when unknown and `()` when not given, and `CorsConfig.origins_from_env` records an
env-var default as the origin source. The user authorised the edits to
`specs/02-contracts/engine-api.md`, `specs/02-contracts/README.md`, `drydock_engine/types.py`,
the contract test and `docs/decisions/ADR-017-contracts-v2-cors.md`, which are outside Touches.
