# T003 — OpenAPI contract tests
Status: todo
Spec: specs/08-api-web-ops.md (REQ-API-001 to REQ-API-011); specs/02-contracts/openapi.yaml
Depends on: T001
Track: ops
Model/effort: sonnet/medium
Touches: packages/api_contract/ or apps/api/tests/contract/, Makefile (target `test-openapi`)

## Goal
Validate `openapi.yaml` as OpenAPI 3.1 and make the route list machine-readable, so the cross-user IDOR test (REQ-SEC-006) can iterate every owner-scoped route.

## Acceptance
- [ ] `openapi.yaml` validates as OpenAPI 3.1.0 with no errors (REQ-API-001)
- [ ] The test exports the list of `operationId`s and the public ones (`x-public: true`) for later tests (REQ-API-011)
- [ ] Every endpoint listed in seed §11 appears; a missing one fails (REQ-API-001 to REQ-API-007)
- [ ] Every non-2xx response references the `Problem` schema with media type `application/problem+json` (REQ-API-009)
- [ ] Page size parameter has maximum 100 (REQ-API-010)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-openapi`

## Out of scope
- Implementing the endpoints.
