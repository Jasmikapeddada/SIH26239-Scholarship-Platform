# SIH26239 — Technical Decisions Log (ADR-style)

> **Status:** Opened in Phase 0 (27 December 2026). Decisions are tagged:
> `[Accepted]` agreed for the project; `[Proposed]` recommended for confirmation in the named phase; `[Superseded]` replaced.
> Update this file whenever a decision is confirmed or changed. Never delete a decision — mark it superseded with the replacement.

---

## ADR-001 — Modular monolith with REST API and asynchronous AI worker
- **Status:** `[Accepted]` (27 Dec 2026)
- **Context:** One final-year project with four-member team, many modules, needs clear boundaries, reproducibility and a demo without microservice complexity.
- **Decision:** Single deployable backend (FastAPI, `/api/v1/`), single SPA frontend, PostgreSQL, local document storage behind an interface, and a separate worker process consuming DB-backed AI processing jobs. Modules are separated by code boundaries (routers/services/repositories/models), not network hops.
- **Consequences:** Simple local setup and transactions; worker must be run in addition to API; if job contention appears, swap queue implementation behind the job interface.

## ADR-002 — Frontend stack: React + TypeScript + Vite + Tailwind CSS
- **Status:** `[Accepted]` (27 Dec 2026)
- **Context:** Master project instructions name React+TS+Vite+Tailwind; Review 0 mentioned “React or Next.js”.
- **Decision:** Use Vite + React + TypeScript + Tailwind as a client-side SPA talking to the FastAPI backend. No Next.js server features needed because there is no SEO-critical multi-tenant public content and backend is FastAPI.
- **Consequences:** Need client-side routing (React Router) and protected route wrapper; build output served statically in deployment.

## ADR-003 — Backend stack: Python 3.11, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL
- **Status:** `[Accepted]` (27 Dec 2026 — user confirmed PostgreSQL and Docker environments available)
- **Context:** AI/ML tooling is Python; project instructions specify FastAPI + SQLAlchemy + Alembic + PostgreSQL.
- **Decision:** FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic migrations + psycopg driver + PostgreSQL. SQLite only as an automated-test fallback if required, never as production DB.
- **Consequences:** Environment must have PostgreSQL running (locally or via Docker). Confirm in Phase 2.

## ADR-004 — Deterministic, versioned, data-driven rules engine (not ML)
- **Status:** `[Accepted]` (schema finalised in Phase 1, see `docs/design/04-rules-engine-design.md`)
- **Context:** Scheme eligibility and validation rules are official conditions; ML would be unexplainable and wrong.
- **Decision:** Rules stored as structured data per scheme version, evaluated by a pure Python module with an operator registry. Outcomes: `PASS`, `FAIL`, `MISSING_INFORMATION`, `MANUAL_REVIEW`, `NOT_APPLICABLE`, each with message and source reference. Missing data defaults to `MISSING_INFORMATION`/`MANUAL_REVIEW`, never automatic `FAIL`. Exceptions (orphan supported by guardian, disability conditional benefit) are explicit rule metadata.
- **Consequences:** Seed data quality matters; each rule must carry source reference; adding an operator requires registration + tests.

## ADR-005 — AI is advisory document intelligence only
- **Status:** `[Accepted]`
- **Decision:** AI pipeline performs preprocessing, classification, OCR, field extraction, cross-document matching and report generation. It never approves/rejects, never authenticates certificates, never outputs an unexplained fraud score. Every finding includes reason and confidence. Reports are advisory inputs to authorised officers in the UI.
- **Consequences:** UI copy and report schema must label advisory nature; tests must verify no pipeline path changes final application status.

## ADR-006 — AI pipeline component baselines
- **Status:** `[Proposed]`
- **Decision:** OpenCV preprocessing; TF-IDF + Linear SVM classifier as baseline compared against TF-IDF + Naive Bayes (select on validation metrics); PaddleOCR primary OCR, Tesseract/EasyOCR benchmarked if installable; regex/label parsing primary extraction with optional spaCy NER only if it improves measured results; Levenshtein/Jaro-Winkler/token similarity for cross-document matching with calibrated thresholds. All engines behind interfaces and versioned.
- **Consequences:** Engine availability is an environment risk (OQ-18); evaluation must report what actually ran.

