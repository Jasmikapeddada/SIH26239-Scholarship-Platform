# Changelog — SIH26239 Scholarship Platform

All notable changes to project documentation and code are recorded here.
Format: `[Phase] - YYYY-MM-DD - summary` (newest first).

---

## [Setup] - 2026-12-30 — Demo accounts are created automatically

- `docker compose up --build -d` is now enough: in development the API container seeds reference data and the demo accounts when it starts. The owner chose to publish the demo passwords (`backend/app/seed/demo_accounts.py`, README).
- Blank `SEED_*` values mean the published passwords. Existing accounts keep theirs.
- Production creates no demo account and refuses to start while one still has a published password.
- Docker opens the website to the same PC only (`FRONTEND_BIND`), because the passwords are public.

## [Test data] - 2026-12-29 — Tampered documents and name pairs

- Added `05_Test_Data/synthetic_documents/tampering/`: 200 edited documents (changed text, copied inside the page, pasted from another document, erased; 50 each) and an untouched twin of each, with the edited area recorded.
- Added `ground_truth/name_pairs.csv`: 400 pairs of fictional names with the expected answer.
- New `scripts/synthetic/tampering.py` and `name_pairs.py`; `validate.py` checks both. The earlier documents and signatures are unchanged.
- The team's testing now counts tampering detection as step 7 and signature verification as step 8.

## [Test data] - 2026-12-29 — Synthetic signatures

- Added 1,600 invented signatures (per applicant: 5 references, 5 genuine, 5 imitations, 1 pasted copy) and 100 signed declaration pages to `05_Test_Data/synthetic_documents/`, for the team's signature tests.
- Added fixed lists of questions and pairs with the answers. They follow the existing 70/15/15 split of applicants.
- New `scripts/synthetic/signatures.py`; `validate.py` checks the new files too. The 500 documents are unchanged.
- The signature check itself is still not built.

## [Plan] - 2026-12-29 — Student signature verification

- Added to the plan after Review 0, at the owner's request: `docs/design/10-signature-verification-design.md`, ADR-028, AI-14, STU-15, OQ-28 and tasks in Phases 8, 9, 11 and 12. No code changed.
- Phase 8 now waits for the team's algorithm tests.

## [Phase 7, zerox copies] - 2026-12-29 — Zerox copies and a new place for the set

### Added
- 100 black-and-white zerox copies, 25 of each document type, in the same folders as the colour files: normal, faded, dark, and a copy of a copy. The file name is the original's name plus `_zerox`. The first 400 files did not change.

### Changed
- The set is now in `05_Test_Data/synthetic_documents/`. The generator and the checker use that folder by default.

### Verified
- 323 backend tests; ruff clean. The checker found no problems in the 500 files. The OCR trial read 96% of the printed fields on the zerox copies.

## [Phase 7] - 2026-12-29 — Synthetic documents

### Added
- `synthetic_documents/`: 400 fictional documents, 100 each of Aadhaar, income, caste and marksheet, for 100 fictional applicants. JPG, JPEG, PNG and PDF, with rotation, tilt, blur, noise, shadow and other effects. Not in Git.
- Correct answers for every file: field values, positions, printed text, effects, expected findings and rule results. Applicants are split 70/15/15.
- `scripts/synthetic/`: the generator, its settings, the checker and bundled fonts.
- `numpy` in `requirements-dev.txt`.

### Verified
- 321 backend tests; ruff clean. The checker found no problems in the 400 files.
- An OCR trial (RapidOCR) read 94% of the printed fields on the 397 readable files and nothing on the 3 unreadable ones. This shows the files are legible. It is not a result for the project's own reader, which comes in Phase 8.

### Not verified
- How close the results are to real documents. Running the generator on Windows.

## [Phase 6] - 2026-12-29 — Documents

Works for Pre-Matric, Post-Matric and NFST, fresh and renewal.

### Added
- Students can upload, view, download, replace and remove documents, with earlier versions kept.
- Checks on every file: real content type, size, damage, password lock. Unsafe files are not kept.
- An application cannot be submitted until its required documents are uploaded. The submission stores each document's version and checksum.
- Officers (within their assignment) and administrators can open submitted documents through the API. Their screens come in Phase 9.
- A Pre-Matric renewal reuses the income certificate of the approved earlier application.
- `sample_documents/`: placeholder files for trying uploads, made by `backend/scripts/make_sample_documents.py`. They are not the Phase 7 synthetic documents.

