# 01 — System Architecture

> Status: Phase 1 design baseline (27 Dec 2026). Related ADRs: ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-009, ADR-012, ADR-013, ADR-016.

## 1. Architectural style

A **modular monolith** deployed as three runtime processes plus PostgreSQL:

| Process | Technology | Responsibility |
|---|---|---|
| `frontend` | React + TypeScript + Vite + Tailwind CSS SPA | Public site, Student / Officer / Admin portals; static build served by nginx (container) or Vite dev server (dev) |
| `api` | Python 3.11 + FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 | REST `/api/v1`, auth/RBAC, business services, rules/workflow/routing/benefit engines, document intake and authorised downloads |
| `worker` | Same Python package, separate entry point (`python -m app.workers.ai_worker`) | Consumes `processing_jobs` from PostgreSQL (`FOR UPDATE SKIP LOCKED`), runs the AI pipeline, writes OCR/extraction/comparison/report rows |
| `db` | PostgreSQL 16 (Docker image or local install) | Single source of truth |

Supporting components: local filesystem document storage behind a `StorageService` interface (Docker volume / `data/storage`), structured logging to stdout, optional Docker Compose stack.

No microservices, message broker or object storage are required for the prototype; each has an interface/seam (job queue table, `StorageService`) so it could be replaced later.

## 2. Repository layout (to be created in Phase 2)

```
SIH26239-Scholarship-Platform/
├── 01_Scheme_Data/              # existing research — preserved untouched
├── docs/                        # project docs + design/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory, middleware, router mount
│   │   ├── core/                # settings, security (hashing/tokens), logging, errors, enums, pagination
│   │   ├── db/                  # engine/session, declarative base, mixins
│   │   ├── models/              # SQLAlchemy models grouped by domain
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── api/
│   │   │   ├── deps.py          # get_db, get_current_user, require_permission, access scope
│   │   │   └── v1/              # routers: auth, public, students, schemes, applications,
│   │   │                        # documents, officer, admin, notifications, finance, health
│   │   ├── services/            # auth, users, profiles, applications, documents, reviews,
│   │   │                        # notifications, audit, finance, reports
│   │   ├── engines/             # pure/deterministic logic: rules, workflow, routing, benefits, matching
│   │   ├── ai/                  # pipeline: preprocess, classify, ocr, extract, compare, report, registry
│   │   ├── workers/             # ai_worker.py, job queue helpers
│   │   └── seed/                # seed loaders (roles/permissions, schemes from data files)
│   ├── alembic/                 # migrations
│   ├── tests/                   # pytest unit/integration
│   ├── pyproject.toml / requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                 # router, providers, layouts (Public, Student, Officer, Admin)
│   │   ├── api/                 # typed API client, endpoint wrappers
│   │   ├── features/            # auth, schemes, eligibility, applications, documents,
│   │   │                        # officer, admin, notifications, payments
│   │   ├── components/          # design-system primitives + shared composites
│   │   ├── lib/                 # formatters, guards, constants
│   │   └── styles/              # Tailwind config/tokens
│   ├── tests/ (or colocated __tests__), e2e/ (Playwright later)
│   ├── package.json, vite.config.ts, tailwind config
│   └── Dockerfile + nginx.conf (production build)
├── scripts/
│   ├── seed_demo_data.py        # synthetic demo fixtures (Phase 3/4)
│   └── synthetic/               # dataset generator + validation (Phase 7)
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md                    # updated at Phase 2 to describe real layout
```

Backend modules never import FastAPI objects into `engines/` or `ai/`; those are plain Python and independently unit-testable.

## 3. Dependency rules

```
api routers ──► services ──► engines (rules/workflow/routing/benefits)
     │              │
     │              ├──► models / db session
     │              ├──► storage interface
     │              ├──► integrations interfaces (manual/mock)
     │              └──► audit/notifications
     └──► schemas (Pydantic) / deps (auth, scope)

worker ──► DB job queue ──► ai pipeline ──► storage interface ──► engines/rules report builder
```

