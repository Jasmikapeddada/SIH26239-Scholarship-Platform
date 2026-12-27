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

## 4. Current state (end of Phase 0)

- **Done:** all Phase 0 docs in `docs/` (see index in `docs/README.md`), source material inspected as recorded in `docs/REFERENCE_ANALYSIS.md`.
- **Not done:** Phase 1 design docs; all application code; database; synthetic data in repo; AI models.
- **Top risks:** OQ-03 Top Class research missing but is a priority scheme; OQ-05 NFST PG%/age conflict; OQ-12 Post-Matric rules not machine-readable; OQ-17 environment (PostgreSQL/Docker) unverified; OQ-15 NFST pilot ineligible cohort defect.
- **Next phase:** Phase 1 — system design and architecture (see `docs/DEVELOPMENT_ROADMAP.md`).

---

## 5. Working conventions (proposed, to adopt in Phase 2)

- Repository layout: `backend/` (FastAPI app, tests, alembic), `frontend/` (Vite React app, tests), `ai_service/` or `backend/app/ai/` (AI pipeline modules + scripts), `dataset_tools/` or `scripts/`, `docs/`, `docker-compose.yml`, `.env.example`, `01_Scheme_Data/` (research, preserved), `data/` (synthetic outputs, git-ignored if large).
- Branching: small focused changes on `main` or short-lived branches; commit messages like `phase-3: db schema and auth foundation`; never commit `.env`, secrets, datasets with real data, model binaries or large artefacts.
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
