# T103 — JSON logs with request, scan and job ids; Sentry
Status: todo
Spec: specs/08-api-web-ops.md (REQ-OPS-006, REQ-OPS-007)
Depends on: T004
Track: ops
Model/effort: sonnet/medium
Touches: packages/common/drydock_common/logging.py, packages/common/drydock_common/sentry.py

## Goal
Structured JSON logs carrying `request_id`, `scan_id` and `job_id` where applicable, and Sentry enabled only when `SENTRY_DSN` is set.

## Acceptance
- [ ] Log lines are JSON with those ids where applicable (REQ-OPS-006)
- [ ] No secret value appears in any log line (REQ-SEC-005)
- [ ] Sentry initialises only with `SENTRY_DSN` set (REQ-OPS-006)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k logging`

## Out of scope
- Dashboards.