- Only `api/deps.py` decodes tokens and resolves current user/roles/permissions/assignment scope.
- Services receive an explicit `AccessContext` (user id, roles, permissions, optional assignment scopes) for scoped queries; no service trusts a path/query ID without scope checks.
- No raw SQL string concatenation; all queries via SQLAlchemy ORM/expressions.

## 4. Runtime topology

```mermaid
flowchart LR
    B[Browser - React SPA] -->|HTTPS /api/v1 JSON + cookies| API[FastAPI api container]
    API --> DB[(PostgreSQL)]
    API --> FS[(Document storage volume)]
    W[AI worker container] --> DB
    W --> FS
    API -. enqueue processing_jobs row .-> DB
    W -. poll FOR UPDATE SKIP LOCKED .-> DB
```

- `docker-compose.yml` services: `db` (postgres:16-alpine, named volume, healthcheck), `api` (depends on db healthy, runs `alembic upgrade head` then uvicorn), `worker` (same image, worker entry point, depends on db healthy), `frontend` (nginx serving built SPA, proxies `/api` to api in container network).
- Local development without full Compose: PostgreSQL + `uvicorn --reload` + worker + `npm run dev` (Vite proxy `/api` → `http://localhost:8000`).
- Configuration exclusively via environment variables (`.env` read by Compose/pydantic-settings; `.env.example` committed). Key settings: `DATABASE_URL`, `JWT_SECRET`, `ACCESS_TOKEN_TTL_MIN`, `REFRESH_TOKEN_TTL_DAYS`, `STORAGE_ROOT`, `MAX_UPLOAD_MB`, `CORS_ORIGINS`, `AI_WORKER_POLL_SECONDS`, `AI_MAX_ATTEMPTS`, `ENV` (`development`/`test`/`production`).

## 5. Key request flows

### 5.1 Student submission → AI processing
1. `POST /applications/{id}/submit`: validate ownership, draft status, scheme version active, mandatory fields, mandatory document slots present and currently valid.
2. In one DB transaction: set application `status=AI_PROCESSING`, `ai_status=QUEUED`, create immutable `application_revisions` row (snapshot form data + document ids), insert `processing_jobs` (`initial_processing`), append `status_history`, insert notification + audit log.
3. Worker polls a `QUEUED` job (`FOR UPDATE SKIP LOCKED`), marks `RUNNING`, processes each current document (preprocess → classify → OCR → extract), stores results, runs document completeness + cross-document comparison + rule-input mapping, writes `verification_reports` + `verification_findings`.
4. On completion: application `ai_status=COMPLETED`, `status=UNDER_REVIEW`, `current_stage_key` = first review stage of workflow, routing evaluated (`applications.is_unassigned`), notifications + audit.
5. On job failure after retries: `ai_status=FAILED`, `status=UNDER_REVIEW` at first stage, report/failure recorded, officer can proceed with manual review or trigger a re-run; application never stays blocked in `AI_PROCESSING`.

### 5.2 Officer action
1. `POST /officer/applications/{id}/actions` with `{action, remarks?, reason?, correction_items?}`.
2. deps resolve active assignment scope; service loads workflow definition for the application’s `scheme_version_id`; validates action exists for `(current_stage_key, action)` and actor role/permission, requires reason where configured.
3. Applies transition in a transaction: update application status/stage, next-stage routing, `status_history`, `officer_reviews`, correction request rows (if `request_correction`), notification(s), audit log; if `approve`, creates `sanctions` (Phase 10) inside the same transaction (no payment created automatically until finance service step).

### 5.3 Correction resubmission
- `CORRECTION_REQUIRED` application: student edits form fields and/or uploads replacement documents (new `documents` version rows, old marked non-current).
- `POST /applications/{id}/resubmit`: validate open correction items addressed, create new revision, enqueue `document_rerun` (changed documents only) or `full_rerun` if form fields changed; status → `AI_PROCESSING`, `ai_status=QUEUED`. On completion returns to `correction_requests.return_stage_key` recorded when correction was requested.

### 5.4 Download/preview
- `GET /documents/{id}/file?disposition=inline|attachment` — authorised owner (student, own applications), scoped officer, or admin; checks current/historical permission; streams from storage; `X-Content-Type-Options: nosniff`, explicit content type, no directory listing, audit-logged.

## 6. Background processing

