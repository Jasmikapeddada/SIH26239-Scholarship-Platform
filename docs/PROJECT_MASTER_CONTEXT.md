# SIH26239 — Project Master Context (Session-to-Session Memory)

> **Read this first in every new session**, then `docs/CLAUDE_TAKEOVER_AUDIT.md`. Updated 29 December 2026.
>
> **Current owner rules (29 Dec 2026), which override anything below:**
> 1. Work only in the local project folder. Do not push to or change GitHub without the owner's explicit approval.
> 2. Finish one phase, report it, and wait for the owner's go-ahead before the next.
> 3. Phase 7 is done; the synthetic documents follow the owner's samples (ADR-027). Phase 8 waits until the team has tested the algorithms and the owner sends the choice.
> 4. Phases 4 and 5 are complete for Pre-Matric, Post-Matric and NFST. Top Class and NOS are **on hold** until the team supplies their data; do not research or configure them.
> 5. Rule counts and test counts below are from 28 December. Current ones are in `docs/CHANGELOG.md`; the sign-in and address rules are updated by ADR-024.
>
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
| Rules engine (implemented Phase 4, ADR-023) | Pure-Python package `backend/app/engines/rules/` (`facts`, `operators`, `conditions`, `derived`, `aggregate`, `engine`, `hashing`); deterministic, data-driven, versioned per scheme + academic year; rule outcomes PASS / FAIL / MISSING_INFORMATION / MANUAL_REVIEW / NOT_APPLICABLE; overall `ELIGIBLE`/`NOT_ELIGIBLE`/`MANUAL_REVIEW_REQUIRED`/`INCOMPLETE_INFORMATION` (FAIL > MANUAL_REVIEW > MISSING_INFORMATION); missing info never auto-fails; research-domain operators incl. `equals_sum_of`, `equals_field`, `valid_for_class_IX_and_X`, `valid_for_class_X`, `verified`, `verified_or_not_yet_processed`; derived facts include guardian-aware family income, orphan-under-guardian, age on 1 August, `bank_ready`, `remaining_course_tenure_years`, tribe listing (never inferred, OQ-10). Benefits engine (`app/engines/benefits.py`): simulated totals include only additive fixed kinds; `reference_only`/`percent_tier`/`fee_cap_reference` shown but excluded (ADR-021). Document completeness (`app/engines/documents/completeness.py`): blocking only missing/invalid on mandatory or condition-true conditional slots; unreadable/wrong-type/manual-review → non-blocking `needs_attention`; never auto-rejects. Institution eligibility (`app/engines/institutions/eligibility.py`): 6 Post-Matric / 5 NFST checks; missing registry → `pending` |
| Scheme configuration (implemented Phase 4, ADR-023) | Alembic `0002_scheme_config`: tables `scheme_rules` (rule sets `eligibility`/`renewal`), `form_fields`, `document_requirements`, `benefit_components`, `workflow_definitions`, `workflow_stages`, `workflow_transitions`; `scheme_versions` gains `guideline_url`, `source_notes`, `created_by`, `activated_at`, `retired_at`; partial unique index = one active version per scheme+academic year; unique `(scheme_id, academic_year, version_label)`. `RuleSeverity` adds `exception`; `RuleOutcome`/`RuleFailureResult` add `not_applicable`. Version lifecycle `draft → active → retired`; all child rows editable only while parent is `draft` (409 `INVALID_STATE` otherwise; DELETE deactivates; PATCH `is_active:true` reactivates); active/retired immutable; clone-to-draft supported; activation validates via shared seed validators, retires previous active same scheme+year, audited. Seeded bundles in `app/seed/configs/` (generated by `backend/scripts/build_scheme_configs.py` from `01_Scheme_Data/` without modifying it): Pre-Matric 2025-26 (26 rules / 9 docs / 6 benefits / 21 fields / 5 stages / 12 transitions; guideline 2022-10-17), Post-Matric 2025-26 (19 / 9 / 13 / 24 / 5 / 12; guideline 2023-03-15, effective 2022-04-01, rules `PMT001`–`PMT010` + `PMTR001`–`PMTR009` normalised per OQ-12), NFST 2026-27 (26 / 19 / 8 / 26 / 5 / 12; guideline date `null`, effective 2026-04-01). Top Class/NOS remain `research_pending` with no config. Public/student projections are sanitised summaries; `research_pending`/inactive detail returns only `{code, name, status, catalogue_note}` and config/checklist return 409 `SCHEME_NOT_OPEN` |
| Auth (implemented Phase 3, ADR-014/ADR-022) | Argon2id passwords; HS256 access JWT 20 min held in frontend memory only; rotating opaque refresh token SHA-256 hashed in DB, 7-day cookie `refresh_token` (`HttpOnly; SameSite=Strict; Path=/api/v1/auth`); reuse revokes family; CSRF header `X-Requested-With: fetch` on refresh/logout; `token_version` bumps on password change/reset; forgot-password returns 202 with `dev_token` only in `ENV=development`; in-memory sliding-window rate limits; generic login errors. RBAC enforced on backend; assignment scoping helpers arrive with domain resources (Phase 5+) |
| Seed accounts (synthetic, `@example.test`) | Admin from `SEED_ADMIN_EMAIL`/`SEED_ADMIN_PASSWORD`; demo officers `institution.officer@`, `district.officer@`, `state.officer@`, `ministry.officer@`, `committee.member@example.test` and student `student@example.test` use `SEED_DEMO_PASSWORD`; `python -m app.seed` is idempotent. In development, blank values mean the published demo passwords (ADR-029), and the API container seeds by itself |
| Synthetic data | Deterministic seeded generator, applicant-level splits before augmentation, watermarked `SYNTHETIC — NOT VALID`, documents stored with ground truth |
| Integrations | Interfaces + mock/manual adapters only (`DocumentProvider`, `PaymentProvider`, etc.); default disabled |
| Known repo rule counts | Pre-Matric 16 eligibility + 10 renewal (PM001–PM016, PMR001–PMR010); NFST 16 + 10 (NF001–NF016, NFR001–NFR010); Post-Matric prose 10 + 9 normalised in Phase 4 as `PMT001`–`PMT010` / `PMTR001`–`PMTR009` with guideline references and OQ-12 notes (team verification still pending). Seeded active versions cover 3 schemes; Top Class/NOS research still absent |
| Scheme IDs | `MOTA_PRE_MATRIC_ST`, `MOTA_POST_MATRIC_ST`, `MOTA_NFST_ST` (catalogue also has `MOTA_TOP_CLASS_ST`, `MOTA_NOS_ST` as `research_pending`) |