### Changed
- Pre-Matric `v3`: only the reuse setting above. Re-running the seed retires `v2`.
- Requests larger than `MAX_UPLOAD_MB` + 1 MB are refused before they are read.
- New backend packages: `pillow`, `pypdf`.

### Fixed
- Wide pop-up windows were always shown narrow.

### Database
- Migration `0005_documents`.

### Verified
- 308 backend and 54 frontend tests; ruff, ESLint, type-check and build clean.
- PostgreSQL 16: upgrade of a Phase 5 database with submitted applications, re-seed, no schema drift; twelve simultaneous uploads to one document gave versions 1 to 12; uploads and removals racing a submission were refused.
- Chrome: upload, refusal of a fake PDF, view, download, replace, remove and submit, at phone width and on a wide screen.

### Not verified
- Docker Compose, and any run on the owner's PC.

## [Phase 5] - 2026-12-29 — Student applications

Works for Pre-Matric, Post-Matric and NFST, fresh and renewal.

### Added
- Student profile, eligibility pre-check, drafts, submission, withdrawal, timeline and in-app notifications (API and pages).
- Application numbers per scheme and year, for example `NFST-2026-27-000001`. One live application per student, scheme, year and type.
- A submission stores the answers, the profile and the full rule result with its rules hash. Later profile changes do not alter it.
- Demo institutions for all three schemes, marked synthetic, created with the demo accounts.

### NFST 55% marks (OQ-05, owner's decision)
- NF003 stays configurable at 55 and can only send an application to an officer, never fail it.
- The rule holds both source positions (`policy_sources`). They are saved with each result and shown in the admin rules table. The officer review screen (Phase 9) must show them.

### Fixed
- Pre-Matric renewals: the form offered `passed`, but rule PMR003 expects `pass`, so every passing student would have failed.
- Students were asked questions only officers can answer (`false_statement_detected`, `continuing_eligibility_verified`); these are now officer inputs.
- Yes/no questions must be answered. Follow-up questions appear only when they apply.
- D7: missing profile and registry columns added.
- New versions: Pre-Matric `v2`, Post-Matric `v3`, NFST `v3`. Re-running the seed retires the earlier bundled ones.

### Database
- Migration `0004_applications`.

### Verified
- 268 backend and 52 frontend tests; ruff, ESLint, type-check and build clean.
- PostgreSQL 16: upgrade from a seeded Phase 4 database, re-seed, no schema drift; eight simultaneous creates gave one application; twelve simultaneous submits of six applications gave six unique numbers.
- Chrome at phone width: an NFST application from profile to submission, with 50% marks sent to an officer.

### Not verified
- Docker Compose, and any run on the owner's PC.

## [Phase 4] - 2026-12-29 — Finished for Pre-Matric, Post-Matric and NFST

Top Class and NOS are on hold by the owner's decision until the team supplies their data.

### Fixed (IDs from the takeover audit)
- D1 Post-Matric fresh form no longer returns 500; the validator now rejects options that are not a list.
- D2/S4 Limits and audit records use the visitor's address; `X-Forwarded-For` is trusted only from `TRUSTED_PROXIES`.
- D3 Two tabs refreshing together stay signed in; real reuse still ends the session.
- D4 Both parents' income is required before a family total is calculated.
- D5 The portal has a menu on small screens. D6 NFST M.Phil tenure is 2 years, Ph.D 5.
- D8 A scheme cannot be active without an active version. D9 nginx accepts 11 MB requests.
- D11 Internal notes no longer appear in public, student or officer text.
- S1 Reset tokens are returned only in development, with `DEV_EXPOSE_RESET_TOKEN=true`, for student-only accounts.
- S2 Production rejects sample or trivial `JWT_SECRET`. S3 Production rejects `COOKIE_SECURE=false`.
- Compose publishes the database and API ports on this computer only.

