# SIH26239 — Project Master Context (Session-to-Session Memory)

> **Read this first in every new session.** Updated at the end of Phase 3 (28 December 2026).
> This file is the project’s operating memory. It does not replace official guidelines; where it conflicts with `docs/REQUIREMENTS.md` or `docs/OPEN_QUESTIONS.md`, those newer files win.

---

## 1. Identity

| Item | Value |
|---|---|
| Problem statement | **SIH26239** — Ministry of Tribal Affairs, Smart India Hackathon |
| Project title | **AI-Enabled Scholarship and Fellowship Management System for Scheduled Tribes** |
| Team | Peddada Jasmika Satya Sri (Leader, 23VV1A0544), Kanda Kavya (23VV1A0520), Garlapati Satya Durga Prasad (23VV1A0515), Shaik Mohammed Thohid (23VV1A0555) |
| College / Guide | JNTU-GV College of Engineering Vizianagaram (A), Dept. of CSE — Guide: Dr. D. Rajya Lakshmi |
| Repository | `https://github.com/Jasmikapeddada/SIH26239-Scholarship-Platform` (branch `main`) |
| Working root | `D:\Final year project\Scholarship Project\` containing `SIH26239-Scholarship-Platform` (clone), `ProjectFolder` (older partial staging copy), `Supported Dcouments` |
| Knowledge base | `C:\Users\jasmi\Downloads\SIH26239_Complete_Project_Knowledge_Base.docx` (19 Dec 2026) |
| Synthetic pilot | `C:\Users\jasmi\Downloads\SIH26239_NFST_Synthetic_Pilot_100_Applicants\SIH26239_NFST_Synthetic_Pilot` |

---

## 2. Non-negotiable ground rules (from user + project material)

1. **Never invent** policy, rates, officers, institutions, integrations, credentials or metrics. Label statements: `[Official]` / `[Decision]` / `[Proposed]` / `[Pending verification]` / `[Observed]`.
2. **No real personal data**: only synthetic, watermarked fictional data. Never copy personal details or frames from reference recordings into repo or datasets. No real Aadhaar/bank/OTP/biometric values.
3. **AI is advisory only** — final approval, rejection, sanction with human officers. OCR/AI never proves certificate authenticity or forgery.
4. **Financial processing is simulated** — no real bank/PFMS/DBT/treasury calls. Application status and payment status are separate.
5. **Prototype positioning** — not an official government portal; clear disclaimers; own visual identity (do not copy CAP, NSP, Jnanabhumi or government emblems).
6. **Five schemes in scope**: Pre-Matric, Post-Matric, Top Class, NFST, NOS. **Priority for deeper implementation**: Post-Matric, Top Class, NFST. Top Class and NOS research is **missing** and must not be fabricated.
7. **Preserve existing research files**; no deleting/renaming/reorganising without reason or user confirmation.
8. **Workflow:** add/edit work in local `ProjectFolder` first, push to GitHub only when verified. *(After Phase 0 the GitHub clone is ahead of `ProjectFolder`; before editing in `ProjectFolder`, sync it from GitHub so newer NFST content is not lost. Any file pushed to GitHub must also be kept in sync on disk. `docs/` was written in the clone and mirrored to `ProjectFolder/docs/`.)*
9. **Stop and ask** a focused question when an unresolved policy decision, missing essential input, destructive repo change, credential requirement, or genuine blocker could materially affect correctness.
10. **No fake data in finished features**; every feature connected end-to-end (UI ↔ API ↔ DB) before being called done.
11. **Status honesty:** never mark a phase complete without its acceptance criteria met; never claim functionality not implemented.

---

## 3. Key decisions already fixed

| Decision | Value |
|---|---|
| Architecture style | Modular monolith: React+TS+Vite+Tailwind SPA + FastAPI REST `/api/v1/` + PostgreSQL (SQLAlchemy 2 + Alembic) + local file storage behind interface + async AI worker |
| AI pipeline | OpenCV preprocessing → TF-IDF + Linear SVM baseline classifier (vs Naive Bayes etc.) → PaddleOCR primary (Tesseract/EasyOCR benchmarked) → regex/label parsing + optional spaCy NER → Levenshtein/Jaro-Winkler cross-document matching → rule engine → explainable report |
| Rules engine | Deterministic, data-driven, versioned per scheme + academic year; outcomes PASS / FAIL / MISSING_INFORMATION / MANUAL_REVIEW / NOT_APPLICABLE; missing info never auto-fails |
| Auth (implemented Phase 3, ADR-014/ADR-022) | Argon2id passwords; HS256 access JWT 20 min held in frontend memory only; rotating opaque refresh token SHA-256 hashed in DB, 7-day cookie `refresh_token` (`HttpOnly; SameSite=Strict; Path=/api/v1/auth`); reuse revokes family; CSRF header `X-Requested-With: fetch` on refresh/logout; `token_version` bumps on password change/reset; forgot-password returns 202 with `dev_token` only in `ENV=development`; in-memory sliding-window rate limits; generic login errors. RBAC enforced on backend; assignment scoping helpers arrive with domain resources (Phase 5+) |
| Seed accounts (synthetic, `@example.test`) | Admin from `SEED_ADMIN_EMAIL`/`SEED_ADMIN_PASSWORD`; demo officers `institution.officer@`, `district.officer@`, `state.officer@`, `ministry.officer@`, `committee.member@example.test` and student `student@example.test` use `SEED_DEMO_PASSWORD`; `python -m app.seed` is idempotent. Local dev passwords are chosen per machine via env and are not committed; use `Synthetic-…` fictional values |
| Synthetic data | Deterministic seeded generator, applicant-level splits before augmentation, watermarked `SYNTHETIC — NOT VALID`, documents stored with ground truth |
| Integrations | Interfaces + mock/manual adapters only (`DocumentProvider`, `PaymentProvider`, etc.); default disabled |
| Known repo rule counts | Pre-Matric 16 + 10 renewal; NFST 16 + 10 renewal; Post-Matric prose only (10 + 9) — needs normalisation |
| Scheme IDs | `MOTA_PRE_MATRIC_ST`, `MOTA_POST_MATRIC_ST`, `MOTA_NFST_ST` |

---

## 4. Current state (end of Phase 3, 28 Dec 2026)

- **Done:** Phase 0 docs in `docs/`; Phase 1 design set in `docs/design/` (10 files); Phase 2 development foundation; **Phase 3 database and authentication** — SQLAlchemy models (19 tables: users/roles/permissions/join tables, refresh & reset tokens, student/officer profiles, States/UTs, institutions, integration adapters, schemes, scheme_versions, audit_logs), Alembic `0001_foundation` (PostgreSQL `citext` emails), idempotent seed (`python -m app.seed` with 36 States/UTs, 7 roles, 29 permissions, 5 scheme catalogue entries, 4 disabled integration adapters, admin from env, synthetic demo institution, 5 fictional officers, 1 student), auth API under `/api/v1/auth` (register, login, refresh, logout, forgot/reset/change password, me), Argon2id + JWT/refresh rotation/reuse detection, RBAC permission registry, rate limiter, audit logging; frontend `AuthProvider` + memory access token + transparent refresh, login role picker, student/officer login, register, forgot/reset/change password, forbidden page, route guards, student/officer/admin portal shells, topbar sign-out.
- **Verified (28 Dec 2026):** backend `ruff check app tests alembic` clean, `pytest -q` **46 passed**; frontend `npm run lint` clean, `npm run test` **27 passed** (3 files), `npm run build` succeeded; migration upgrade/downgrade/check on SQLite and PostgreSQL 16; Docker Compose (`db`+`api`+`frontend`) healthy with auto-migration on api start, seed idempotent, full auth/CSRF/refresh-reuse/register/reset/rate-limit/RBAC smoke test passed via nginx proxy and direct API; audit rows recorded; stack stopped with `docker compose down`; GitHub Actions CI for `4b71e4c` passed (`backend` + `frontend`).
- **Not done:** scheme rules/benefits/document requirements/workflow configs and rules-engine package (Phase 4), application/draft APIs and student wizard (Phase 5), documents/storage (Phase 6), synthetic generator fix (Phase 7), AI pipeline (Phase 8), officer workflow/routing/correction loop (Phase 9), simulated finance (Phase 10), public pages polish/E2E tests, email delivery for password reset (OQ-26).
- **Top risks:** OQ-03 Top Class official research missing (priority scheme, research pending); OQ-04 NOS research missing; OQ-05 NFST PG%/age conflict; OQ-12 Post-Matric prose rules need normalisation before Phase 4 seeding; OQ-08 AP officer designations; OQ-15 NFST pilot “ineligible” cohort defect (fix designed, implemented Phase 7); OQ-18 OCR engine availability (Phase 8 spike); OQ-26 password-reset delivery outside development.
- **Next phase:** Phase 4 — scholarship scheme management (see `docs/DEVELOPMENT_ROADMAP.md` and `docs/DEVELOPMENT_STATUS.md` §5).

## 4a. Key design outputs to follow (Phase 1)

- Repo layout: `backend/` (`app/{core,db,models,schemas,api,services,engines,ai,workers,seed}`, `alembic/`, `tests/`), `frontend/` (`src/{app,api,features,components,lib,styles}`), `scripts/` (+ `synthetic/`), root `docker-compose.yml`, `.env.example`, `.gitignore`, README update; `01_Scheme_Data/` untouched.
- API base `/api/v1`; error envelope `{error:{code,message,details,request_id}}`; pagination `{items,total,page,page_size,pages}`.
- Auth: in-memory access JWT (20 min) + httpOnly rotating refresh cookie (7 days, hashed in DB, path `/api/v1/auth`).
- DB: UUID PKs, `VARCHAR + CHECK` enums, versioned scheme config (`scheme_versions` active per scheme+academic_year), `applications` coarse status + `current_stage_key` + `ai_status`, separate `sanctions`/`payment_transactions`.
- Rules engine in `app/engines/rules/`: data rules (`scheme_rules`), operator registry, `applies_when` JSON DSL, derived facts registry, outcome precedence FAIL > MANUAL_REVIEW > MISSING_INFORMATION > ELIGIBLE; canonical fixture format (OQ-13 resolved).
- AI pipeline in `app/ai/`: OpenCV preprocess → classifier → OCR → extraction → matching → report; advisory only; report persisted with findings; worker uses PG `FOR UPDATE SKIP LOCKED` queue.
- Synthetic generator in `scripts/synthetic/`: scenarios encode defects in data; `expected_outcomes.json` computed with the rules engine; validator must reject “ineligible” applicants with no failing rule.
- UI: original cream/paper + ink/navy + indigo/forest identity, sidebar+topbar portals, role-card login, three-pane officer workspace, separate status chips, mandatory disclaimers everywhere.

## 5. Working conventions (Phase 2+)

- Repository layout (implemented Phase 2, extended Phase 3): `backend/` (FastAPI app in `app/`, `alembic.ini` + `alembic/` with `versions/0001_foundation.py`, `tests/`, `requirements*.txt`, `pyproject.toml` (ruff line length 120, excludes `alembic/versions`), `Dockerfile`), `frontend/` (Vite React app: `src/{app,api,components,features,lib,pages,test}`, `Dockerfile`, `nginx.conf`), `scripts/` (+ `synthetic/` later), `docs/` + `docs/design/`, root `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`, `01_Scheme_Data/` (research preserved), `data/` (git-ignored runtime/generated outputs).
- Local verification commands: backend `.\.venv\Scripts\python.exe -m ruff check app tests alembic` and `.\.venv\Scripts\python.exe -m pytest -q` from `backend/` (46 tests); frontend `npm run lint`, `npm run test` (27 tests), `npm run build` from `frontend/`; Compose `docker compose up --build -d` then `docker compose exec api python -m app.seed` (with `SEED_*` passwords set in `.env` or `-e`) and `docker compose down` afterwards. Docker Desktop must be running; image builds need several GB free on C:.
- Migrations: SQLAlchemy models in `app/models/` with constraint naming convention (`app/db/base.py`); generate/revise Alembic scripts, verify `upgrade head`, `alembic check`, `downgrade -1`, `upgrade head` on PostgreSQL 16 (Docker) and via `tests/test_migrations.py` on SQLite. `alembic.ini` needs `path_separator = os`. State codes are 5-char `IN-XX`.
- Test/demo data conventions: use only fictional `@example.test` emails (custom `EmailAddress` accepts `.test`/`.example`, rejects `.invalid`); synthetic passwords start with `Synthetic-`; synthetic student codes start `SIM-STU-`; institution codes `SYNTH-…`; never real names/Aadhaar/bank/OTP. Backend tests use SQLite `StaticPool` and `rate_limit_enabled=False`; request the `db` fixture when asserting DB state or ordering. Frontend tests mock `fetch` (`src/test/mockApi.ts`) and use prefix regex for labels containing required `*` (e.g. `/^email/i`).
- Branching: small focused changes on `main` or short-lived branches; commit messages like `phase-4: scheme config and rules engine`; never commit `.env`, `.venv/`, `node_modules/`, `dist/`, datasets with real data, model binaries or large artefacts.
- Tests: pytest (backend), Vitest + RTL (frontend), Playwright (E2E); every requirement ID in `docs/REQUIREMENTS.md` traceable to a test.
- Docs: update `DEVELOPMENT_STATUS.md` and `CHANGELOG.md` at end of every session; record decisions in `TECHNICAL_DECISIONS.md`; update `OPEN_QUESTIONS.md` when an item is resolved; mirror `docs/` → `ProjectFolder/docs/` after changes.

---

## 6. Quick file map

| Need | Go to |
|---|---|
| What the project is | `docs/PROJECT_OVERVIEW.md` |
| Requirement IDs and priorities | `docs/REQUIREMENTS.md` |
| Evidence of what was inspected | `docs/REFERENCE_ANALYSIS.md` |
| Scheme rules, rates, workflow, gaps | `docs/SCHEME_WORKFLOW_SUMMARY.md` |
| Unresolved policy/data/environment questions | `docs/OPEN_QUESTIONS.md` |
| Roadmap phases, tasks, exit criteria | `docs/DEVELOPMENT_ROADMAP.md` |
| Decision log | `docs/TECHNICAL_DECISIONS.md` |
| Current status snapshot | `docs/DEVELOPMENT_STATUS.md` |
| Change history | `docs/CHANGELOG.md` |
| Research data (source of truth for seeds) | `01_Scheme_Data/01_Pre_Matric`, `02_Post_Matric`, `05_NFST` |
