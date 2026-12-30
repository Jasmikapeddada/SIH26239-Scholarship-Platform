# SIH26239 — Project Documentation Index

> Phase 0 knowledge ingestion was completed on **27 December 2026**; **Phase 3 (database and authentication) was completed on 28 December 2026**. Start with `PROJECT_MASTER_CONTEXT.md`, then `DEVELOPMENT_STATUS.md`.

| Document | What it answers |
|---|---|
| `PROJECT_MASTER_CONTEXT.md` | Session-to-session memory: identity, ground rules, fixed decisions, current state, conventions |
| `CLAUDE_TAKEOVER_AUDIT.md` | Verified state on 29 December 2026: what works, defects, security, next steps |
| `DEVELOPMENT_STATUS.md` | Where the project stands right now; phase dashboard; next session starting point |
| `PROJECT_OVERVIEW.md` | What the project is, problem, objectives, roles, end-to-end workflow, AI role, synthetic data, architecture |
| `REQUIREMENTS.md` | Full ID'd requirement baseline (functional, security, NFR, evaluation, acceptance criteria) |
| `REFERENCE_ANALYSIS.md` | Evidence log: every source inspected, observed facts, recordings timeline, dataset defect, design implications |
| `SCHEME_WORKFLOW_SUMMARY.md` | Per-scheme official rules/rates/workflows, missing research (Top Class, NOS), routing model, rules-engine behaviours |
| `DEVELOPMENT_ROADMAP.md` | 14 phases with tasks and exit criteria |
| `OPEN_QUESTIONS.md` | Unresolved policy/data/environment/design items with interim handling and owners |
| `TECHNICAL_DECISIONS.md` | ADR log of accepted/proposed architecture decisions |
| `CHANGELOG.md` | History of documentation/code changes |
| **`design/`** | **Phase 1 design set** — start at `design/README.md` (architecture, database, API, rules engine, workflow/routing, documents/AI pipeline, synthetic data, UI/UX, security) |
| **Application code** | `backend/` (FastAPI + SQLAlchemy models + Alembic migration + seed + auth API), `frontend/` (Vite React auth flows, guards, portal shells) — Phase 3 |
| **Run instructions** | Root `README.md` → “Application platform (academic prototype)”; `docker-compose.yml`, `.env.example` |

**Label legend used throughout:** `[Official]`, `[Decision]`, `[Proposed]`, `[Pending verification]`, `[Observed]`.

**First open items to resolve:** OQ-03 (Top Class research), OQ-04 (NOS research), OQ-05 (NFST portal vs guideline), OQ-12 (Post-Matric rule normalisation), OQ-26 (password-reset delivery outside development).
