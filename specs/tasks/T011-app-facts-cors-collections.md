# T011 — App-level facts: CORS, routers, Mongo collections
Status: todo
Spec: specs/03-engine.md (REQ-ENG-006)
Depends on: T004, T010
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/indexer/app_facts.py, packages/engine/tests/indexer/

## Goal
Index the app-level facts the rules need: `CORSMiddleware` configuration, routers and their prefixes, and the Mongo collections referenced.

## Acceptance
- [ ] `CORSMiddleware(allow_origins=..., allow_origin_regex=..., allow_credentials=...)` is captured with literal values; non-literal values are recorded as `None` (REQ-ENG-006)
- [ ] `os.environ.get('CORS_ORIGINS', '*')` is captured with default `'*'` (needed by DD-CORS, REQ-ENG-017)
- [ ] Routers and prefixes are listed (REQ-ENG-006)
- [ ] Collection names are taken from `db["name"]` and `db.name` accesses (REQ-ENG-006)
- [ ] Snapshot tests cover one app file per shape (REQ-ENG-006)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k app_facts`

## Out of scope
- Rule logic that uses these facts.
