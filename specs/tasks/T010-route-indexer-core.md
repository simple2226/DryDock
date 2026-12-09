# T010 — Route indexer core
Status: done
Spec: specs/03-engine.md (REQ-ENG-002, REQ-ENG-003, REQ-ENG-004, REQ-ENG-005)
Depends on: T004
Track: engine
Model/effort: opus/high
Touches: packages/engine/drydock_engine/indexer/, packages/engine/tests/indexer/

## Goal
Parse Python with stdlib `ast` into a `RouteIndex`, resolving every FastAPI router form listed in the seed §4.1.

## Acceptance
- [x] A file that fails to parse yields zero routes and one diagnostic, with no exception (REQ-ENG-002)
- [x] Routes record methods, full path, handler, dependencies, path params, body params and decorator kwargs (REQ-ENG-003)
- [x] Fixtures cover `FastAPI()`, `APIRouter(prefix=, dependencies=)`, `include_router(r, prefix=, dependencies=)`, `@x.get/post/put/patch/delete/api_route(methods=…)`, `Depends()`, `Security()`, and `Annotated[..., Depends(...)]`, each with a positive assertion (REQ-ENG-004)
- [x] Dependencies inherited from routers and `include_router` appear in the resolved set (REQ-ENG-005)
- [x] Engine has no network or file-system access beyond the `SourceFile` input (REQ-ENG-001)
- [x] Tests cite the REQ ids they prove

## Check
`make test-engine -k indexer`

## Out of scope
- App-level facts such as CORS (T011).
- Auth detection (T012).
