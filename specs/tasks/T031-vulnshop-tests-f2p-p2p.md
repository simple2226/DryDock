# T031 — vulnshop test suite (P2P) and exploit tests (F2P)
Status: done
Spec: specs/06-evals.md (REQ-EVAL-001, REQ-EVAL-014); seed §9.1
Depends on: T004, T030
Track: bench
Model/effort: sonnet/medium
Touches: bench/vulnshop/tests/, bench/vulnshop/tests/exploits/

## Goal
Add a functional pytest suite (P2P) and one exploit test per vulnerability (F2P) that fails on the vulnerable code and passes after the fix.

## Acceptance
- [x] Functional suite passes on vulnshop (P2P baseline) (REQ-EVAL-014)
- [x] One exploit test per vulnerability, named `tests/exploits/test_<id>.py::<test>` (REQ-EVAL-014)
- [x] Each exploit test fails on `vulnshop` and passes on `vulnshop-clean` (REQ-EVAL-002)
- [x] Tests run on `mongomock-motor` through the Motor client that vulnshop uses (REQ-EVAL-031)
- [x] Tests cite the REQ ids they prove

## Check
`make bench-count && cd bench/vulnshop && uv run pytest tests/ -q`

Note (T031): as written this exits 1 by design, because acceptance item 3 requires every exploit
test to fail on vulnshop. Run instead: `cd bench/vulnshop && uv run pytest tests/test_functional.py -q`
(must pass) and `uv run pytest tests/exploits -q` (must report exactly 15 failed). Exploit tests are
not marked xfail: that would invert F2P in fix-eval snapshots.

## Out of scope
- The clean twin (T032).