## ADR-007 — Synthetic data only; no real personal data
- **Status:** `[Accepted]`
- **Decision:** Development, training, evaluation and demonstration use only deterministic synthetic data generated with visible `SYNTHETIC — NOT VALID` watermark and fictional identifiers (e.g., `SIM-ID-…`, `SIMTXN-…`, synthetic institution names). No real Aadhaar, bank account, OTP, biometric or student data is collected or stored. Frames/personal details from reference recordings are never copied into the repo/datasets.
- **Consequences:** None of the metrics prove real-world performance; disclaimers required in evaluation docs and UI.

## ADR-008 — Applicant-level dataset splitting and generation-before-augmentation
- **Status:** `[Accepted]`
- **Decision:** Split applicants into train/validation/test before any image degradation; the same applicant’s documents never span splits. Scenario defects are encoded deterministically in ground truth (fixing the NFST pilot “ineligible” defect, OQ-15). Image augmentations record their transformation parameters alongside preserved ground truth.
- **Consequences:** Phase 7 generator must be rewritten/extended and validated by an integrity checker.

## ADR-009 — Simulated financial processing behind a provider interface
- **Status:** `[Accepted]`
- **Decision:** Sanction and payment records are simulation-only. A `PaymentProvider` interface with a local simulated provider creates fictional transaction references and statuses (`PENDING`, `PROCESSING`, `SUCCESS`, `FAILED`, `RETURNED`). Statuses are separate from application status. No external payment/PFMS/DBT/bank call is made.
- **Consequences:** Future real provider could replace the interface adapter, but must not be enabled in this project.

## ADR-010 — Application status, document/AI status and payment status are separate
- **Status:** `[Accepted]`
- **Context:** Knowledge base earlier listed a combined status restatement that included payment labels; Jnanabhumi reference shows scholarship history and payment status as separate information.
- **Decision:** Application workflow status (stage + history), AI/document processing status (per job/document) and payment status (per sanction/transaction) are separate persisted entities and UI fields.
- **Consequences:** Student dashboard and officer views display each independently; approval does not imply payment.

## ADR-011 — Configurable, scheme-specific officer workflow and assignment-based RBAC
- **Status:** `[Accepted]` concept; stage matrix to be finalised in Phase 1
- **Decision:** Stages, allowed roles, actions and transitions are data per scheme version. Access is granted by active officer assignment records (role + scheme + institution/district/state/ministry scope + effective dates + authorisation reference). Routing uses institution + **student domicile State** for State-level authority. Unassigned applications go to an admin/unassigned queue with alert; no silent fallback. Officer accounts are admin-created only.
- **Consequences:** Need assignment and routing test suites; AP designations remain configurable placeholders until OQ-08 resolved.

## ADR-012 — Integrations are interfaces with manual/mock adapters only
- **Status:** `[Accepted]`
- **Decision:** Define interfaces (`DocumentProvider`, `PaymentProvider`, `IdentityVerificationProvider`, `InstitutionRegistryProvider`) with manual/simulated/mock implementations selected via config; defaults disabled/mock; UI marks simulated mode. No credentials or live government endpoints.
- **Consequences:** Demo can show a labelled MockDigiLocker flow if desired; never presented as real.

## ADR-013 — Document storage: local filesystem behind an interface, no public serving
- **Status:** `[Accepted]` (27 Dec 2026; details in design doc 06)
- **Decision:** `StorageService` interface with local-filesystem implementation using random generated storage keys; original filename stored as metadata; files served only via authorised, audit-logged download/preview endpoints; future object storage adapter possible.
- **Consequences:** Path containment and content-type handling must be tested (DOC-01…10).

## ADR-014 — Authentication: memory-held JWT access token + rotating opaque refresh cookie
- **Status:** `[Accepted]` (27 Dec 2026; details in design doc 09)
- **Decision:** Short-lived access token, server-stored hashed refresh tokens (revocable on logout/password change), Argon2id or bcrypt password hashing, rate limiting on auth endpoints, generic login error messages. Frontend never stores sensitive data in localStorage except token strategy decided in Phase 3.
- **Consequences:** Simpler than full OAuth/OIDC; sufficient for prototype; may revisit in Phase 12 security review.

## ADR-015 — Admin configuration changes never rewrite history
- **Status:** `[Accepted]`
- **Decision:** Rule/benefit/workflow/document-requirement edits create new versions or effective-dated rows. Applications persist the scheme version (and snapshot of rules/outcomes) used at evaluation/submission. Audit log records before/after.
- **Consequences:** Seed data and admin editing flows must create versions rather than mutating in place where historical applications exist.

