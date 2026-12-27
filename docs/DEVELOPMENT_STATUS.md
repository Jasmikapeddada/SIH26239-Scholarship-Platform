# SIH26239 — Development Status

> **Last updated:** 27 December 2026 (end of Phase 0).
> **How to use:** Update this file at the end of every working session. It is the short status snapshot; session memory and instructions live in `docs/PROJECT_MASTER_CONTEXT.md`.

---

## 1. Current phase

| Field | Value |
|---|---|
| Current phase | **Phase 1 — System design and architecture: COMPLETE (27 Dec 2026)** |
| Next phase | **Phase 2 — Repository and development foundation** |
| Application code written | **None** (by design) |
| Repo branch / state | `main`, local clone had clean tree before Phase 0 docs; Phase 0 added `docs/` only |
| Schema migrations | None |
| Tests | None |
| AI models trained | None |
| Datasets in repo | None (NFST pilot exists only in `C:\Users\jasmi\Downloads\…`) |

---

## 2. Phase dashboard

| Phase | Title | Status | Notes |
|---|---|---|---|
| 0 | Project knowledge ingestion | ✅ Complete | 11 documents in `docs/` |
| 1 | System design and architecture | ✅ Complete | 10 design files under `docs/design/`; OQ-21 resolved (research-pending catalogue entries); stack locked (OQ-17) |
| 2 | Repository and development foundation | ⬜ Next | Scaffold backend/frontend, tooling, Docker, CI |
| 3 | Database and authentication | ⬜ Pending | |
| 4 | Scholarship scheme management | ⬜ Pending | |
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

## 3. What Phase 1 produced (27 Dec 2026)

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

## 3a. What Phase 0 produced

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
| OQ-18 | OCR engine feasibility in local environment | Phase 8 |
| OQ-15 | Fix NFST synthetic pilot “ineligible” cohort defect | Phase 7 |

Full list: `docs/OPEN_QUESTIONS.md`.

---

## 5. Next session starting point

1. Read `docs/PROJECT_MASTER_CONTEXT.md` first, then this file and `docs/OPEN_QUESTIONS.md`.
2. Begin **Phase 2** per `docs/DEVELOPMENT_ROADMAP.md`: scaffold `backend/`, `frontend/`, `scripts/`, root tooling (`docker-compose.yml`, `.env.example`, `.gitignore`, README update) following `docs/design/01-system-architecture.md` and `docs/design/09-security-design.md`. Phases 1 design is complete; no confirmation is blocking Phase 2.
3. Verify Docker Compose on the team machine (PostgreSQL + api + worker + frontend) as the Phase 2 exit check.
4. After Phase 2 verification, commit and push to GitHub `main`; mirror changed docs to `ProjectFolder`.
