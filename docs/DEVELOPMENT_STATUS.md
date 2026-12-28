# SIH26239 — Development Status

> **Last updated:** 28 December 2026 (end of Phase 3).
> **How to use:** Update this file at the end of every working session. It is the short status snapshot; session memory and instructions live in `docs/PROJECT_MASTER_CONTEXT.md`.

---

## 1. Current phase

| Field | Value |
|---|---|
| Current phase | **Phase 3 — Database and authentication: COMPLETE (28 Dec 2026)** |
| Next phase | **Phase 4 — Scholarship scheme management** |
| Application code written | Backend: 19 SQLAlchemy models, Alembic `0001_foundation`, seed CLI, auth service/routes, RBAC/rate limiter/audit. Frontend: auth state, API client refresh flow, auth pages, route guards, role-aware portal shells |
| Repo branch / state | `main`; Phase 0/1/2 pushed (`2b04983`, `108f215`, `9f9acdd`); Phase 3 committed after verification |
| Schema migrations | `0001_foundation` (19 tables); upgrade/downgrade/`alembic check` verified on SQLite (test) and PostgreSQL 16 (Docker) |
| Tests | Backend 46 pytest tests passing; frontend 27 Vitest tests passing (3 files) |
| AI models trained | None |
| Datasets in repo | None (NFST pilot exists only in `C:\Users\jasmi\Downloads\…`) |

---

## 2. Phase dashboard

| Phase | Title | Status | Notes |
|---|---|---|---|
| 0 | Project knowledge ingestion | ✅ Complete | 11 documents in `docs/` |
| 1 | System design and architecture | ✅ Complete | 10 design files under `docs/design/`; OQ-21 resolved (research-pending catalogue entries); stack locked (OQ-17) |
| 2 | Repository and development foundation | ✅ Complete | Backend/frontend scaffolds, base UI kit, Docker Compose verified (`db`/`api`/`frontend`), CI workflow, README run instructions |
| 3 | Database and authentication | ✅ Complete | 19-table foundation migration, idempotent seed, full auth API + RBAC/rate limit/audit, auth UI + guards + portal shells; verified on PostgreSQL via Compose |
| 4 | Scholarship scheme management | ⬜ Next | Models/migrations for rules, benefits, document requirements, workflow; rules-engine package; scheme APIs + admin/student screens |
| 5 | Application management | ⬜ Pending | |
| 6 | Document management | ⬜ Pending | |
| 7 | Synthetic data generation | ⬜ Pending | Fix pilot defect OQ-15 |
| 8 | AI/ML experimentation and implementation | ⬜ Pending | |
| 9 | Officer workflow | ⬜ Pending | |
| 10 | Simulated financial processing | ⬜ Pending | |
| 11 | Complete frontend integration | ⬜ Pending | |
| 12 | Testing and quality assurance | ⬜ Pending | |
| 13 | Deployment and final demonstration | ⬜ Pending | |

Detailed tasks and exit criteria: `docs/DEVELOPMENT_ROADMAP.md`.

---

## 3. What Phase 3 produced (28 Dec 2026)

