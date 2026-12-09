# 03 — Rule engine (ENG)

Source: `specs/_seed.md` §4. The engine is `packages/engine`: pure Python, no IO, no network, no LLM calls. Engine code never reads bench labels and never special-cases fixture paths (CLAUDE.md hard rules).

Interfaces are frozen in `specs/02-contracts/engine-api.md`.

## Core
- **REQ-ENG-001** — The engine accepts a list of `SourceFile(path, text)` and a `Config`, and returns a list of `Finding`. No other inputs.
  *Verify:* signature test in `packages/engine/tests/contracts/test_engine_api.py` (T004); `ruff` banned-import rule forbids `socket`, `http`, `urllib`, `requests`, `httpx`, `os.environ`, `open(`.
- **REQ-ENG-002** — Parsing uses stdlib `ast`. A file that fails to parse yields zero routes from that file and one `info` diagnostic, not an exception.
  *Verify:* unit test with a syntax-error fixture.
- **REQ-ENG-003** — The `RouteIndex` records, per route: methods, full path, handler `(file, lineno, function)`, resolved dependencies, path params, body params with annotations, and decorator kwargs.
  *Verify:* snapshot test over five router styles (below).
- **REQ-ENG-004** — The indexer resolves: `FastAPI()`, `APIRouter(prefix=, dependencies=)`, `include_router(r, prefix=, dependencies=)`, `@x.get/post/put/patch/delete/api_route(methods=…)`, `Depends()`/`Security()` defaults, and `Annotated[..., Depends(...)]`.
  *Verify:* one fixture file per form, each with a positive assertion on the resolved route.
- **REQ-ENG-005** — Dependencies inherited from a router and from `include_router` appear in a route's resolved `dependencies`.
  *Verify:* fixture with nested inheritance; asserts the union.
- **REQ-ENG-006** — App-level facts are indexed: `CORSMiddleware` configuration, routers and prefixes, Mongo collections referenced.
  *Verify:* snapshot test.

## Auth detection
- **REQ-ENG-007** — A dependency is an auth dependency if its name is in `config.auth_dependencies`, or its function body calls `jwt.decode` or uses `OAuth2PasswordBearer` / `HTTPBearer`. Defaults: `get_current_user`, `get_current_active_user`, `require_user`, `require_admin`, `verify_token`, `current_user`.
  *Verify:* test per default name, plus a body-based detection fixture.
- **REQ-ENG-008** — Name-based detection can be fooled. A dependency whose name matches but whose body does not decode a token is still accepted as auth, and the route's confidence is lowered to `low`.
  *Why:* stated limitation (seed §4.4). *Verify:* fixture asserts `confidence == low`.

## Rule protocol and findings
- **REQ-ENG-009** — A rule implements `id`, `title`, `severity_default`, `owasp`, `cwe`, and `check(index, files, config) -> list[Finding]`. Each built-in rule lives in one file under `packages/engine/drydock_engine/rules/`.
  *Verify:* a registry test asserts every rule module exposes the protocol.
- **REQ-ENG-010** — `Finding.fingerprint` is a hash of `rule_id`, file, route (method and path) and the normalised snippet. It is identical across two scans of the same code and changes when the route changes.
  *Verify:* golden test: whitespace-only edits keep the fingerprint; renaming the route changes it.
- **REQ-ENG-011** — `evidence.snippet` has at most 5 lines and every secret is redacted before it leaves the engine.
  *Why:* full secret values are never logged or persisted (CLAUDE.md).
  *Verify:* property test: a fixture secret never appears in any finding's JSON.
- **REQ-ENG-012** — `Finding` JSON validates against `specs/02-contracts/finding.schema.json` for every rule's output.
  *Verify:* contract test over all rule fixtures.

## Rules
Each rule has at least two positive and two negative code examples in `packages/engine/tests/rules/<rule>/`. Negative examples include a fixed twin of each positive.

- **REQ-ENG-013 (DD-AUTH)** — A route without an auth dependency and not matched by `public_routes` is flagged. State-changing methods → `high`. A GET reading a `sensitive_collections` collection → `high`. Other GETs → `medium`.
  *Verify:* 2+ positive and 2+ negative fixtures; severity asserted per case.