---

## 4. State at the end of Phase 4 (history; the current position is `DEVELOPMENT_STATUS.md` section 0)

- **Done:** Phase 0 docs in `docs/`; Phase 1 design set in `docs/design/` (10 files); Phase 2 development foundation; Phase 3 database and authentication (19-table foundation migration `0001_foundation`, idempotent seed, auth API `/api/v1/auth/*`, RBAC/rate limiter/audit, auth frontend + guards + portal shells); **Phase 4 scholarship scheme management** — migration `0002_scheme_config` (7 new tables: rules, form fields, document requirements, benefit components, workflow definitions/stages/transitions), rules/benefits/documents/institution-eligibility engines, shared config validators and versioned seed bundles for Pre-Matric 2025-26, Post-Matric 2025-26 and NFST 2026-27, public catalogue/detail/meta, student config + document checklist, admin scheme catalogue + versioned configuration APIs (clone, draft-only CRUD, workflow replace, activation validation + auto-retire, retirement, audit), public `/schemes` + `/schemes/:code`, student `/student/schemes` + `/student/schemes/:code`, admin `/admin/schemes`, `/admin/schemes/:id`, `/admin/schemes/:id/versions/:versionId` (tabs Details/Rules/Form fields/Documents/Benefits/Workflow with JSON edit modals and validation error display), updated home page/nav.
- **Verified (28 Dec 2026):** backend `ruff check app tests alembic scripts` clean, `pytest -q` **184 passed** (including 123 engine tests + 15 scheme API tests); frontend `npm run lint` clean, `npm run test` **43 passed** (4 files), `npm run build` succeeded; Alembic upgrade/`check`/downgrade/upgrade verified on SQLite (tests) and PostgreSQL 16 (Docker); Docker Compose smoke and GitHub Actions CI for the Phase 4 commit recorded in `docs/CHANGELOG.md`.
- **Not done:** eligibility pre-check endpoint, application/draft APIs and student wizard (Phase 5), documents/storage (Phase 6), synthetic generator fix (Phase 7), AI pipeline (Phase 8), officer workflow/routing/correction loop (Phase 9), simulated finance (Phase 10), public pages polish/E2E tests (Phase 11/12), email delivery for password reset (OQ-26). Top Class and NOS remain `research_pending` (not open for applications).
- **Top risks:** OQ-03 Top Class official research missing (priority scheme, catalogued but not open); OQ-04 NOS research missing; OQ-05 NFST portal-vs-guideline conflict (NF003 stays conditional/manual review); OQ-01/OQ-02 guideline currency for 2026-27; OQ-12 Post-Matric normalised rules still need team verification; OQ-10 institution/course/empanelment registries synthetic only; OQ-08 AP officer designations; OQ-15 NFST pilot “ineligible” cohort defect (fix designed, implemented Phase 7); OQ-18 OCR engine availability (Phase 8 spike); OQ-26 password-reset delivery outside development.
- **Next phase:** Phase 5 — application management (see `docs/DEVELOPMENT_ROADMAP.md` and `docs/DEVELOPMENT_STATUS.md` §5).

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