### Changed scheme configurations (compared with the official guideline text)
- Post-Matric `v2`: income certificate asked once and not from orphans under a guardian (§3.3); course duration field, good-conduct and attendance renewal checks `PMTR010`, `PMTR011` (§7).
- NFST `v2`: M.Phil tenure rules `NF009M`, `NFR004M`, M.Phil paid at ₹37,000 throughout (§3.1, §3.6); NF010 reads the test certificate slot.
- Pre-Matric stays `v1`; its rates and rules matched the guideline.
- Re-running the seed retires the earlier bundled version and activates the corrected one. If an administrator has already managed that year, it is loaded only as a draft.

### Database
- Migration `0003_refresh_token_family`.

### Verified
- 226 backend and 45 frontend tests; ruff, ESLint, type-check and build clean.
- PostgreSQL 16: upgrade from `0002` with data kept, re-seed, downgrade and re-upgrade; live API for all three schemes, fresh and renewal; four simultaneous refreshes.
- Chrome at phone width: menu, scheme page, two signed-in tabs.

### Not verified
- Docker Compose (no engine available) and the tests on the owner's PC.

---

## [Phase A] - 2026-12-29 — Takeover audit and recovery

### Added
- `docs/CLAUDE_TAKEOVER_AUDIT.md`.
- 79 files restored from commit `dc9ec4a`: Post-Matric and NFST research, Pre-Matric institution eligibility, `.gitignore`, `.env.example`, `.editorconfig`, `.dockerignore` files, CI workflow. The empty Pre-Matric flowchart was refilled.

### Changed
- Status, roadmap, master context, open questions and docs index corrected: Phase 4 is reopened.

### Verified
- 184 backend and 43 frontend tests pass; ruff, ESLint and build clean; PostgreSQL 16 migrations and seed work. Docker Compose not run.

### Not changed
- No application code. GitHub was read only.

---

## [Phase 4] - 2026-12-28 — Scholarship scheme management (partial)

Entry added during the audit, because the original session ended before writing one. Added migration `0002_scheme_config`, the rules, benefit, document and institution engines, three seeded scheme configurations, public/student/admin scheme APIs and their pages. Known defects are in the audit. Details: `DEVELOPMENT_STATUS.md` §3.

---

## [Phase 3] - 2026-12-28 — Database and authentication

### Added — backend
- `backend/alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/0001_foundation.py` — initial migration (19 tables; PostgreSQL `citext`, SQLite-compatible for tests).
- `app/db/base.py`; models `app/models/{auth,profile,institution,scheme,integration,audit}.py`; extended `app/core/enums.py` with institution/scheme-eligibility/document-validation enums and `PROTOTYPE_DISCLAIMER`.
- `app/core/security.py` (Argon2id, HS256 access JWT, opaque hashed refresh/reset tokens), `app/core/permissions.py` (29 permissions, role matrix incl. `SELECTION_COMMITTEE` excluding `ai:rerun_scoped`), `app/core/rate_limit.py` (sliding window, per-IP/per-email).
- `app/services/auth_service.py`, `app/services/audit.py`, `app/api/deps.py`, `app/schemas/auth.py`, `app/api/v1/auth.py` — `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/change-password`, `/auth/me`.
- `app/seed/seed_data.py`, `app/seed/__main__.py` — idempotent `python -m app.seed`: 36 States/UTs, 7 roles, 29 permissions, 5 scheme catalogue entries (Top Class/NOS `research_pending`), 4 disabled integration adapters, env-driven admin, synthetic demo institution, 5 fictional officers and 1 student (`@example.test`).
- Tests: `tests/test_auth.py` (24), `tests/test_seed.py` (5), `tests/test_migrations.py` (1); `tests/conftest.py` extended; `pyproject.toml` ruff excludes `alembic/versions`.
- Config: `app/core/config.py` adds `password_reset_ttl_min`, `rate_limit_enabled`, per-endpoint rate limits, `SEED_*` settings, `cookie_secure: bool | None` + `refresh_cookie_secure` property; `AppError` now carries optional `headers` (for `Retry-After`); `app/main.py` attaches session factory; `app/db/session.py` adds `build_session_factory`.

