# T013 — Fingerprint, redaction and finding construction
Status: done
Spec: specs/03-engine.md (REQ-ENG-010, REQ-ENG-011, REQ-ENG-012); specs/02-contracts/engine-api.md
Depends on: T004
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/fingerprint.py, packages/engine/drydock_engine/redact.py, packages/engine/drydock_engine/findings.py, packages/engine/tests/

## Goal
Build the finding identity and secret redaction that every rule relies on, and make every finding validate against `finding.schema.json`.

## Acceptance
- [x] Fingerprint is sha256 over rule id, file, route and normalised snippet; whitespace-only edits keep it stable (REQ-ENG-010)
- [x] Renaming a route changes the fingerprint (REQ-ENG-010)
- [x] Snippets are capped at 5 lines (REQ-ENG-011)
- [x] A fixture secret never appears in serialised finding JSON (REQ-ENG-011)
- [x] `Finding.to_json()` validates against `finding.schema.json` (REQ-ENG-012). Implemented as `findings.to_json(finding)`: `Finding` is in the frozen `types.py`, outside Touches.
- [x] Tests cite the REQ ids they prove

## Check
`make test-engine -k "fingerprint or redact"`

## Out of scope
- Catalog patterns themselves (T020 owns the catalog; this task exposes `redact()` with a pluggable catalog).
