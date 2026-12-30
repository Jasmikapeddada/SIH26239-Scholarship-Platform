# SIH26239 – AI-Powered Scholarship Document Intelligence and Fellowship Management System

A collaborative dataset and documentation repository for the SIH26239 project under the Ministry of Tribal Affairs (MoTA).

## Project purpose

This repository organizes scheme-specific information, eligibility rules, document requirements, application workflows, financial benefits, and synthetic test cases to support development and evaluation of an AI-assisted scholarship document intelligence system.

AI outputs are advisory. Final application decisions remain with authorized human officers.

## Repository structure

```text
SIH26239-Scholarship-Platform/
├── 01_Scheme_Data/
│   ├── 01_Pre_Matric/
│   ├── 02_Post_Matric/
│   ├── 03_Top_Class/
│   ├── 04_National_Fellowship_ST/
│   └── 05_Other_Assigned_Scheme/
├── 02_Common_Data/
├── 03_AI_Dataset/
├── 04_Rules_Engine/
├── 05_Test_Data/
├── README.md
└── DATA_DICTIONARY.xlsx
```

Each scheme folder is intended to contain:

1. `01_Official_Documents/`
2. `02_Extracted_Data/`
3. `03_Eligibility_and_Rules/`
4. `04_Document_Requirements/`
5. `05_Application_Workflow/`
6. `06_Financial_Benefits/`
7. `07_Test_Cases/`

## Collaboration workflow

- Work only in your assigned scheme or module folder.
- Create a separate branch for substantial changes.
- Use clear commit messages.
- Open a Pull Request to propose changes to `main`.
- Include source references and the applicable academic year/guideline version when adding scheme rules.
- Pull the latest changes before editing to reduce conflicts.

## Data and privacy rules

**Never commit real student personal data.** Do not upload real Aadhaar numbers or scans, certificates containing personal information, bank details, phone numbers, addresses, passwords, API keys, or other sensitive information.

Use synthetic student records and dummy documents for development and testing. Check PDFs, spreadsheets, images, and metadata for personal information before committing.

## Source and versioning policy

- Prefer official MoTA, State Government, NSP, and other competent government sources.
- Record the source URL, document title/date, relevant page or section, and applicable academic year.
- Keep Central scheme rules separate from State-specific implementation rules.
- Do not treat an old guideline as current without verifying continuation or amendments.
- Clearly label assumptions and prototype-only thresholds.

## Prototype limitations

- No real scholarship sanction or money transfer is performed by this project.
- No live PFMS, treasury, bank, NSP, or government officer integration is implied unless separately implemented and authorized.
- OCR and AI checks do not authenticate the genuineness of government-issued certificates.
- Human officer verification is required for final decisions.

## Project identifier

SIH26239 – Ministry of Tribal Affairs (MoTA)

---

## Application platform (academic prototype)

> **Prototype only.** This is not a Government of India portal. Use synthetic/fictional data only. AI findings are advisory and authorised human officers make every decision. Payments are simulated; no real scholarship sanction or money transfer occurs.

The sections above describe the original research/dataset repository. The application is being built incrementally under `backend/` and `frontend/` following `docs/DEVELOPMENT_ROADMAP.md`; the existing `01_Scheme_Data/` research is kept untouched.

### Current status — Phase 6: documents (three schemes)

| Path | Purpose |
|---|---|
| `backend/` | FastAPI + SQLAlchemy 2 + Alembic API (`/api/v1`). Accounts and roles, audit log, versioned scheme configuration, student applications and documents, and the rules, benefit, document and institution engines. |
| `frontend/` | React + TypeScript + Vite + Tailwind SPA. Sign-in pages, public scheme pages, the student portal (profile, eligibility check, applications, documents, notifications), and the administrator's scheme configuration workspace. |
| `scripts/synthetic/` | Creates and checks the 500 synthetic documents, the synthetic signatures, tampered documents and name pairs in `05_Test_Data/synthetic_documents/` (not in Git). |
| `sample_documents/` | Placeholder files for trying uploads. Not real documents. |
| `docs/` | Phase 0 knowledge baseline, Phase 1 design set (`docs/design/`), current status and decisions. |
| `docker-compose.yml` | `db` (PostgreSQL 16), `api` (runs migrations on start) and `frontend` (nginx) services. |

