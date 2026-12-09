# T100 — Dockerfile: one image, two commands, non-root, read-only root
Status: todo
Spec: specs/08-api-web-ops.md (REQ-OPS-003); specs/07-security.md (REQ-SEC-003); specs/01-architecture.md (REQ-ARCH-003)
Depends on: T001
Track: ops
Model/effort: sonnet/medium
Touches: Dockerfile, .dockerignore, infra/docker-compose.yml (optional local stack)

## Goal
Build one image that runs as `api` or `worker` and runs non-root with a read-only root filesystem and writable `/tmp`.

## Acceptance
- [ ] Image runs `api` and `worker` via the first argument (REQ-OPS-003, REQ-ARCH-003)
- [ ] Container runs as a non-root UID (REQ-OPS-003)
- [ ] `docker run --read-only` with `/tmp` tmpfs: writes outside `/tmp` fail (REQ-SEC-003)
- [ ] Image runs without Vercel or Railway environment variables (REQ-OPS-004)
- [ ] Tests cite the REQ ids they prove

## Check
`docker build -t drydock . && docker run --rm --read-only --tmpfs /tmp drydock worker --help`

## Out of scope
- Platform config (T102).
