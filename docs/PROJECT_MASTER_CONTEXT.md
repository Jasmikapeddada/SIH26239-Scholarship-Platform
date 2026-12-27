# SIH26239 — Project Master Context (Session-to-Session Memory)

> **Read this first in every new session.** Updated at the end of Phase 0 (27 December 2026).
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
| Auth | JWT-based (proposed detail); RBAC enforced on backend; officer access limited by active scheme-scoped assignments |
| Synthetic data | Deterministic seeded generator, applicant-level splits before augmentation, watermarked `SYNTHETIC — NOT VALID`, documents stored with ground truth |
| Integrations | Interfaces + mock/manual adapters only (`DocumentProvider`, `PaymentProvider`, etc.); default disabled |
| Known repo rule counts | Pre-Matric 16 + 10 renewal; NFST 16 + 10 renewal; Post-Matric prose only (10 + 9) — needs normalisation |
| Scheme IDs | `MOTA_PRE_MATRIC_ST`, `MOTA_POST_MATRIC_ST`, `MOTA_NFST_ST` |

---

## 4. Current state (end of Phase 2, 27 Dec 2026)

- **Done:** Phase 0 docs in `docs/`; Phase 1 design set in `docs/design/` (10 files); **Phase 2 development foundation** — `backend/` FastAPI scaffold (app factory, settings, logging, error envelope, CORS, security headers, security headers, `/health` and `/api/v1/health`), `frontend/` Vite+React+TS+Tailwind scaffold (tokens, public layout, app shell, base UI kit, typed API client, honest foundation home page), `scripts/README.md`, root `.gitignore`/`.editorconfig`/`.env.example`/`docker-compose.yml` (`db`+`api`+`frontend`), `.github/workflows/ci.yml`, README platform section appended (original content preserved).
- **Verified:** backend ruff clean + 16 pytest passed; frontend eslint clean + 6 vitest passed + `tsc --noEmit && vite build`; `docker compose up --build -d` succeeded with `db` healthy, API `/health` and `/api/v1/health` `ok` (database + storage), nginx frontend on :8080 serving the SPA and proxying `/api/v1/health`, error envelope confirmed for a missing API route. Docker daemon (Docker Desktop) had to be started; Compose was brought down after verification. GitHub CI run not yet observed (will run on push).
- **Not done:** database models/migrations/seed, auth endpoints/pages, scheme data, synthetic generator, AI models, workflow, payments UI, E2E tests.
- **Top risks:** OQ-03 Top Class official research missing (priority scheme, research pending); OQ-05 NFST PG%/age conflict; OQ-12 Post-Matric rules need normalisation to machine rules before Phase 4 seeding; OQ-08 AP officer designations; OQ-15 NFST pilot “ineligible” cohort defect (fix designed in `docs/design/07-synthetic-data-design.md`, implemented in Phase 7); OQ-18 OCR engine availability (Phase 8 spike).
- **Next phase:** Phase 3 — database and authentication (see `docs/DEVELOPMENT_ROADMAP.md`).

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

- Repository layout (implemented in Phase 2): `backend/` (FastAPI app in `app/`, `alembic/` from Phase 3, `tests/`, `requirements*.txt`, `pyproject.toml`, `Dockerfile`), `frontend/` (Vite React app: `src/{app,api,components,features,lib,pages,test}`, `Dockerfile`, `nginx.conf`), `scripts/` (+ `synthetic/` later), `docs/` + `docs/design/`, root `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`, `01_Scheme_Data/` (research preserved), `data/` (git-ignored runtime/generated outputs).
- Local verification commands: backend `.\.venv\Scripts\python.exe -m ruff check app tests` and `-m pytest -q` from `backend/`; frontend `npm run lint`, `npm run test`, `npm run build` from `frontend/`; Compose `docker compose up --build -d` (Docker Desktop must be running) and `docker compose down` afterwards.
- Branching: small focused changes on `main` or short-lived branches; commit messages like `phase-3: db schema and auth foundation`; never commit `.env`, `.venv/`, `node_modules/`, `dist/`, datasets with real data, model binaries or large artefacts.
- Tests: pytest (backend), Vitest + RTL (frontend), Playwright (E2E); every requirement ID in `docs/REQUIREMENTS.md` traceable to a test.
- Docs: update `DEVELOPMENT_STATUS.md` and `CHANGELOG.md` at end of every session; record decisions in `TECHNICAL_DECISIONS.md`; update `OPEN_QUESTIONS.md` when an item is resolved.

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