Pre-Matric, Post-Matric and NFST are configured. Top Class and NOS are listed but closed until their official rules are supplied. AI review, officer workflow and simulated finance arrive in later phases (see `docs/DEVELOPMENT_ROADMAP.md`).

### Run locally (without Docker)

Prerequisites: Python 3.11+, Node 20+, and a reachable PostgreSQL 16 database (or use Docker Compose below).

```powershell
# Backend (terminal 1)
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed          # demo accounts, see below
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

```powershell
# Frontend (terminal 2)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Vite dev server proxies `/api` and `/health` to `http://localhost:8000`.

- Liveness: http://localhost:8000/health
- Readiness (database + storage): http://localhost:8000/api/v1/health
- OpenAPI docs (development only): http://localhost:8000/docs
- Auth pages: `/login` (role choice), `/login/student`, `/login/officer`, `/register`, `/forgot-password`, `/reset-password`, `/change-password`; portals `/student`, `/officer`, `/admin`
- Demo accounts: see below.

### Demo accounts (development only)

| Role | Email | Password | Page |
|---|---|---|---|
| Student | `student@example.test` | `Team14@MoTA2` | Student sign in |
| Officer | `state.officer@example.test` | `Team14@MoTA2` | Officer sign in |
| Admin | `admin@example.test` | `Team14@MoTA1` | Officer sign in |

`institution.officer@`, `district.officer@`, `ministry.officer@` and `committee.member@example.test` have the officer password too. All are fictional, and so are the institutions created with them.

- **These passwords are public.** Never use them for a real account. Docker opens the website to your own PC only; change that with `FRONTEND_BIND` in `.env`, but then others on the network can sign in too.
- To use your own passwords, set `SEED_ADMIN_PASSWORD` and `SEED_DEMO_PASSWORD` in `.env` before the first start. An existing account always keeps its password.
- With `ENV=production` no demo account is created, and the API refuses to start while an `@example.test` account still has one of these passwords.

### Run with Docker Compose

Prerequisites: Docker Engine/Desktop with Compose v2 running.

```powershell
docker compose up --build -d
```

- Frontend (nginx): http://localhost:8080
- API: http://localhost:8000/health and http://localhost:8000/api/v1/health
- PostgreSQL 16: `localhost:5432`
- A `.env` file is optional. Copy `.env.example` to `.env` to change ports or passwords.
- The `api` container applies migrations and adds missing reference data and demo accounts before the API starts.

After updating the code, run `docker compose up --build -d` again. Without Docker, run `alembic upgrade head` and `python -m app.seed`. The seed is safe to repeat.

Stop with `docker compose down` (add `-v` to remove local database/storage volumes).

### Tests and lint

```powershell
cd backend
.\.venv\Scripts\python.exe -m ruff check app tests alembic scripts
.\.venv\Scripts\python.exe -m pytest -q

cd ..\frontend
npm run lint
npm run test
npm run build
```

CI (`.github/workflows/ci.yml`) runs the same checks on push/PR to `main`.

### Configuration

Copy `.env.example` to `.env` and edit values. Never commit `.env`. Production (`ENV=production`) refuses to start with a sample, trivial or short `JWT_SECRET` or with `COOKIE_SECURE=false`. No email provider is configured yet; to test password reset locally with a student account, set `DEV_EXPOSE_RESET_TOKEN=true` with `ENV=development`. Set `TRUSTED_PROXIES` when a reverse proxy sits in front of the API (see `docs/OPEN_QUESTIONS.md` OQ-26). All settings are documented in `.env.example` and `backend/app/core/config.py`.

### Documentation

- `docs/README.md` — documentation index
- `docs/PROJECT_MASTER_CONTEXT.md` — current state and next steps
- `docs/DEVELOPMENT_ROADMAP.md` — 14-phase plan
- `docs/design/01-system-architecture.md` — architecture and layout
- `docs/design/03-api-contract.md` — API contract (auth endpoints implemented in Phase 3)
- `docs/OPEN_QUESTIONS.md` — pending policy verifications and accepted limitations