- **Backend — data layer:** `app/db/base.py` (naming convention, UUID/timestamp mixins), `app/models/{auth,profile,institution,scheme,integration,audit}.py` (19 tables: users, roles, permissions, join tables, refresh/password-reset tokens, student/officer profiles, States/UTs, institutions, integration adapters, schemes, scheme_versions, audit_logs), `app/db/session.py` session factory; Alembic `alembic.ini`, `alembic/env.py`, `alembic/versions/0001_foundation.py` (PostgreSQL `citext` emails, `Text` columns, indexes; SQLite-compatible for tests). State codes are 5-char (`IN-AP`, `IN-TS`, `IN-OD`, `IN-CG`, `IN-UK`, …).
- **Backend — seed:** `app/seed/seed_data.py` + `python -m app.seed` — 36 States/UTs, 7 roles, 29 permission codes, 5 scheme catalogue entries (Pre-Matric/Post-Matric/NFST `active`; Top Class/NOS `research_pending` with no rules/rates), 4 integration adapters (`disabled`), admin from `SEED_ADMIN_EMAIL`/`SEED_ADMIN_PASSWORD`, synthetic demo institution, 5 fictional officers (institution/district/state/central/committee, `@example.test`) and 1 demo student from `SEED_DEMO_PASSWORD`; idempotent (verify existing accounts; counts reported `0` on rerun).
- **Backend — auth/RBAC/security:** `app/core/security.py` (Argon2id, HS256 JWT access tokens, opaque refresh/reset tokens hashed SHA-256), `app/core/permissions.py` (permission registry + role matrix; `SELECTION_COMMITTEE` excludes `ai:rerun_scoped`), `app/core/rate_limit.py` (thread-safe sliding window; IP counts all login attempts, per-email counts failed only), `app/services/auth_service.py`, `app/services/audit.py`, `app/api/deps.py`, `app/api/v1/auth.py` (register, login, refresh, logout, forgot/reset/change password, me). Refresh cookie `HttpOnly; SameSite=Strict; Path=/api/v1/auth`, 7-day expiry, `Secure` derived from `cookie_secure` or `ENV=production`; CSRF header `X-Requested-With: fetch` required on refresh/logout; rotation + reuse revokes the token family; `token_version` invalidates access tokens after password change/reset; generic login errors; audit events for auth actions without secrets; `Retry-After` on 429.
- **Backend — tests:** `tests/conftest.py` (SQLite StaticPool, limiter disabled), `test_auth.py` (24), `test_seed.py` (5), `test_migrations.py` (1), plus existing health/errors/settings (16) → **46 passed**. `ruff check app tests alembic` clean.
- **Frontend:** `src/api/types.ts`, extended `src/api/client.ts` (access token in module memory only, credentials include, `X-Requested-With: fetch`, deduped one-time refresh+retry on 401, auth endpoints excluded from retry), `src/features/auth/` (`AuthProvider`, context, `roles.ts`, `guards.tsx` RequireAuth/RequirePortal/RedirectIfAuthenticated, `useSignOut`, `formErrors`, `AuthCard`, `PasswordField`, `PortalTopbar`), pages `src/pages/auth/{LoginRolePage,LoginPage,RegisterPage,ForgotPasswordPage,ResetPasswordPage,ChangePasswordPage,ForbiddenPage}.tsx`, portal shells `src/pages/portal/{StudentPortal,OfficerPortal,AdminPortal}.tsx`, updated `App.tsx` routes, `HomePage`, `PublicLayout` nav. Test helpers `src/test/{mockApi,authFixtures}.ts`; tests `client.test.ts`, `auth.test.tsx`, `App.test.tsx` → **3 files, 27 passed**; `eslint` clean; `tsc --noEmit && vite build` succeeded.
- **Docker/runtime:** `backend/Dockerfile` runs `python -m alembic upgrade head` before uvicorn; Compose passes seed/rate-limit env vars; `.env.example` documents `COOKIE_SECURE`, `RATE_LIMIT_ENABLED`, `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD`, `SEED_DEMO_PASSWORD`; README updated with migrate/seed/auth run steps.
- **Verified against PostgreSQL 16 through Compose:** `docker compose up -d --wait` → `db` healthy, `api` healthy (migration log `Context impl PostgresqlImpl`, startup complete), `frontend` healthy; `python -m app.seed` idempotent; smoke tests via nginx `:8080` and API `:8000`: `/health`, `/api/v1/health` (`database: ok`, `storage: ok`), student login + cookie flags, `/me`, refresh without CSRF → 403, refresh rotation, old refresh replay → 401 and family revoked, register → 201, case-insensitive duplicate → 409, logout → 204 then refresh → 401, forgot/reset (dev token in development) single-use → login, officer/admin logins, admin permission list (10 codes), failed-login per-email limit (5×401 then 429 with `Retry-After` and `RATE_LIMITED` envelope), SPA route `/login/officer` served, unknown API route → `NOT_FOUND`, unauthenticated `/auth/me` → `UNAUTHENTICATED`. DB after smoke: 9 users, 7 roles assigned across users, 25 audit rows covering `auth.login_failed/success`, `auth.refresh`, `auth.logout`, `auth.password_changed`, `auth.password_reset_requested/completed`, `auth.refresh_reuse_detected`, `auth.register`. Stack stopped with `docker compose down`.
- **Environment note:** C: drive filled to 0 bytes during image builds; reclaimed ~12 GB by clearing npm cache and the global pip cache (`npm cache clean --force`, `python -m pip cache purge`), then re-ran the Compose build and restarted the API after limiter probes. No user files deleted.
- **GitHub Actions CI:** run for `4b71e4c` completed successfully (jobs `backend` and `frontend` both success).
- **Not covered yet (by design):** email delivery for password reset (development returns `dev_token`; no mail provider configured — OQ-26), asynchronous/AI/application resources (later phases), PostgreSQL-specific concurrency tests beyond migration/seed/auth flow.