- **REQ-ENG-014 (DD-IDOR)** — An authenticated route with a Mongo call (`find_one`, `update_one`, `delete_one`, `find_one_and_*`, `replace_one`) whose filter uses a path parameter and has no `owner_fields` key bound to the auth value is flagged. Suppressed when a post-fetch comparison of an owner field with the auth value raises or returns. Update or delete → `critical`; read → `high`.
  *Verify:* positive and negative fixtures for each Mongo method; suppression fixture.
- **REQ-ENG-015 (DD-NOSQLI)** — Taint sources are `await request.json()`, parameters annotated `dict`, `Dict`, `Any` or untyped `Body()`, and `json.loads(...)`. Sinks are filter arguments of find, count, update and delete calls, and `$match` stages in `aggregate`. Parameters typed `str` or `int` are not sources, because FastAPI coerces them.
  *Verify:* fixtures for each source and sink; `str`/`int` negative fixture.
- **REQ-ENG-016 (DD-MASS)** — `{"$set": X}` or `insert_one(X)` where X is `body.dict()`, `model_dump()`, `**payload` or raw JSON without include/exclude is flagged when the model is untyped or contains a protected field (`role`, `is_admin`, `owner_id`, `user_id`, `credits`, `balance`, `plan`).
  *Verify:* fixtures with and without protected fields; include/exclude negative case.
- **REQ-ENG-017 (DD-CORS)** — `allow_origins` containing `"*"`, or `allow_origin_regex` matching everything, with `allow_credentials=True` → `high`. Env default `os.environ.get('CORS_ORIGINS', '*')` → `medium`. Live confirmation is a probe check (see `08`/probe stage), not part of the static rule.
  *Verify:* fixtures for both severities and a negative with an explicit origin list.
- **REQ-ENG-018 (DD-SECRET)** — Regex catalog: AWS `AKIA…`, Stripe `sk_live_`, OpenAI `sk-…`, GitHub `ghp_` and `github_pat_`, Slack `xox…`, Google `AIza…`, PEM private keys. Also literal assignment to names matching `*SECRET*`, `*KEY*` or `*TOKEN*` with length ≥ 16 and Shannon entropy ≥ 3.5. Committed `.env` files are flagged, except `.env.example` placeholders.
  *Verify:* one fixture per catalog entry; entropy boundary fixtures at 3.4 and 3.5; `.env.example` negative.
- **REQ-ENG-019 (DD-BUNDLE)** — The same catalog runs on live JS bundle texts passed as `SourceFile` entries. Secret-class keys (`sk_live_`, OpenAI, AWS secret) → `critical`. Publishable keys (`pk_live_`, Firebase web `AIza` config) → `info`.
  *Why:* avoids the classic false positive on keys that are public by design (seed §4.2).
  *Verify:* fixture bundles for each class; `pk_live_` asserts `info`.
- **REQ-ENG-020 (DD-LEAK)** — A route returning the result of `find` or `find_one` on a collection into which a document containing `sensitive_fields` keys is inserted elsewhere is flagged, unless the query has an excluding projection or the `response_model` omits those fields.
  *Verify:* positive, projection-excluded negative, and response-model-omits negative.

## Extra rules (built after the MVP detection gate is green, in this order)
- **REQ-ENG-021** — DD-PAGE (unbounded `find()` or uncapped user `limit`, API4) is built first.
- **REQ-ENG-022** — DD-JWT (hardcoded secret, no `exp`, `verify_signature: False`, expiry > 24 h, API2) is second.
- **REQ-ENG-023** — DD-RATE (auth or LLM endpoints without a limiter, API4) is third.
- **REQ-ENG-024** — DD-HEADERS (live: missing CSP, HSTS or X-Content-Type-Options; low) and DD-DOCS (`/docs` or `openapi.json` exposed in production; info) are last. Both are probe-stage rules.
  *Verify:* each extra rule has its own fixtures; DD-HEADERS has a fake-response fixture.

## Known limitations (stated in README and the demo)
- **REQ-ENG-025** — The README and demo state these limits: intra-procedural only; dynamically registered routes are not resolved; auth implemented as custom middleware lowers confidence instead of being understood; name-based auth detection can be fooled.
  *Verify:* README check in T107 greps for each limitation.

## Non-goals
- Inter-procedural or cross-module taint analysis.
- Resolving routes registered at runtime (`app.add_api_route` in loops, dynamic imports).
- Understanding custom auth middleware.
- Any network IO, LLM call, or code execution, including `exec`/`eval` of scanned code.
- Languages other than Python in the static rules.
