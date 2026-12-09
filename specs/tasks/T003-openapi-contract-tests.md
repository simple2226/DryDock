# T003 — OpenAPI contract tests
Status: done
Spec: specs/08-api-web-ops.md (REQ-API-001 to REQ-API-011); specs/02-contracts/openapi.yaml
Depends on: T001
Track: ops
Model/effort: sonnet/medium
Touches: apps/api/tests/conftest.py and apps/api/tests/contract/ (conftest sits one level up so later API tests can use the route list), Makefile (target `test-openapi`), pyproject.toml and uv.lock (root dev group: openapi-spec-validator only; it validates OpenAPI 3.1, which is the acceptance criterion), specs/02-contracts/openapi.yaml (two YAML corrections found by the validator and the Problem test: the `responses` block was at the document root and is moved under `components`; `GET /readyz` 503 now references Problem. The base URI that lets sibling $refs resolve is in the test, not the YAML)

## Goal
Validate `openapi.yaml` as OpenAPI 3.1 and make the route list machine-readable, so the cross-user IDOR test (REQ-SEC-006) can iterate every owner-scoped route.

## Acceptance
- [x] `openapi.yaml` validates as OpenAPI 3.1.0 with no errors (REQ-API-001)
- [x] The test exports the list of `operationId`s and the public ones (`x-public: true`) for later tests (REQ-API-011)
- [x] Every endpoint listed in seed §11 appears; a missing one fails (REQ-API-001 to REQ-API-007)
- [x] Every 4xx and 5xx response references the `Problem` schema with media type `application/problem+json` (REQ-API-009). Redirects (3xx) and success codes are not error responses and are not checked
- [x] Page size parameter has maximum 100, and every cursor-paginated list uses it (REQ-API-010)
- [x] Tests cite the REQ ids they prove

## Check
`make test-openapi`

## Out of scope
- Implementing the endpoints.

## Notes (deferred to implementing tasks)
- Settled (decision): REQ-API-010 now rejects a `limit` above 100 with 422 problem+json, matching `maximum: 100` in `openapi.yaml`. See ADR-016 item 3. The list operations do not declare a 422 yet; declaring it would be a documentation change with its own decision.
- REQ-API-009 requires `type`, `title`, `status`, `detail` and `instance` in Problem. The test checks only that error responses reference the Problem schema, not its fields. Add a field check when the error handler (T051 or the first endpoint task) lands.