## 3b. What Phase 2 produced (27 Dec 2026)

- **Root:** `.gitignore`, `.editorconfig`, `.env.example`, `docker-compose.yml` (`db` PostgreSQL 16 + `api` + `frontend` nginx), `.github/workflows/ci.yml`, README platform section (original research content preserved), `scripts/README.md`.
- **Backend (`backend/`):** `requirements*.txt`, `pyproject.toml` (ruff + pytest), `Dockerfile`, `app/main.py` app factory (request-ID/security-headers middleware, CORS, exception handlers, versioning), `app/core/{config,enums,errors,logging}.py`, `app/db/session.py`, `app/api/v1/{health,router}.py`, tests (`test_health`, `test_errors`, `test_settings`). `GET /health` liveness and `GET /api/v1/health` readiness (database + storage). Controlled-vocabulary enums from design 02.
- **Frontend (`frontend/`):** Vite + React 18 + TS + Tailwind 3 config with design tokens, ESLint/Vitest setup, `Dockerfile` + nginx config, typed API client (`src/api/client.ts`), `PublicLayout`, `AppShell`, `HomePage` (honest Phase 2 foundation page with live readiness readout), `NotFoundPage`, base UI kit (`Button`, `Input`, `Textarea`, `Card`, `Badge`/`SimulatedBadge`, `Callout`, `DataTable`, `EmptyState`, `Modal`, `Stepper`), component tests.
- **Verified locally:** backend `ruff` clean, `pytest` 16 passed; frontend `eslint` clean, `vitest` 6 passed, `tsc --noEmit && vite build` succeeded. **Docker Compose verified** on the development machine: `docker compose up --build -d`, `db` healthy, `http://localhost:8000/health` and `/api/v1/health` returned `ok` (`database: ok`, `storage: ok`), nginx at `http://localhost:8080` served the SPA and proxied `/api/v1/health`; missing API route returned the standard `NOT_FOUND` envelope with `request_id`. Containers were stopped after verification.
- **Not yet verified on GitHub:** the CI workflow has not run remotely until the Phase 2 commit is pushed.

## 3c. What Phase 1 produced (27 Dec 2026)

