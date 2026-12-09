---
name: add-rule
description: Add or change a DryDock detection rule (built-in DD-* or custom), including fixtures, tests, labels and eval delta. Use for any rule work.
---
Rule: $ARGUMENTS

Custom rules (Layer 2, `drydock.yaml`) are data, not code. For a custom rule, skip steps 2 to 5: write the rule in config, validate it with `make check-fast` and `make test-engine -k dsl`, then do step 6.

1. Spec first: add or update the rule section in specs/03-engine.md with a REQ id, its logic, and at least 2 positive and 2 negative examples.
2. Fixtures: `packages/engine/tests/rules/dd_<x>/positive/*.py` and `packages/engine/tests/rules/dd_<x>/negative/*.py`, written from the spec examples. Use the test-writer subagent for bulk cases.
3. Implement `packages/engine/drydock_engine/rules/dd_<x>.py` against the `Rule` protocol (`packages/engine/drydock_engine/rules/base.py`, specified in specs/02-contracts/engine-api.md). The engine stays pure: no IO, no network, no LLM calls.
4. Unit tests cite the REQ id in their docstring. Run `make test-engine -k dd_<x>`.
5. If the rule has a mutation template, update `bench/mutate.py` and run `make bench-labels` to regenerate variants and labels. Never hand-edit generated labels.
6. Run `make eval-detect RULE=DD-<X>` and then `make eval-detect`. Paste the before and after precision and recall table into the commit body.
