# vulnshop-clean — the fixed twin of vulnshop

ShipBench's clean twin (specs/06-evals.md, REQ-EVAL-002). The app is the same as `bench/vulnshop`:
same files and same routes. Every seeded vulnerability is fixed in the place where it was seeded. Any
DryDock finding on this tree is a false positive, and the detection gate allows at most one
(REQ-EVAL-011, REQ-EVAL-012).

Mutation templates (`bench/mutate.py`, T035/T036) are applied to this tree to generate labelled
variants. So it is kept idiomatic: auth dependencies on every non-public route, owner-scoped
filters, typed request models, projections that drop `hashed_password`, and keys read from the
environment.

How each seed is fixed:

| seed | fix |
|---|---|
| VS-001, VS-002 | `Depends(require_admin)` on product creation and the payments list |
| VS-003 to VS-005 | `user_id` from the auth dependency is part of the order and address filters |
| VS-006, VS-007 | typed `ResetConfirmIn` and `CouponRedeemIn` bodies (`str` fields, so no operators) |
| VS-008 | `ProfileUpdate` holds only `name`; `$set` writes its set fields |
| VS-009 | `ReviewCreate` has no `user_id`; the server sets it from the caller |
| VS-010 | CORS defaults to `http://localhost:3000` when `CORS_ORIGINS` is unset |
| VS-011, VS-012 | Stripe and AWS keys come from the environment |
| VS-013, VS-014 | no payment or model key in the browser bundle; the assistant is a local FAQ |
| VS-015 | `GET /api/users/me` projects out `hashed_password` |

Tests are vulnshop's suite: every functional (P2P) test and every exploit (F2P) test passes here.
`tests/test_twin.py` also checks that the file layout and route list match `../vulnshop` when that
tree is present.

Run from this directory: `uv run pytest tests/ -q`.
