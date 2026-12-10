# ADR-017 — contracts-v2: CORS origins can be unknown and carry their env source

**Status:** Accepted · **Source:** T011 review (2026-12-10); amends `specs/02-contracts/engine-api.md` (contracts-v1 → contracts-v2)

## Decision
`CorsConfig` changes in two ways:
- `allow_origins: tuple[str, ...] | None`. `None` means the value is not a literal the indexer can evaluate (unknown). `()` means the keyword was not given (Starlette's default, no origins).
- New field `origins_from_env: bool = False`. It is `True` when the origins came from an environment-variable default, such as `os.environ.get('CORS_ORIGINS', '*')` or `os.getenv('CORS_ORIGINS', '*')`.

No other contract file changes. The tag `contracts-v2` marks the commit.

## Context
- T011's acceptance says non-literal CORS values are recorded as `None`. Under contracts-v1, `allow_origins` was a plain tuple, so an unknown value and an absent value were both `()`.
- DD-CORS (REQ-ENG-017) grades a literal `"*"` with credentials as `high` and the env default `'*'` as `medium`. Under contracts-v1, the `RouteIndex` could not say where the origins came from.
- The index is the one place where source is parsed. If it cannot say "unknown" or "from env", every rule that cares has to parse the source again and find the call site.

## Alternatives
- **Keep v1 and treat `()` as "unknown or empty".** DD-CORS would re-read the CORS call from `files`. Rejected: it duplicates the indexer's evaluator in each rule, and the two copies drift.
- **A side-channel helper in the indexer (`cors_env_default_sites(files)`).** Tried during T011 and removed. It re-parsed all files and sat outside the frozen interface the rules consume.
- **Encode env provenance inside the origins tuple (for example `"${CORS_ORIGINS:-*}"`).** Rejected: an in-band marker is an unwritten contract.

## Consequences
- `origins_from_env` has a default, so existing `CorsConfig(...)` calls stay valid. Code that reads `allow_origins` must handle `None`.
- DD-CORS (T019) reads `allow_origins`, `allow_credentials` and `origins_from_env` from the index. It does not parse source.
- `origins_from_env` describes origins only. An env-derived `allow_origin_regex` does not set it.
