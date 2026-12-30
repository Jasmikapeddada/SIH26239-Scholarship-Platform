# SIH26239 — Development Status

> **Last updated:** 29 December 2026 (500 synthetic documents, and synthetic signatures, tampered documents and name pairs for the team's tests). Section 0 is the current position; sections 3 to 3e are history.
> **How to use:** Update this file at the end of every working session. It is the short status snapshot; session memory and instructions live in `docs/PROJECT_MASTER_CONTEXT.md`.

---

## 0. Current position (29 December 2026)

**Completed:** Phase A and Phases 4 to 7 for Pre-Matric, Post-Matric and NFST. Phase 7 made 500 synthetic documents (for each of Aadhaar, income, caste and marksheet: 100 documents and 25 zerox copies) with their correct answers. Also 1,600 invented signatures and 100 signed declaration pages, 200 tampered documents with untouched twins, and 400 name pairs for the team's tests. Audit defects D1–D9 and D11, and S1–S4, are fixed.

**Verified:** 335 backend tests (after the automatic demo accounts were added) and 54 frontend tests (Phase 6, not changed since); the document checker found no problems in the 500 files the signatures, the tampered documents or the name pairs; an OCR trial read 94% of the printed fields on the readable documents and 96% on the zerox copies. From Phase 6: ruff, ESLint and build clean; upgrade, seed and simultaneous uploads on PostgreSQL 16; the full document journey in Chrome. Docker Compose was not run.

**Remaining:** Phases 8–13. Top Class and NOS are **on hold** until the team supplies their data; do not configure them before the owner says so.

**Issues:** NFST 55% marks need official MoTA clarification (OQ-05); no 2026-27 order for Pre-Matric or Post-Matric (OQ-01, OQ-02); no official source on withdrawal (OQ-27); D10 (Phase 9), S5–S7 (Phase 12).

**Limits until later phases:** documents are checked for safety, not for content; reading them is Phase 8. A submitted application stays `SUBMITTED`. Officers have no screens yet (Phase 9). Applications submitted before Phase 6 have no documents.

**Later phases must add:** document facts for the rules, the `processing_jobs` table and worker (Phase 8); uploads in `CORRECTION_REQUIRED` and the officer viewer (Phase 9).

**Planned, not built:** student signature verification, added after Review 0 (`docs/design/10-signature-verification-design.md`, OQ-28).

**Next task:** the team tests algorithms for each step and the owner sends the choice. Do not start Phase 8 before that. Then read `scripts/synthetic/README.md` first.

---

## 1. Current phase

| Field | Value |
|---|---|
| Current phase | **Phase 7 finished**; Top Class and NOS on hold |
| Next phase | **Phase 8 — AI/ML**, after the team's algorithm tests and the owner's choice |
| Application code written | Backend: 26 tables (19 foundation + 7 scheme-configuration tables), Alembic `0001_foundation` + `0002_scheme_config`, idempotent seed + config-bundle loader, auth service/routes, rules/benefits/documents/institution-eligibility engines, public catalogue + student discovery + admin scheme configuration APIs. Frontend: auth flows/guards/portal shells, public scheme catalogue + detail, student scheme discovery + config detail, admin scheme catalogue + version workspace (tabs, JSON edit modals, activation/retirement) |
| Repo branch / state | Working copy is this local folder. Phases 0–3 are in Git history (`dc9ec4a`); Phase 4 was never committed. Nothing is pushed without the owner's approval |
| Schema migrations | `0005_documents` (documents table, reuse setting), after `0004_applications` (8 application tables, 4 columns), `0003_refresh_token_family`, `0001_foundation` (19 tables) + `0002_scheme_config` (7 new tables + `scheme_versions` columns + enum check constraints; partial unique index one active version per scheme+year); upgrade/`alembic check`/downgrade verified on SQLite (tests) and PostgreSQL 16 (Docker) |
| Tests | Backend 335 pytest tests and frontend 54 Vitest tests passing (6 files) |
| AI models trained | None |
| Datasets | `05_Test_Data/synthetic_documents/`, 500 documents (version 1.1.0), 1,600 signatures and 100 declaration pages, 400 tampering files, 400 name pairs (each version 1.0.0), not in Git; made by `scripts/synthetic/` |

---

## 2. Phase dashboard

| Phase | Title | Status | Notes |
|---|---|---|---|
| 0 | Project knowledge ingestion | ✅ Complete | 11 documents in `docs/` |
| 1 | System design and architecture | ✅ Complete | 10 design files under `docs/design/`; OQ-21 resolved (research-pending catalogue entries); stack locked (OQ-17) |
| 2 | Repository and development foundation | ✅ Complete | Backend/frontend scaffolds, base UI kit, Docker Compose verified (`db`/`api`/`frontend`), CI workflow, README run instructions |
| 3 | Database and authentication | ✅ Complete | 19-table foundation migration, idempotent seed, full auth API + RBAC/rate limit/audit, auth UI + guards + portal shells; verified on PostgreSQL via Compose |
| 4 | Scholarship scheme management | ✅ Complete for three schemes | `0002_scheme_config` (rules/form fields/document requirements/benefits/workflow), rules/benefits/documents engines, versioned research-derived seed configs, public/student/admin APIs, public catalogue/detail, student discovery, admin version workspace; verified on PostgreSQL via Compose |
| 5 | Application management | ✅ Complete for three schemes | Profile, pre-check, drafts, submit, withdraw, timeline, notifications; `0004_applications` |
| 6 | Document management | ✅ Complete for three schemes | Upload checks, versions, access, submission gate; `0005_documents` |
| 7 | Synthetic data generation | ✅ Complete for four document types | 500 files, answers, splits, checker; ADR-027 |
| 8 | AI/ML experimentation and implementation | ⬜ Pending | |
| 9 | Officer workflow | ⬜ Pending | |
| 10 | Simulated financial processing | ⬜ Pending | |
| 11 | Complete frontend integration | ⬜ Pending | |
| 12 | Testing and quality assurance | ⬜ Pending | |
| 13 | Deployment and final demonstration | ⬜ Pending | |

Detailed tasks and exit criteria: `docs/DEVELOPMENT_ROADMAP.md`.

---

## 3. What Phase 4 produced (28 Dec 2026)

- **Backend — schema (`0002_scheme_config`):** new tables `scheme_rules` (eligibility + renewal rule sets keyed by `rule_set`), `form_fields`, `document_requirements`, `benefit_components`, `workflow_definitions`, `workflow_stages`, `workflow_transitions`; `scheme_versions` gained `guideline_url`, `source_notes`, `created_by`, `activated_at`, `retired_at`; check constraints updated for new enum values (`RuleSeverity.exception`, `RuleOutcome/RuleFailureResult.not_applicable`); partial unique index `uq_scheme_versions_one_active` enforces one active version per scheme + academic year; unique constraints on rule `(version, rule_set, rule_code)`, form field `(version, application_type, field_key)`, document `(version, application_type, slot_key)`, benefit `(version, component_key)`, workflow stages/transitions. Migration is SQLite-compatible for tests and PostgreSQL-verified.
- **Backend — engines (`app/engines/`):** `rules/` (`facts.py`, `operators.py`, `conditions.py`, `derived.py`, `aggregate.py`, `engine.py`, `hashing.py` — pure Python, no FastAPI/SQLAlchemy); `benefits.py` (simulated totals: only additive fixed-rate components included, conditional `applies_to` via condition DSL, reference/tier/cap kinds displayed but excluded per ADR-021); `documents/completeness.py` (blocking only MISSING/INVALID on required slots; unreadable/wrong-type/manual-review become non-blocking `needs_attention`; conditional false → `NOT_REQUIRED`; never auto-rejects); `institutions/eligibility.py` (6 Post-Matric / 5 NFST checks; missing registry → `pending`). Research-domain operators added: `equals_sum_of`, `equals_field`, `valid_for_class_IX_and_X`, `valid_for_class_X`, `verified`, `verified_or_not_yet_processed`; derived facts cover tribe-listing (OQ-10, never inferred), guardian-aware family income, orphan-under-guardian, age on 1 August, bank readiness and remaining course tenure.
- **Backend — seed/config bundles:** `backend/scripts/build_scheme_configs.py` maps the existing research files (left untouched in `01_Scheme_Data/`) to canonical bundles in `app/seed/configs/`:
  - `pre_matric_2025_26.json` — guideline 17 Oct 2022, effective 2022-10-17; 26 rules, 9 document slots, 6 benefits, 21 form fields, 5 workflow stages, 12 transitions. Income-certificate rules (`PM009`/`PMR007`/`PMDOC004`) carry the orphan-supported-by-guardian exception.
  - `post_matric_2025_26.json` — guideline 15 Mar 2023, effective 2022-04-01; 19 rules (`PMT001`–`PMT010`, `PMTR001`–`PMTR009`, normalised from prose per OQ-12 with notes), 9 document slots, 13 benefits, 24 fields, 5 stages, 12 transitions.
  - `nfst_2026_27.json` — no guideline date printed in the retained source (left `null`), effective 2026-04-01; 26 rules, 19 document slots, 8 benefits, 26 fields, 5 stages, 12 transitions; NFST portal-vs-guideline conflict retained as manually-reviewed conditional rule NF003 (OQ-05).
  - `python -m app.seed` remains idempotent and loads catalogue, roles, permissions, accounts, demo institution/officers plus these three active versions (Top Class/NOS stay `research_pending`).
- **Backend — APIs/services:** `app/services/scheme_service.py` (~65 functions) with `SchemeActor` audit logging; `app/schemas/schemes.py`; routers `app/api/v1/public.py` (`GET /public/schemes`, `/public/schemes/{code}`, `/public/meta`), `schemes.py` (`GET /schemes/{code}/config` STUDENT-only; `GET /schemes/{code}/document-checklist` STUDENT + 5 officer roles), `admin_schemes.py` (all `/admin` routes gated by `admin:schemes`: scheme catalogue create/update, version list/create with optional clone, version bundle/metadata/activate/retire, child CRUD for rules/form fields/document requirements/benefit components, workflow get/replace). Draft-only edits (409 `INVALID_STATE` on active/retired), shared seed validators (422 `VALIDATION_ERROR` with `details:[{field, issue}]`), duplicate codes 409 `CONFLICT`, activation retires the previous active same-scheme/year version, every change audited. Public/student projections are sanitised (no operators, expected values, `applies_when`); research-pending detail returns `{code, name, status, catalogue_note}` only; config/checklist return 409 `SCHEME_NOT_OPEN`. Contract updated in `docs/design/03-api-contract.md`; ADR-023 added.
- **Backend — tests:** `tests/engines/` (123 tests: engine unit tests, Pre-Matric/Post-Matric/NFST research-case adaptations through `research_adapter.py`, benefits/documents/institution eligibility), `tests/test_schemes_api.py` (15: public catalogue/detail/meta, research-pending limits, student config defaults/fresh vs renewal/errors, checklist roles, admin RBAC, catalogue/versions/bundle, scheme create/update/validation/audit, clone→edit→activate→discovery→new version retires old→retire/immutability, draft child CRUD + workflow replace + reactivation, from-scratch scheme activation), plus updated `test_seed.py`/`test_migrations.py` → **184 passed**; `ruff` clean (`app tests alembic scripts`).
- **Frontend:** `src/api/types.ts` Phase 4 DTOs; `src/features/schemes/` (`api.ts`, `errors.ts`, `format.ts`, `badges.tsx`, `SchemeCardGrid.tsx`, `VersionSummarySections.tsx`, `JsonEditModal.tsx`, `templates.ts`, `admin/{MetadataModals,ConfigTables,CreateVersionModal}.tsx`); public pages `src/pages/schemes/{SchemeCataloguePage,SchemeDetailPage}.tsx` (`/schemes`, `/schemes/:code`); portal pages `src/pages/portal/{StudentLayout,StudentPortal,StudentSchemesPage,StudentSchemeDetailPage,AdminLayout,AdminPortal,AdminSchemesPage,AdminSchemeDetailPage,AdminSchemeVersionPage}.tsx`; `App.tsx` nested routes under `/student` and `/admin` plus public scheme routes; `PublicLayout.tsx` adds Schemes nav link; `HomePage.tsx` Phase 4 copy + "Browse schemes" CTA; `Modal.tsx` fixed so parent re-renders do not steal focus while typing. Admin version workspace has tabs Details/Rules/Form fields/Documents/Benefits/Workflow, add/edit via schema-shaped JSON modals with server validation errors, deactivate/reactivate toggles, workflow replace, activation/retirement confirmations with listed validation details, read-only active/retired snapshots.
- **Frontend tests:** new `src/test/schemeFixtures.ts` (synthetic fixtures) and `src/features/schemes/schemes.test.tsx` (16 tests: public catalogue active + research pending, error/retry, active detail, pending detail, unknown code; student discovery, config fetch with bearer token + application-type switch, no config fetch for pending, `SCHEME_NOT_OPEN`; admin catalogue, draft clone creation, rule edit/toggle, version details + all tabs + workflow replace, activation validation errors then success, active read-only + retire, retired read-only); `App.test.tsx` updated for Phase 4 copy → **4 files, 43 passed**; `eslint` clean; `tsc --noEmit && vite build` succeeded.
- **Verified (28 Dec 2026):** backend `ruff` clean, `pytest` **184 passed**; frontend `lint` clean, `test` **43 passed**, `build` succeeded; Alembic upgrade/`check`/downgrade/upgrade on PostgreSQL 16 through Compose; Docker Compose smoke (seed idempotency, public + student + admin API routes via nginx and direct API, research-pending responses, admin clone/activate/retire flow) — results recorded in `docs/CHANGELOG.md`. GitHub Actions CI result for the Phase 4 commit recorded after push.
- **Not covered yet (by design):** eligibility pre-check endpoint, applications/drafts, document upload/storage, notifications, AI pipeline, officer queues/actions, finance simulation, email delivery (OQ-26). Top Class and NOS remain `research_pending`. Policy gaps OQ-01/02/05/06/07/10/12 remain open and are labelled in seed configs (manual-review rules, reference-only benefits).
- **Environment note:** (fill in during verification if anything notable — e.g. disk space).

## 3b. What Phase 3 produced (28 Dec 2026)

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

## 3c. What Phase 2 produced (27 Dec 2026)

- **Root:** `.gitignore`, `.editorconfig`, `.env.example`, `docker-compose.yml` (`db` PostgreSQL 16 + `api` + `frontend` nginx), `.github/workflows/ci.yml`, README platform section (original research content preserved), `scripts/README.md`.
- **Backend (`backend/`):** `requirements*.txt`, `pyproject.toml` (ruff + pytest), `Dockerfile`, `app/main.py` app factory (request-ID/security-headers middleware, CORS, exception handlers, versioning), `app/core/{config,enums,errors,logging}.py`, `app/db/session.py`, `app/api/v1/{health,router}.py`, tests (`test_health`, `test_errors`, `test_settings`). `GET /health` liveness and `GET /api/v1/health` readiness (database + storage). Controlled-vocabulary enums from design 02.
- **Frontend (`frontend/`):** Vite + React 18 + TS + Tailwind 3 config with design tokens, ESLint/Vitest setup, `Dockerfile` + nginx config, typed API client (`src/api/client.ts`), `PublicLayout`, `AppShell`, `HomePage` (honest Phase 2 foundation page with live readiness readout), `NotFoundPage`, base UI kit (`Button`, `Input`, `Textarea`, `Card`, `Badge`/`SimulatedBadge`, `Callout`, `DataTable`, `EmptyState`, `Modal`, `Stepper`), component tests.
- **Verified locally:** backend `ruff` clean, `pytest` 16 passed; frontend `eslint` clean, `vitest` 6 passed, `tsc --noEmit && vite build` succeeded. **Docker Compose verified** on the development machine: `docker compose up --build -d`, `db` healthy, `http://localhost:8000/health` and `/api/v1/health` returned `ok` (`database: ok`, `storage: ok`), nginx at `http://localhost:8080` served the SPA and proxied `/api/v1/health`; missing API route returned the standard `NOT_FOUND` envelope with `request_id`. Containers were stopped after verification.
- **Not yet verified on GitHub:** the CI workflow has not run remotely until the Phase 2 commit is pushed.

## 3d. What Phase 1 produced (27 Dec 2026)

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

## 3e. What Phase 0 produced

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
| OQ-03 | Top Class official guideline + notified institution/course list missing (catalogue entry stays `research_pending`, not open for applications) | Before enabling Top Class configuration (priority scheme) |
| OQ-04 | NOS official guideline missing (catalogue entry stays `research_pending`, not open for applications) | Before enabling NOS configuration |
| OQ-05 | NFST portal vs guideline conflict (PG 55%, DOB/age) — seeded rule NF003 remains conditional/manual review | Before NFST rules finalised |
| OQ-12 | Post-Matric rules normalised into machine rules (`PMT001`–`PMT010`, `PMTR001`–`PMTR009`) with OQ-12 notes and guideline sections; team verification against the 2023 PDF still pending | Before treating Post-Matric rules as verified for 2026-27 |
| OQ-01/02 | Pre-Matric 2026-27 continuation; Post-Matric amendments — seeded versions are Pre-Matric 2025-26 (guideline 17 Oct 2022), Post-Matric 2025-26 (guideline 15 Mar 2023, effective 2022-04-01), NFST 2026-27 (guideline date not printed) | Before labelling rules current for 2026-27 |
| OQ-10 | Institution/course/empanelment registries are synthetic-only; institution eligibility checks return `pending` when no registry row exists | Before real institution eligibility decisions (Phase 5+ demo uses synthetic data) |
| OQ-17 | ~~Confirm stack / Docker / PostgreSQL~~ **Resolved 27 Dec 2026:** stack locked; PostgreSQL + Docker available | Closed |
| OQ-21 | ~~Top Class/NOS handling~~ **Resolved 27 Dec 2026:** option (a) — generic Phase 1 design; research-pending catalogue entries; priority build Post-Matric + NFST | Closed |
| OQ-22 | ~~Initial authentication mechanism~~ **Resolved 28 Dec 2026:** implemented per ADR-014/ADR-022 (memory-held HS256 access JWT + rotating opaque refresh cookie) | Closed |
| OQ-26 | Password-reset delivery: development returns `dev_token`; no email provider configured | Before non-development deployment (Phase 13), decision needed for demo |
| OQ-18 | OCR engine feasibility in local environment | Phase 8 |
| OQ-15 | Closed: the Phase 7 set replaces the pilot | Done |

Full list: `docs/OPEN_QUESTIONS.md`.

---

## 5. Next session starting point

1. Read `docs/PROJECT_MASTER_CONTEXT.md` first, then this file and `docs/OPEN_QUESTIONS.md`.
2. Begin **Phase 5 — Application management** per `docs/DEVELOPMENT_ROADMAP.md`: implementing `docs/design/02-database-design.md` (applications, revisions/snapshots, form responses, status history, correction requests/items) and `docs/design/03-api-contract.md` §5/§7 (application draft CRUD, eligibility pre-check, submit, withdraw, timeline, notifications in-app) with ownership checks and audit.
3. Build on Phase 4 without rewriting it: resolve the active scheme version via `resolve_open_version`/config, evaluate eligibility with `app.engines.rules`, compute benefit estimates with `app.engines.benefits` (simulation-only), and use `app.engines.documents.completeness` when documents arrive in Phase 6. Student wizard: scheme selection from `/student/schemes` → eligibility pre-check → dynamic form driven by `/schemes/{code}/config` `form_fields` → preview → submit; dashboard application cards keep application/AI/payment statuses separate. Request new endpoints must be appended to `docs/design/03-api-contract.md` in the same commit.
4. Do not break Phases 3–4: existing accounts, auth flows, public/student/admin scheme APIs, seed idempotency (`python -m app.seed`) and config validation must stay green. Policy gaps (OQ-01/02/05/06/07/10/12) still constrain claims; Top Class and NOS remain `research_pending`.
5. After verification, update these documents and the owner's local folder. Never push to GitHub without the owner's approval.
