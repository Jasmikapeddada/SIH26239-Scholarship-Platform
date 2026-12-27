# Changelog — SIH26239 Scholarship Platform

All notable changes to project documentation and code are recorded here.
Format: `[Phase] - YYYY-MM-DD - summary` (newest first).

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