`docs/design/` (index `README.md`):
- `01-system-architecture.md` — modular monolith (api + worker + PostgreSQL), final repo layout, data flows.
- `02-database-design.md` — full table/column/enum model, indexes, invariants, migration order.
- `03-api-contract.md` — `/api/v1` endpoint inventory (auth, public, student, schemes, applications, documents, notifications, officer, admin, health), error envelope, payload examples.
- `04-rules-engine-design.md` — rule schema, operator registry, `applies_when` DSL, derived facts, outcome aggregation, document completeness, canonical fixture format, seeding expectations.
- `05-workflow-routing-design.md` — lifecycle state machine, actions/transitions, provisional per-scheme chains, assignment scope + routing, correction loop, sanction/payment hook, notifications.
- `06-document-ai-pipeline-design.md` — storage/upload safety, job lifecycle, AI module protocols, report schema, comparison fields, evaluation plan, integration seams.
- `07-synthetic-data-design.md` — generator architecture, scenario catalogue with encoded defects, augmentation, splits, ground-truth outputs incl. `expected_outcomes.json`, validator.
- `08-ui-ux-design.md` — route map for all portals, design tokens, component inventory, wireframes, accessibility.
- `09-security-design.md` — threat model, auth/token flows, RBAC matrix, audit events, test checklist.

New ADRs: ADR-019 (PostgreSQL job queue), ADR-020 (AI never creates student corrections directly), ADR-021 (reference-only benefit components excluded from simulated totals). OQ-13 (canonical fixture format) resolved by design doc 04.

## 3d. What Phase 0 produced

### 3.1 Documents created (in `SIH26239-Scholarship-Platform/docs/`, mirrored to `ProjectFolder/docs/`)

| File | Purpose |
|---|---|
| `README.md` | Index and reading order for the docs set |
| `PROJECT_OVERVIEW.md` | Project identity, problem, objectives, roles, workflow, AI role, synthetic data, architecture, missing material |
| `REQUIREMENTS.md` | 14 requirement groups with IDs and priorities (M/S/C) and acceptance criteria |
| `REFERENCE_ANALYSIS.md` | What was inspected in the knowledge base, repo, staging copy, supported documents, two recordings, synthetic pilot, UDISE+ files; observed facts and defects |
| `SCHEME_WORKFLOW_SUMMARY.md` | Per-scheme official facts vs missing research, workflow model, routing rules |
| `OPEN_QUESTIONS.md` | OQ-01…OQ-25 with evidence, impact, interim handling, owner |
| `DEVELOPMENT_STATUS.md` | This file |
| `PROJECT_MASTER_CONTEXT.md` | Session-to-session memory and working agreement |
| `DEVELOPMENT_ROADMAP.md` | 14-phase task/criteria roadmap |
| `TECHNICAL_DECISIONS.md` | ADR-style log of proposed/accepted decisions |
| `CHANGELOG.md` | Change log of docs and (later) code |

### 3.2 Repository facts confirmed

- GitHub clone (`origin https://github.com/Jasmikapeddada/SIH26239-Scholarship-Platform`, `main`, latest commit `6753e88`) has **105 files**: README + three scheme data packages (`01_Pre_Matric` 36 files, `02_Post_Matric` 33 files, `05_NFST` 32 files). No app code.
- **Top Class** and **NOS** scheme research is absent. `02_Common_Data`, `03_AI_Dataset`, `04_Rules_Engine`, `05_Test_Data`, `DATA_DICTIONARY.xlsx` are absent.
- `ProjectFolder/` (staging copy) holds only 36 files: all of Pre-Matric plus the five official Post-Matric documents; its Pre-Matric `application_flowchart.mmd` is 0 bytes; other folders are empty.
- Rule sets available: Pre-Matric 16 eligibility (PM001–PM016) + 10 renewal (PMR001–PMR010) + 1 conditional benefit; NFST 16 eligibility (NF001–NF016) + 10 renewal (NFR001–NFR010); Post-Matric only prose lists (10 + 9) and 21 informal test cases.
- Test cases available: Pre-Matric 30, Post-Matric 21, NFST 27 (plus institution-level cases).
- Scheme IDs: `MOTA_PRE_MATRIC_ST`, `MOTA_POST_MATRIC_ST`, `MOTA_NFST_ST`.

### 3.3 External material inspected (not in repo)