### Added — frontend
- `src/api/types.ts`; `src/api/client.ts` extended: memory-only access token, `credentials: 'include'`, `X-Requested-With: fetch`, deduped transparent refresh + retry on 401 for non-auth endpoints, `configureAuthBridge`.
- `src/features/auth/`: `AuthProvider.tsx`, `auth-context.ts`, `roles.ts`, `guards.tsx` (`RequireAuth`, `RequirePortal`, `RedirectIfAuthenticated`), `useSignOut.ts`, `formErrors.ts`, `AuthCard.tsx`, `PasswordField.tsx`, `PortalTopbar.tsx`.
- Pages `src/pages/auth/{LoginRolePage,LoginPage,RegisterPage,ForgotPasswordPage,ResetPasswordPage,ChangePasswordPage,ForbiddenPage}.tsx`; portal shells `src/pages/portal/{StudentPortal,OfficerPortal,AdminPortal}.tsx`; `src/lib/linkStyles.ts`; updated `src/app/App.tsx` (all auth + portal routes), `src/components/layout/PublicLayout.tsx` (Outlets + nav), `src/pages/HomePage.tsx` (Phase 3 copy + CTAs).
- Test helpers `src/test/{mockApi.ts,authFixtures.ts}`; tests `src/api/client.test.ts`, `src/features/auth/auth.test.tsx`, updated `src/app/App.test.tsx`.

### Changed — runtime and docs
- `backend/Dockerfile` runs `python -m alembic upgrade head` before uvicorn; `docker-compose.yml` passes rate-limit/seed env vars and updates header; `.env.example` documents new auth/rate-limit/seed settings.
- `README.md` platform section updated for Phase 3 (migrations, seed, demo accounts, auth pages/endpoints).
- `docs/DEVELOPMENT_ROADMAP.md` (Phase 3 checked complete, Phase 4 next), `docs/DEVELOPMENT_STATUS.md`, `docs/PROJECT_MASTER_CONTEXT.md`, `docs/TECHNICAL_DECISIONS.md` (ADR-014 implementation note, new ADR-022), `docs/OPEN_QUESTIONS.md` (OQ-22 resolved, OQ-26 opened), `docs/README.md`, `docs/CHANGELOG.md`.

### Verified
- Backend: `ruff check app tests alembic` clean; `pytest -q` **46 passed** (1 Starlette httpx deprecation warning).
- Frontend: `npm run lint` clean; `npm run test` **3 files, 27 tests passed**; `npm run build` (`tsc --noEmit && vite build`) succeeded.
- Migration: SQLite tests (upgrade/downgrade/upgrade + `alembic check`) and PostgreSQL 16 (Docker `db`; upgrade/check/downgrade/upgrade via smoke scripts outside the repo).
- GitHub Actions CI run for `4b71e4c`: completed successfully (`backend` and `frontend` jobs both success).
- Docker Compose end-to-end (`db` + `api` + `frontend`): `docker compose up -d --wait` all healthy; API log shows Alembic + startup; `docker compose exec api python -m app.seed` seeded once and was idempotent on rerun; HTTP smoke through nginx `:8080` and direct `:8000`: health/readiness, login, cookie flags (`HttpOnly; SameSite=Strict; Path=/api/v1/auth`), `/me`, CSRF 403 on refresh without header, rotation, reuse → 401 + family revoked, registration 201, case-insensitive duplicate 409, logout 204 then refresh 401, forgot/reset single-use, officer and admin logins, admin permission count 10, per-email failed-login limit 5×401 → 429 with `Retry-After` and `RATE_LIMITED`, SPA route 200, unknown API route `NOT_FOUND`, unauthenticated `/auth/me` → `UNAUTHENTICATED`; audit rows recorded for all auth events (25 rows in smoke DB). Stack stopped with `docker compose down`.

### Not changed / notes
- No scheme rules/rates/benefits seeded (only catalogue entries); `01_Scheme_Data/` untouched; Top Class and NOS remain `research_pending` with no invented content.
- No application/institution/user-management/officer-review APIs yet (later phases). No email delivery for password reset (OQ-26). Rate limiter is in-memory per process.
- Development machine C: drive reached 0 free bytes during image builds; recovered ~12 GB by clearing npm and pip caches; Docker Desktop restarted; no project or user data deleted.

---

## [Phase 2] - 2026-12-27 — Repository and development foundation

