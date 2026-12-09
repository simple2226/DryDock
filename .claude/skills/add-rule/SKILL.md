---
name: add-rule
description: Add or change a DryDock detection rule (built-in DD-* or custom), including fixtures, tests, labels and eval delta. Use for any rule work.
---
Rule: $ARGUMENTS
1. Spec first: add/update the rule section in specs/03-engine.md with a REQ id, logic, ≥2 positive and ≥2 negative examples.
2. Fixtures: tests/fixtures/<rule>/positive/*.py and negative/*.py from those examples.
3. Implement packages/engine/rules/<rule_snake>.py against the Rule protocol in specs/02-contracts/engine-api.md. Engine stays pure.
4. Unit tests cite the REQ id; run them.
5. If the rule has a mutation template, update bench/mutate.py and regenerate labels via the bench command (never hand-edit generated labels).
6. Run `make eval-detect RULE=<id>` and `make eval-detect`. Paste the before → after precision/recall table into the commit body.