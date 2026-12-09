# T057 — Bundle stage (passive JS fetch and secret scan)
Status: todo
Spec: specs/03-engine.md (REQ-ENG-019); specs/01-architecture.md (REQ-ARCH-005); seed §3.1 step 4
Depends on: T004, T054
Track: platform
Model/effort: opus/medium
Touches: apps/worker/drydock_worker/stages/bundle.py, apps/worker/tests/stages/test_bundle.py

## Goal
Fetch `index.html`, then its script sources, then the JS bundles, within caps, and pass the bundle texts to DD-BUNDLE. This is passive: unverified domains get it too.

## Acceptance
- [ ] Fetches `index.html`, then script sources, up to 5 JS files of at most 5 MB each (seed §3.1 step 4)
- [ ] Uses the SSRF-safe client (REQ-SEC-001)
- [ ] Runs even when the domain is unverified (seed §5)
- [ ] Passes bundle text to the engine as `SourceFile` entries with `.js` paths (REQ-ENG-019)
- [ ] Each request is audited (REQ-SEC-002)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k bundle_stage`

## Out of scope
- Classification (engine, T021).