### Added
- Root: `.gitignore`, `.editorconfig`, `.env.example`, `docker-compose.yml` (PostgreSQL 16 `db`, `api`, nginx `frontend`), `.github/workflows/ci.yml` (backend ruff/pytest; frontend eslint/vitest/build), `scripts/README.md`.
- Backend: `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `Dockerfile`, `.dockerignore`; `app/main.py` app factory; `app/core/{config,enums,errors,logging}.py`; `app/db/session.py`; `app/api/v1/{health,router}.py`; `app/api/v1/health.py` liveness `GET /health` and readiness `GET /api/v1/health`; tests `test_health.py`, `test_errors.py`, `test_settings.py`.
- Frontend: Vite + React + TypeScript + Tailwind config with design tokens; ESLint/Vitest config; `Dockerfile`, `nginx.conf` (SPA fallback + `/api/` proxy + security headers); `src/api/client.ts` typed API client with error envelope; `PublicLayout`, `AppShell`, `HomePage` foundation landing page with live readiness readout, `NotFoundPage`; base UI kit `Button`, `Input`/`Textarea`, `Card`, `Badge`/`SimulatedBadge`, `Callout`, `DataTable`, `EmptyState`, `Modal`, `Stepper`; `App.test.tsx`.
- README: appended “Application platform (academic prototype)” section; original research/dataset content preserved.

### Verified
- Backend: `ruff check app tests` clean; `pytest` 16 passed.
- Frontend: `eslint` clean; `vitest` 6 passed; `tsc --noEmit && vite build` succeeded.
- Docker Compose: `docker compose up --build -d` — `db` healthy, `api` `/health` and `/api/v1/health` returned `ok` with `database: ok`, `storage: ok`; nginx frontend served on `:8080` and proxied `/api/v1/health`; missing API route returned `{"error":{"code":"NOT_FOUND",...}}` with `request_id`. Stack stopped with `docker compose down` after checks.

### Changed
- `docs/DEVELOPMENT_ROADMAP.md` (Phase 2 checked complete), `docs/DEVELOPMENT_STATUS.md`, `docs/PROJECT_MASTER_CONTEXT.md`, `docs/CHANGELOG.md`, `docs/README.md`.
- `docs/TECHNICAL_DECISIONS.md` ADR-016 updated from “app folders created in Phase 2” to actual layout (no `ai_service/`; AI modules live in `backend/app/ai/`).

### Not changed / notes
- No database models, migrations or seed yet (Phase 3). No scheme rates/rules added. `01_Scheme_Data/` untouched.
- GitHub Actions CI has not been observed running remotely yet; it runs on the next push. Local venv (`backend/.venv`) and `node_modules`/`dist` are git-ignored.

---

## [Phase 1] - 2026-12-27 — System design and architecture

### Added (`docs/design/`)
- `README.md` — design index and requirement-group mapping.
- `01-system-architecture.md` — modular monolith, final repo layout, dependency rules, Docker topology, request flows, background jobs, cross-cutting behaviour.
- `02-database-design.md` — controlled vocabularies, all tables/columns/constraints, migration order, invariants.
- `03-api-contract.md` — conventions, error envelope, complete `/api/v1` endpoint inventory, payload examples.
- `04-rules-engine-design.md` — evaluation context, derived facts, operators, `applies_when` DSL, aggregation, completeness evaluator, fixture format, seeding expectations.
- `05-workflow-routing-design.md` — lifecycle state machine, transitions/actions, provisional scheme chains, routing/scoping, correction loop, sanction/payment hook.
- `06-document-ai-pipeline-design.md` — storage/upload validation, job lifecycle, AI module interfaces, report schema, comparison fields, evaluation plan, integration seams.
- `07-synthetic-data-design.md` — generator architecture, scenario catalogue (fixes OQ-15 by design), augmentations, splits, ground-truth outputs, validator.
- `08-ui-ux-design.md` — route maps, proposed tokens, component inventory, wireframes, accessibility.
- `09-security-design.md` — threat model, auth flows, RBAC matrix, audit events, security test checklist.

### Changed
- `TECHNICAL_DECISIONS.md` — ADR-001/002/003/004/013/014/016/018 marked Accepted; added ADR-019 (PostgreSQL job queue), ADR-020 (AI never creates student corrections directly), ADR-021 (reference-only benefit components excluded from simulated totals).
- `OPEN_QUESTIONS.md` — OQ-17 resolved (stack locked; PostgreSQL + Docker available), OQ-21 resolved (option a: Top Class/NOS as research-pending catalogue entries), OQ-13 resolved by fixture format in design doc 04.
- `DEVELOPMENT_ROADMAP.md` — Phase 1 checked complete; Phase 2 marked next.
- `DEVELOPMENT_STATUS.md`, `PROJECT_MASTER_CONTEXT.md`, `docs/README.md` — updated status/next steps/index.
- Phase 0 docs committed and pushed to GitHub `main` (`2b04983`), mirrored to `ProjectFolder/docs/`.

### Not changed
- No existing research files modified; no application code written.
- Top Class and NOS remain without invented rules.

---

## [Phase 0] - 2026-12-27 — Knowledge ingestion complete

### Added (`docs/` in `SIH26239-Scholarship-Platform`, mirrored to `ProjectFolder/docs/`)
- `docs/README.md` — index and reading order.
- `docs/PROJECT_OVERVIEW.md` — consolidated project understanding, roles, workflow, AI role, synthetic data, architecture, missing material.
- `docs/REQUIREMENTS.md` — ID'd requirements across auth, public site, student portal, scheme config, rules engine, applications, documents, AI, officer workflow, admin, finance simulation, notifications/audit/reports, integrations, synthetic data, NFRs, evaluation.
- `docs/REFERENCE_ANALYSIS.md` — evidence log of all inspected sources (knowledge base, repo, staging copy, supported documents, two screen recordings, NFST synthetic pilot, UDISE+ files) and design implications.
- `docs/SCHEME_WORKFLOW_SUMMARY.md` — scheme-by-scheme official facts vs missing research, workflow model, routing rules, engine behaviours.
- `docs/OPEN_QUESTIONS.md` — OQ-01…OQ-25 with evidence, impact, interim handling and owner.
- `docs/DEVELOPMENT_STATUS.md` — phase dashboard and current state.
- `docs/PROJECT_MASTER_CONTEXT.md` — session-to-session memory and ground rules.
- `docs/DEVELOPMENT_ROADMAP.md` — 14 phase tasks and exit criteria.
- `docs/TECHNICAL_DECISIONS.md` — ADR-001…ADR-018.
- `docs/CHANGELOG.md` — this file.

### Decisions confirmed (27 Dec 2026)
- Stack locked (ADR-001/002/003 Accepted): React + TypeScript + Vite + Tailwind, FastAPI, PostgreSQL, SQLAlchemy + Alembic, Docker Compose; user confirmed PostgreSQL and Docker environments available.
- Top Class / NOS handling (OQ-21): option (a) — Phase 1 uses generic design; Top Class/NOS are catalogue entries marked `research_pending`, not open for applications until official rules are sourced. Priority build: Post-Matric + NFST (plus Pre-Matric already researched).
- Phase 0 docs committed and pushed to GitHub `main`.

### Findings recorded (no research files modified)
- GitHub clone holds 105 files, three researched schemes only (Pre-Matric, Post-Matric compact, NFST); Top Class and NOS research absent; common/AI/test folders and `DATA_DICTIONARY.xlsx` absent.
- `ProjectFolder/` staging copy is older/partial (36 files; empty folders; 0-byte Pre-Matric Mermaid flowchart).
- Post-Matric rules exist only as prose; institution registries in clone are header-only.
- NFST portal vs guideline discrepancies (PG 55%, DOB/age) confirmed in scheme profile.
- NFST synthetic pilot generator defect: “ineligible” cohort not encoded in data (all percentages ≥ 55%); dataset clean-PNG-only; not in repo.
- Reference recordings identified: CAP (seniors’ project, UI/UX only) and AP Jnanabhumi portal (status/checklist observation; contains real personal data — not copied).
- AP UDISE+ files contain `pseudocode` without school name/UDISE code; checked at header/row-count level only.

### Not changed
- No existing research files edited, moved or deleted.
- No application code, database or dataset added (Phase 0 scope).
- Nothing pushed to GitHub from this session (local clone files only; push requires user confirmation).

---

## [Pre-Phase 0] — Existing repository snapshot
- `6753e88` Add files via upload — repository as found: README + `01_Scheme_Data/01_Pre_Matric`, `02_Post_Matric`, `05_NFST`.
