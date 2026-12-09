# T021 — Rule DD-BUNDLE (secrets shipped to browsers)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-019); seed §4.2
Depends on: T004, T014, T020
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/rules/dd_bundle.py, packages/engine/tests/rules/dd_bundle/

## Goal
Run the secret catalog on JS bundle text and classify each hit: secret-class keys are critical, publishable keys are info.

## Acceptance
- [ ] Secret-class (`sk_live_`, OpenAI, AWS secret key) → `critical` (REQ-ENG-019)
- [ ] Publishable (`pk_live_`, Firebase web `AIza` config) → `info` (REQ-ENG-019)
- [ ] Fixture bundles for each class, at least 2 positive and 2 negative (REQ-ENG-019)
- [ ] Only `SourceFile` entries whose path ends in `.js` are scanned (REQ-ENG-019)
- [ ] Tests cite the REQ ids they prove

## Check
`make test-engine -k dd_bundle`

## Out of scope
- Fetching bundles (T057).
- Mutation templates for this rule (gap noted in REQ-EVAL-008).
