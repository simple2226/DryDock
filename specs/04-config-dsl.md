# 04 — Configurable checks (DSL)

Source: `specs/_seed.md` §6. Two layers. User code is never executed; the DSL is data, compiled to the `Rule` protocol.

## Layer 1 — policy
Source: `drydock.yaml` in the repository root, or project settings in the UI. **UI overrides file.** Schema: `specs/02-contracts/config.schema.json`.

- **REQ-DSL-001** — Layer 1 accepts exactly these top-level keys: `rules`, `auth_dependencies`, `owner_fields`, `public_routes`, `sensitive_collections`, `sensitive_fields`, `custom_rules`. Any other key is a validation error.
  *Verify:* schema test with an unknown key; error names the key path.
- **REQ-DSL-002** — `rules.<ID>` accepts `enabled: bool` and `severity: critical|high|medium|low|info`. An unknown rule ID is a validation error.
  *Verify:* parametrised tests for each field and for `DD-NOPE`.
- **REQ-DSL-003** — Precedence: built-in default, then repository `drydock.yaml`, then UI project settings. For each key, the highest-precedence source that sets it wins; unset keys inherit.
  *Verify:* table-driven precedence test with three sources.
- **REQ-DSL-004** — `public_routes` supports glob patterns; `*` matches one path segment, `**` matches any number.
  *Verify:* fixture cases: `/api/auth/*` matches `/api/auth/login` and not `/api/auth/a/b`.
- **REQ-DSL-005** — Layer 1 values are validated before a scan starts. An invalid config fails the scan with a `config_invalid` error carrying the exact path and reason, and no stage runs.
  *Verify:* scan API test asserts `status = failed`, `error.code = config_invalid`, and no `stages` entries.

## Layer 2 — declarative custom rules
- **REQ-DSL-006** — `custom_rules` is a list. Each entry has `id`, `title`, `severity`, `match`, `require`. Unknown keys inside an entry are errors.
  *Verify:* schema test.
- **REQ-DSL-007** — Custom rule IDs use any prefix except `DD-`. A custom rule with a `DD-` prefix is a validation error at the path `custom_rules[i].id`.
  *Verify:* test with `DD-ACME-1`.
- **REQ-DSL-008** — `match` keys: `path` (glob on the full route path, `**` allowed), `methods` (list), `mongo_call` (list), `collection`, `calls` (dotted-name globs, e.g. `openai.*`). Every key present must match for the route to be selected.
  *Verify:* one positive and one negative per key; combined-key test.
- **REQ-DSL-009** — `require` keys: `dependency_any`, `projection_excludes`, `route_decorator_any`. A finding is emitted when ANY clause fails, so the clauses are OR-ed.
  *Verify:* fixture where one clause passes and one fails; asserts a finding.
- **REQ-DSL-010** — Custom rules compile to objects satisfying the `Rule` protocol (`03-engine.md` REQ-ENG-009). Custom rule code is never `exec`-ed or imported.
  *Verify:* test asserts `compile_rules` returns `Rule` instances and that no `exec`/`eval`/`importlib` call appears in the DSL module (grep test in CI).
- **REQ-DSL-011** — The closed grammar is enforced by JSON Schema with `additionalProperties: false` throughout. Any unknown key, wrong type or empty `match` is rejected with the exact path.
  *Verify:* schema test suite (T002).
- **REQ-DSL-012** — The seed's ACME example (`ACME-ADMIN-001`) validates and produces a finding on a fixture route lacking `require_admin`.
  *Verify:* example file under `specs/02-contracts/examples/acme-admin.yaml` is validated in CI.

## Non-goals
- Plain-English rule compilation (Layer 3) — post-deadline roadmap.
- Live assertions with test accounts — post-deadline roadmap.
- Turing-complete expressions, loops, variables or includes in config.
- Any user-provided Python.
