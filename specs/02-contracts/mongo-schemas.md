# Mongo collections (frozen at contracts-v1)

Source: `specs/_seed.md` §11.1. Field lists are the contract; indexes are created by the migration in T050. Every document owned by a user carries `owner_id` and every query filters by it (REQ-SEC-006).

Secret values never appear in any field below. Only a store prefix and a hash are kept (REQ-SEC-005).

## users
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `github_id` | int | GitHub numeric user id |
| `github_login` | string | |
| `created_at` | date | |
| `quota` | object | `{scans_today, fixes_today, window_start}` |

Indexes: `{github_id: 1}` unique.

## sessions
| Field | Type | Notes |
|---|---|---|
| `_id` | string | Random 256-bit id, stored hashed as `token_hash` |
| `token_hash` | string | |
| `user_id` | ObjectId | |
| `created_at` | date | |
| `expires_at` | date | Absolute, now + 7 days (REQ-SEC-007) |

Indexes: `{expires_at: 1}` TTL (`expireAfterSeconds: 0`); `{token_hash: 1}` unique.

## projects
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `owner_id` | ObjectId | |
| `name` | string | |
| `repo_url` | string | Public GitHub URL |
| `live_url` | string or null | |
| `ai_opt_in` | bool | Default false |
| `ai_provider` | string or null | `anthropic` only |
| `policy` | object | Layer 1 config, validated by `config.schema.json` |
| `domain` | object | `{host, token_hash, verified_at}`, `verified_at` null until verified |
| `created_at` | date | |

Indexes: `{owner_id: 1, created_at: -1}`.

## scans
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `owner_id` | ObjectId | |
| `project_id` | ObjectId | |
| `status` | string | `queued \| running \| done \| failed` |
| `commit_sha` | string | 40 hex, pinned at fetch |
| `idempotency_key` | string | |
| `stages` | array | `{name, status, duration_ms, started_at, finished_at}` |
| `counts` | object | Per severity |
| `share` | object or null | `{token_hash, created_at, revoked_at}` |
| `error` | object or null | Problem object |
| `created_at` | date | |

Indexes: `{owner_id: 1, created_at: -1}`; `{owner_id: 1, idempotency_key: 1}` unique, partial on `idempotency_key` existing; `{share.token_hash: 1}` sparse.

## findings
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `owner_id` | ObjectId | |
| `scan_id` | ObjectId | |
| `project_id` | ObjectId | |
| `rule_id` | string | |
| `severity` | string | |
| `confidence` | string | |
| `status` | string | Classification: `likely \| confirmed \| dismissed` (`finding.schema.json`) |
| `state` | string | Lifecycle: `OPEN \| PATCH_PROPOSED \| PATCH_VERIFIED \| PATCH_FAILED \| RESOLVED \| FIXED_LIVE \| DISMISSED` |
| `location` | object | Per `finding.schema.json` |
| `evidence` | object | Redacted |
| `fingerprint` | string | 64 hex |
| `ai_adjusted`, `ai_original_severity`, `ai_rationale` | | Present only after triage |
| `dismiss_reason` | string or null | |
| `created_at` | date | |

Indexes: `{scan_id: 1}`; `{project_id: 1, fingerprint: 1}`; `{owner_id: 1, state: 1}`.

Note: `status` and `state` are separate fields. `status` is set by the engine and triage. `state` is set by the API and the fix lifecycle.

## jobs
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `type` | string | `scan \| fix \| live_check` |
| `owner_id` | ObjectId | |
| `payload` | object | `{scan_id}` or `{finding_id, approval}` |
| `status` | string | `queued \| running \| done \| failed \| dead` (paused for approval is `running` with `checkpoint_pending: true`) |
| `attempts` | int | Max 3 (REQ-ARCH-010) |
| `lease_owner` | string or null | |
| `lease_expires_at` | date or null | |
| `run_after` | date | |
| `result` | object or null | Fix jobs: `{outcome, patch, attempts_summary}`. `patch` holds the diff text, at most 80 changed lines |
| `thread_id` | string | Fix jobs: equals `_id` as a string (REQ-AGT-018) |
| `cost_inr` | number | Summed from `llm_calls` on completion |
| `created_at` | date | |

Indexes: `{status: 1, run_after: 1}`; `{lease_expires_at: 1}`; `{owner_id: 1, created_at: -1}`.

## llm_calls
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `job_id` | ObjectId | |
| `owner_id` | ObjectId or null | Null for bench runs |
| `role` | string | `fix \| triage \| eval` |
| `provider` | string | `anthropic \| google` |
| `model` | string | |
| `free_tier` | bool | |
| `input_origin` | string | `user_code \| bench` |
| `input_tokens`, `output_tokens` | int | |
| `cost_inr` | number | |
| `latency_ms` | int | |
| `status` | string | `ok \| schema_invalid \| error \| refused` |
| `created_at` | date | |

Indexes: `{job_id: 1}`; `{created_at: 1}` TTL, 90 days (`expireAfterSeconds: 7776000`). The 90-day retention is a choice of this spec, not from the seed; see the report.

## eval_runs
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `config_hash` | string | 64 hex (REQ-EVAL-016) |
| `git_sha` | string | |
| `kind` | string | `detect \| fix \| ablation` |
| `suite` | string | `smoke \| full \| holdout \| none` |
| `model` | string | |
| `metrics` | object | Per `06-evals.md` |
| `created_at` | date | |

Indexes: `{created_at: -1}`; `{config_hash: 1, kind: 1}`.

## audit_log
| Field | Type | Notes |
|---|---|---|
| `_id` | ObjectId | |
| `project_id` | ObjectId | |
| `ts` | date | |
| `method` | string | Probe requests are GET, HEAD or OPTIONS only |
| `url` | string | |
| `resolved_ip` | string | |
| `status` | int or null | |
| `refused_reason` | string or null | SSRF or budget refusal |

Indexes: `{project_id: 1, ts: 1}`.

## rate_limits
| Field | Type | Notes |
|---|---|---|
| `_id` | string | `{scope}:{owner_id}:{window_start}` |
| `count` | int | |
| `expires_at` | date | |

Indexes: `{expires_at: 1}` TTL.

## checkpoints (LangGraph)
Collections created by `langgraph-checkpoint-mongodb`. Not defined here; keyed by `thread_id` (= fix job id). Confirmed class name is checked in T073.