- Repository layout (implemented Phase 2, extended Phases 3–4): `backend/` (FastAPI app in `app/` with `core`, `db`, `models`, `schemas`, `api/v1`, `services`, `engines/{rules,documents,institutions}`, `seed/configs`, `alembic/versions/{0001_foundation,0002_scheme_config}.py`, `scripts/build_scheme_configs.py`, `tests/` incl. `tests/engines/`, `requirements*.txt`, `pyproject.toml` (ruff line length 120, excludes `alembic/versions`), `Dockerfile`), `frontend/` (Vite React app: `src/{app,api,components,features,lib,pages,test}`, `Dockerfile`, `nginx.conf`), `scripts/` (+ `synthetic/` later), `docs/` + `docs/design/`, root `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`, `01_Scheme_Data/` (research preserved), `data/` (git-ignored runtime/generated outputs).
- Local verification commands: backend `.\.venv\Scripts\python.exe -m ruff check app tests alembic scripts` and `.\.venv\Scripts\python.exe -m pytest -q` from `backend/` (184 tests); frontend `npm run lint`, `npm run test` (43 tests, 4 files), `npm run build` from `frontend/`; Compose `docker compose up --build -d` then `docker compose exec api python -m app.seed` (with `SEED_*` passwords set in `.env` or `-e`) and `docker compose down` afterwards. Docker Desktop must be running; image builds need several GB free on C:.
- Migrations: SQLAlchemy models in `app/models/` with constraint naming convention (`app/db/base.py`); generate/revise Alembic scripts, verify `upgrade head`, `alembic check`, `downgrade -1`, `upgrade head` on PostgreSQL 16 (Docker) and via `tests/test_migrations.py` on SQLite. `alembic.ini` needs `path_separator = os`. State codes are 5-char `IN-XX`. `0002_scheme_config` rebuilds `scheme_versions` in a SQLite-compatible way and adds a partial unique index (`uq_scheme_versions_one_active`) valid on PostgreSQL.
- Scheme configuration conventions (Phase 4, ADR-023): config JSON bundles in `app/seed/configs/` (keys `scheme_code`, `academic_year`, `version_label`, `guideline_title/date/url`, `source_notes`, `effective_from/to`, `rules`, `form_fields` (nested by application type), `document_requirements`, `benefit_components`, `workflow`); regenerate with `backend/scripts/build_scheme_configs.py` only from research files; never invent guideline dates/rates/sections — use `[Pending verification]`/notes, `manual_review` outcomes or reference-only benefits where research is unresolved. Shared validators live in `app/seed/scheme_config.py` and are reused by admin APIs. Config rows are draft-only; `DELETE` deactivates and `PATCH {is_active:true}` reactivates; create payloads must not include server-managed keys. Admin UI edits draft rules/fields/doc rows/benefits/workflow through `JsonEditModal` using `templates.ts` and `editable*` helpers; server errors show `field: issue` details inline.
- Test/demo data conventions: use only fictional `@example.test` emails (custom `EmailAddress` accepts `.test`/`.example`, rejects `.invalid`); synthetic passwords start with `Synthetic-`; synthetic student codes start `SIM-STU-`; institution codes `SYNTH-…`; never real names/Aadhaar/bank/OTP. Backend tests use SQLite `StaticPool` and `rate_limit_enabled=False`; request the `db` fixture when asserting DB state, seed data or ordering. Frontend tests mock `fetch` (`src/test/mockApi.ts`, fixtures in `src/test/{authFixtures,schemeFixtures}.ts`) and use prefix regex for labels containing required `*` (e.g. `/^email/i`); mock handlers match request `path` including query strings (e.g. `/admin/schemes?page=1&page_size=100`). `Modal` keeps `onClose` in a ref so parent re-renders (e.g. typing in fields) do not re-run the focus effect.
- Rules-engine conventions: `evaluate_rule_set(rule_set, rules, context, *, scheme_version_id=None, evaluated_at=None)` → `RuleSetResult`; `calculate_benefits(components, context, *, scheme_version_id=None)` → `BenefitCalculation` (`simulation_only=True`); `evaluate_document_completeness(requirements, application_type, documents, *, context=None)` → `DocumentCompletenessResult`. Rule fixtures in `tests/engines/research_adapter.py` are test-only adapters over the research files; keep them faithful to research expectations and document legacy-vs-canonical differences in test comments.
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
