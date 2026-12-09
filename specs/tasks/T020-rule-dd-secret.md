# T020 — Rule DD-SECRET (hardcoded secrets) and the secret catalog
Status: todo
Spec: specs/03-engine.md (REQ-ENG-018, REQ-ENG-011); seed §4.2
Depends on: T004, T013, T014
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/secrets/catalog.py, packages/engine/drydock_engine/rules/dd_secret.py, packages/engine/tests/rules/dd_secret/

## Goal
Implement the shared secret catalog used by this rule, by DD-BUNDLE (T021) and by `redact()`.

## Acceptance
- [ ] One fixture per catalog entry: AWS `AKIA…`, Stripe `sk_live_`, OpenAI `sk-…`, GitHub `ghp_` and `github_pat_`, Slack `xox…`, Google `AIza…`, PEM private key (REQ-ENG-018)
- [ ] Name-based assignment: names matching `*SECRET*`, `*KEY*`, `*TOKEN*` with value length ≥ 16 and entropy ≥ 3.5 are flagged (REQ-ENG-018)
- [ ] Entropy boundary fixtures at 3.4 (not flagged) and 3.5 (flagged) (REQ-ENG-018)
- [ ] Committed `.env` files are flagged; `.env.example` placeholders are not (REQ-ENG-018)
- [ ] `redact()` uses this catalog (REQ-ENG-011)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_secret`

## Out of scope
- Bundle classification (T021).