- Job queue lives in PostgreSQL (`processing_jobs`). Worker loop: claim next eligible job with `FOR UPDATE SKIP LOCKED`, set `RUNNING`/`started_at`/`worker_id`, commit, process outside the lock, update rows in short transactions.
- Retries: up to `AI_MAX_ATTEMPTS` (default 3) with incremented `attempts`; crash recovery reclaims `RUNNING` jobs whose `heartbeat_at` is stale (`> 5 min`).
- Idempotency: each job produces results keyed by `(document_id, job_id)`; only one active (`QUEUED`/`RUNNING`) job per document via partial unique index; re-running creates a new job/report; old reports retained.
- Failure isolation: per-document errors (unreadable/corrupt) produce document-level findings and report `overall_status=partial/needs_reupload`, not a crashed job. Unexpected job exceptions mark `FAILED` with `last_error` (no secrets/paths beyond safe summary).

## 7. Cross-cutting behaviour

| Concern | Design |
|---|---|
| Config | `pydantic-settings` `Settings` object loaded once; fails fast on missing required secrets in non-test env |
| Logging | JSON-ish structured logging to stdout with request id (`X-Request-ID` generated if absent), user id where known; never log passwords, tokens, full form data or raw identity identifiers |
| Error envelope | See `03-api-contract.md` §2; unhandled exceptions → generic 500 with request id, details only in server log |
| Transactions | One service call = one DB transaction where possible; audit rows written in same transaction as the change they describe |
| Time | All timestamps `TIMESTAMPTZ` in UTC, serialized ISO-8601; dates for DOB/validity as `DATE`; server-side `now()` |
| IDs | Internal PKs UUID (generated in Python); human codes (`application_no`, `rule_code`, `slot_key`) unique text |
| Soft deletion | Avoided for core records; `is_active`/`status` fields; audit records append-only; drafts may be hard-deleted only when still `DRAFT` and no submit history |
| Optimistic locking | `row_version` integer on `applications`; update requires matching version (409 on conflict) |
| Request limits | Upload max size from settings; JSON body size limited; list endpoints paginated |
| Static content | Frontend only; API never serves uploaded files as static assets |

## 8. Services boundary summary

| Service | Core responsibilities |
|---|---|
| `AuthService` | register student, login, refresh rotation, logout, password change/reset, account status |
| `ProfileService` | student profile read/update, required-field completeness |
| `SchemeConfigService` | read active scheme versions, form fields, document requirements, benefits, rules; admin version editing (draft/new version) |
| `RulesService` | build evaluation context, evaluate pre-check/renewal, persist `rule_evaluations` |
| `ApplicationService` | create draft, autosave, submit, withdraw, resubmit, timeline assembly, duplicate checks |
| `DocumentService` | upload validation, versioning, checksum/duplicates, completeness snapshot, authorised fetch |
| `ReviewService` | officer detail projection, action validation/execution, finding overrides, review history |
| `RoutingService` | resolve next stage + whether active assignments exist; unassigned flag; queue queries |
| `BenefitService` / `FinanceService` | sanction breakdown from benefit config; simulated transactions; retry scenario |
| `NotificationService`, `AuditService` | in-app notifications; append-only audit writer |
| `ReportService` | workload/status/AI-flag aggregates, exports |

## 9. Environment behaviour matrix

| Setting | development | test | production |
|---|---|---|---|
| Docs `/docs` Swagger | on | off/on optional | off unless enabled |
| Refresh cookie `Secure` | off for http localhost (configurable) | off | on |
| CORS | configured origins (dev frontend) | test client only | composed origin |
| Password reset token delivery | logged at WARNING in dev + returned in response only when `ENV=development` (clearly marked dev helper) | test capture | email adapter (mock outbox table / console); no token in response |
| Integration adapters | manual/mock | manual/mock | manual/mock (live unimplemented) |

## 10. What is deliberately simple for the prototype

- Single-currency, single-annual-sanction simulated finance (one transaction per sanction; retry creates a new attempt).
- One process each for API and worker; horizontal scaling unnecessary.
- Email/SMS as mock outbox/console, in-app notifications are the functional channel.
- No external cache/queue; PostgreSQL is sufficient.
