# Contracts (contracts-v2)

Frozen interfaces. Code is written against these. Changing one needs an ADR in `docs/decisions/` and a version note here.

Versions: contracts-v1 (T004, initial freeze); contracts-v2 (ADR-017: `CorsConfig.allow_origins` may be `None`, new `CorsConfig.origins_from_env`; only `engine-api.md` changed).

| File | Governs |
|---|---|
| `finding.schema.json` | Engine output and API finding shape (`03-engine.md`) |
| `config.schema.json` | `drydock.yaml`, Layer 1 and Layer 2 grammar (`04-config-dsl.md`) |
| `label.schema.json` | ShipBench labels (`06-evals.md`) |
| `eval-task.schema.json` | Fix-eval tasks (`06-evals.md`) |
| `fix_output.schema.json` | Fix agent LLM output (`05-agents.md`) |
| `openapi.yaml` | Public HTTP API (`08-api-web-ops.md`) |
| `mongo-schemas.md` | Collections, fields and indexes (`01-architecture.md`) |
| `engine-api.md` | Python signatures for `packages/engine` (`03-engine.md`) |
| `examples/acme-admin.yaml` | Valid Layer 2 example, validated in CI |

Schema files use JSON Schema 2020-12. The OpenAPI document uses 3.1.0.
