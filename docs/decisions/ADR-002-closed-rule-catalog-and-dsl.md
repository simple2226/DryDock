# ADR-002 — Closed rule catalog mapped to OWASP API Top 10 (2023), extended by a declarative DSL; no user plugins

**Status:** Accepted · **Source:** seed §15 row 002, §4.2, §6

## Context
Users need to adjust checks for their own apps. Arbitrary user code would run inside the scanner.

## Decision
- The built-in catalog is closed: eight MVP rules, each mapped to an OWASP API Top 10 (2023) item or CWE.
- Users extend it with a declarative Layer 1 policy and Layer 2 custom rules (closed grammar, JSON Schema validated). Custom rules compile to the same `Rule` protocol.
- No user plugins, no user Python.

## Alternatives considered
- Plugin system loading user Python: violates the rule that scanned code is never executed (ADR-006).
- Free-form expression language: harder to validate and to explain.

## Consequences
- Every finding can name an OWASP item and a CWE.
- Custom rules are limited to the grammar in `config.schema.json`. Anything outside it needs a new rule shipped by us.