## ADR-016 — Repository layout and docs set
- **Status:** `[Accepted]` (27 Dec 2026) — final layout `backend/` (FastAPI app incl. `app/ai/`, `app/engines/`, `app/workers/`, `alembic/`, `tests/`), `frontend/` (Vite React), `scripts/` (seed + `synthetic/` dataset generator), `docs/` + `docs/design/`, `01_Scheme_Data/` (research untouched), root `docker-compose.yml`, `.env.example`, `.gitignore`, `README.md`; app folders created in Phase 2 (implemented: `backend/app/{core,db,api/v1}`, `backend/tests`, `frontend/src/{api,app,components,features,lib,pages,test}`, `scripts/`; `backend/alembic` arrives in Phase 3)
- **Decision:** Keep existing `01_Scheme_Data/` research untouched. AI pipeline lives inside the backend Python package (`app/ai/`) as pure modules with the worker as a separate process entry point. Synthetic-data generator lives in `scripts/synthetic/` and imports the backend engines for expected-outcome generation.
- **Consequences:** README should later be updated to describe real layout (with user confirmation), while preserving the research directories.

## ADR-017 — Reference UI direction
- **Status:** `[Proposed]` (confirm with team in Phase 1/11)
- **Decision:** Adopt the observed patterns (role-card entry, sidebar+topbar app shell, summary tiles, clear status chips, queue-first officer workspace, student tracking with separate statuses/history) with an original academic visual identity: cream/paper surfaces, deep ink/navy, restrained accent, serif display headings + sans UI; never copy CAP or AP Government branding. Full details in `docs/REFERENCE_ANALYSIS.md` §9.
- **Consequences:** Design tokens defined in Phase 1; accessibility verified in Phase 11.

## ADR-018 — Testing stack
- **Status:** `[Accepted]` (27 Dec 2026, Phase 1 design)
- **Decision:** pytest (backend unit/integration), Vitest + React Testing Library (frontend), Playwright (E2E). Every requirement ID maps to at least one test. CI runs lint + tests on push if GitHub Actions available.
- **Consequences:** Phase 2 scaffolds test configs early.

## ADR-019 — PostgreSQL-backed job queue for AI processing
- **Status:** `[Accepted]` (27 Dec 2026)
- **Context:** Async AI processing is required; adding Redis/Celery increases infrastructure for a single-instance prototype.
- **Decision:** Jobs live in `processing_jobs`; the worker claims rows with `SELECT … FOR UPDATE SKIP LOCKED`, updates heartbeats, retries with backoff (max 3), and reclaims stale `RUNNING` jobs. Queue behind a small `JobQueue` service seam so a broker can replace it if ever needed.
- **Consequences:** One extra `worker` process in Compose; no extra infrastructure; `FOR UPDATE SKIP LOCKED` semantics require PostgreSQL (available).

## ADR-020 — AI never sends student-facing correction requests on its own (v1)
- **Status:** `[Accepted]` (27 Dec 2026)
- **Decision:** AI verification findings are advisory inputs to the student (as feedback) and officer (as findings). Only an authorised officer action (`request_correction`) creates a `correction_requests` row that places the application in `CORRECTION_REQUIRED` and notifies the student. AI job completion moves the application to `UNDER_REVIEW`; it never changes status to correction/rejected/approved.
- **Consequences:** Keeps human authority explicit and prevents AI false positives from blocking students; reported in student “AI feedback” tab as advisory findings with a plain explanation.

## ADR-021 — Reference-only benefit components excluded from simulated sanction totals
- **Status:** `[Accepted]` (27 Dec 2026)
- **Decision:** `benefit_components` carry a `calc_kind`. Only components explicitly sourced and additive (`per_month_fixed`, `per_year_fixed`, verified future kinds) contribute to `sanctions.total_amount`. `reference_only`, `percent_tier` (unresolved HRA tier computation) and `fee_cap_reference` components are displayed with notes/source and excluded from totals until verified (e.g. NFST contingency “as per UGC rates”, Post-Matric private fee caps).
- **Consequences:** Simulated sanction totals remain traceable to verified guideline rates; reference items are visible without fabricating amounts.