- Knowledge base DOCX (read in full), Abstract PDF, Review 0 deck PDF, Review 0 script + HOD question bank PDF (partially read), two architecture PNGs.
- Recording 1: CAP website by seniors (JNTU-GV) — UI/UX observation only.
- Recording 2: AP Jnanabhumi portal — status tracking/checklist observation only; contains a real student’s data, **not copied**.
- Synthetic NFST pilot (100 applicants, 790 document PNGs, ground truth, 70/15/15 applicant-level splits, generator source): generator defect found in “ineligible” cohort (OQ-15).
- AP UDISE+ 2025-26 CSVs (Downloads): headers/row counts only; `pseudocode` lacks school names/UDISE codes.

---

## 4. Open items that could affect build (top ones)

| ID | Summary | Needed by |
|---|---|---|
| OQ-03 | Top Class official guideline + notified institution/course list missing | Before Top Class configuration (priority scheme) |
| OQ-04 | NOS official guideline missing | Before NOS configuration |
| OQ-05 | NFST portal vs guideline conflict (PG 55%, DOB/age) | Before NFST rules finalised (currently manual review) |
| OQ-12 | Post-Matric rules need normalisation to machine rules | Phase 4 seeding |
| OQ-01/02 | Pre-Matric 2026-27 continuation; Post-Matric amendments | Before labelling rules current for 2026-27 |
| OQ-17 | ~~Confirm stack / Docker / PostgreSQL~~ **Resolved 27 Dec 2026:** stack locked; PostgreSQL + Docker available | Closed |
| OQ-21 | ~~Top Class/NOS handling~~ **Resolved 27 Dec 2026:** option (a) — generic Phase 1 design; research-pending catalogue entries; priority build Post-Matric + NFST | Closed |
| OQ-22 | ~~Initial authentication mechanism~~ **Resolved 28 Dec 2026:** implemented per ADR-014/ADR-022 (memory-held HS256 access JWT + rotating opaque refresh cookie) | Closed |
| OQ-26 | Password-reset delivery: development returns `dev_token`; no email provider configured | Before non-development deployment (Phase 13), decision needed for demo |
| OQ-18 | OCR engine feasibility in local environment | Phase 8 |
| OQ-15 | Fix NFST synthetic pilot “ineligible” cohort defect | Phase 7 |

Full list: `docs/OPEN_QUESTIONS.md`.

---

## 5. Next session starting point

1. Read `docs/PROJECT_MASTER_CONTEXT.md` first, then this file and `docs/OPEN_QUESTIONS.md`.
2. Begin **Phase 4 — Scholarship scheme management** per `docs/DEVELOPMENT_ROADMAP.md`: implementing `docs/design/02-database-design.md` (scheme_versions, scheme_rules, renewal rules, document_requirements, benefit_components, workflow definitions/stages/transitions), `04-rules-engine-design.md` (canonical fixture format §10, operator registry, evaluator, aggregation), `03-api-contract.md` §6/§11.4, and design doc 05 for workflow config tables.
3. Phase 4 source material: `01_Scheme_Data/01_Pre_Matric` (16 eligibility + 10 renewal rules + 1 benefit conditional; 30 tests), `02_Post_Matric` (prose rules to normalise — OQ-12; 21 tests), `05_NFST` (16 + 10 rules; 27 tests). Top Class and NOS stay `research_pending` catalogue entries (no invented rules/rates). Record provenance and academic-year applicability on every seeded rule; do not label 2026-27 current where OQ-01/OQ-02 are unresolved.
4. Do not break Phase 3: existing test accounts are seeded by `python -m app.seed` (dev passwords from env; tests use `Synthetic-*` fictional values). Seed remains idempotent.
5. After verification (ruff/pytest, npm lint/test/build, Compose check if schema/seed changed), update continuity docs, mirror `docs/` to `ProjectFolder/docs/`, commit and push to GitHub `main`.
