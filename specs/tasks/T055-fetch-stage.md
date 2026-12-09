# T055 — Fetch stage (anonymous clone with caps)
Status: todo
Spec: specs/07-security.md (REQ-SEC-003); specs/00-product.md (REQ-PRD-005 not affected); seed §3.1 step 1
Depends on: T004
Track: platform
Model/effort: opus/medium
Touches: apps/worker/drydock_worker/stages/fetch.py, apps/worker/tests/stages/test_fetch.py

## Goal
Clone a public repository anonymously at a pinned commit, within size and file caps, with symlinks never followed outside the clone, and delete the clone at the end.

## Acceptance
- [ ] Size checked via the GitHub API first; over 50 MB fails the stage (REQ-SEC-003)
- [ ] `git clone --depth 1 --no-tags` without submodules; SHA recorded in `scans.commit_sha` (REQ-SEC-003)
- [ ] Over 2,000 files fails the stage; files over 1 MB and binaries are skipped (REQ-SEC-003)
- [ ] Symlink pointing to `/etc` is not followed (REQ-SEC-003)
- [ ] Clone directory removed at scan end, including on failure (REQ-SEC-003)
- [ ] Tests cite the REQ ids they prove

## Check
`make test -k fetch`

## Out of scope
- Parsing (engine, T010).
