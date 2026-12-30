# SIH26239 — Development Roadmap (14 Phases)

> **Status:** Baseline created in Phase 0 (27 December 2026). Each phase is complete only when its **Exit criteria** are met and recorded in `docs/DEVELOPMENT_STATUS.md`.
> **Principles:** Integrate end-to-end in vertical slices; never fabricate policy or data; keep AI advisory; keep payments simulated; test every requirement.

---

## Phase 0 — Project knowledge ingestion ✅
- [x] Inspect knowledge base, repo clone, staging copy, supported documents, two recordings, synthetic pilot, UDISE+ files.
- [x] Inventory existing research vs missing material.
- [x] Write Phase 0 docs and decision log.
- **Exit:** docs exist; gaps registered in `OPEN_QUESTIONS.md`.

## Phase 1 — System design and architecture ✅ (27 Dec 2026)
Design docs: `docs/design/` (10 files: index + 9 documents).
- [x] High-level design document (components, boundaries, data flow, deployment topology) refined from `PROJECT_OVERVIEW.md` §13 → `01-system-architecture.md`.
- [x] Database design: ER model/tables/columns/enums/indexes/versioning rules → `02-database-design.md`.
- [x] API contract: complete endpoint inventory, error envelope, pagination, payload examples → `03-api-contract.md`.
- [x] Rules-engine design: rule schema, operators, condition DSL, derived facts, outcome aggregation, exceptions, fixture format (resolves OQ-13), persistence → `04-rules-engine-design.md`.
- [x] Workflow/routing design: lifecycle state machine, transition/action vocabulary, correction loop, routing/scoping, provisional per-scheme chains, sanction/payment hook → `05-workflow-routing-design.md`.
- [x] Document management and AI pipeline design: storage interface, upload validation, job lifecycle, module interfaces, report schema, confidence handling, versioning, integration seams → `06-document-ai-pipeline-design.md`.
- [x] Synthetic data design: generator architecture, scenario catalogue with encoded defects (fixes OQ-15 by design), augmentation, splits, outputs, validator → `07-synthetic-data-design.md`.
- [x] UI/UX design: IA/route map, proposed tokens, component kit, ASCII wireframes, states, accessibility → `08-ui-ux-design.md`.
- [x] Security design: threat model, auth flows, RBAC matrix + scope enforcement, uploads, secrets, audit event catalogue, test checklist → `09-security-design.md`.
- [x] Architecture Decision Records updated: ADR-001/002/003/004/013/014/016/018 Accepted; new ADR-019 (PG job queue), ADR-020 (AI never creates student corrections directly), ADR-021 (reference-only benefits excluded from simulated totals).
- **Exit:** design docs in `docs/design/`; self-review against `REQUIREMENTS.md` — no open design blockers for Phase 2. Policy gaps (OQ-01…10, OQ-12) affect Phase 4 seeding, not scaffolding; OQ-18 (OCR engine) is a Phase 8 spike; OQ-15 fix is specified in design doc 07.

## Phase 2 - Repository and development foundation ✅ (27 Dec 2026)
- [x] Confirm environment availability (PostgreSQL, Docker, Python/Node package installs) - resolves OQ-17.
- [x] Final repository layout; `.gitignore`, `.editorconfig`, lint/format config; `.env.example`.
- [x] Backend scaffold: FastAPI app factory, settings, logging, health endpoint, versioned router, error handling, CORS, security headers.
- [x] Frontend scaffold: Vite + React + TS + Tailwind, routing, API client, layout shell, design tokens, base components (Button, Input, Card, Badge, Callout, Table, Modal, EmptyState, Stepper).
- [x] Docker Compose (`db` + `api` + `frontend`) verified locally (`docker compose up --build -d`, health endpoints through API and nginx proxy, SPA served); run instructions in README.
- [x] CI (`.github/workflows/ci.yml`: backend ruff + pytest; frontend eslint + vitest + build). Not yet observed running on GitHub until pushed.
- **Exit met:** `docker compose up` serves backend `/api/v1/health` (`database: ok`, `storage: ok`) and frontend; lint and tests pass locally; README setup verified on the development machine (clean-checkout re-verification is covered by the CI workflow on push).

## Phase 3 - Database and authentication ✅ (28 Dec 2026)
- [x] SQLAlchemy models + Alembic initial migration `0001_foundation.py` for identity/access, profiles, institutions, integration config, scheme catalogue/versions and audit log (19 tables; no speculative application/document/finance tables yet).
- [x] Seed data: 36 States/UTs, 7 roles, 29 permissions, 5 scheme catalogue entries (Top Class/NOS as `research_pending`), 4 integration adapters (`disabled`), admin from env, synthetic demo institution, 5 fictional officers and 1 student; idempotent.
- [x] Auth endpoints: `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/change-password`; `GET /auth/me`; Argon2id hashing; HS256 access JWT (20 min); rotating opaque refresh token (hashed, 7-day cookie); password reset tokens (single-use, 30 min).
- [x] Backend RBAC dependencies (`require_permission`, role/permission matrix), rate limiter (sliding window per IP/email), audit log on auth events; ownership/assignment helpers for domain resources arrive with their resources in later phases.
- [x] Frontend login/register/forgot/reset/change-password pages, role-aware login entry, `AuthProvider` + memory-held access token with transparent refresh, route guards, role-aware student/officer/admin shells.
- [x] Tests: backend 46 passed (24 auth tests incl. AUTH-01…04, 07…10 behaviours: register, login, refresh rotation/reuse, logout, reset/change password, RBAC matrix, rate limits, token expiry/forgery; seed and migration tests); frontend 27 passed (API client refresh/retry, auth flows, guards, role landing).
- **Exit met:** student can register/login/logout and see a role-appropriate shell; whole auth flow verified against PostgreSQL 16 through Docker Compose (`db` + `api` + nginx `frontend`), migration upgrade/downgrade verified on SQLite and PostgreSQL. IDOR/assignment-scope tests begin with the resources that carry ownership (Phase 5+).

## Phase 4 — Scholarship scheme management ✅ (three schemes, 29 Dec 2026)
> Complete for Pre-Matric, Post-Matric and NFST. Counts in the ticked items below are from 28 December; current ones are in `CHANGELOG.md`.
- [x] Defects D1–D6, D8, D9, D11 and security items S1–S4 fixed.
- [ ] **On hold:** Top Class and NOS, until the team supplies their data (OQ-03, OQ-04).
- [ ] **Waiting for an official order:** 2026-27 versions of Pre-Matric and Post-Matric (OQ-01, OQ-02). The 2025-26 versions stay in use.

- [x] Models/migrations: Alembic `0002_scheme_config` adds `scheme_rules` (eligibility + renewal rule sets), `form_fields`, `document_requirements`, `benefit_components`, `workflow_definitions`, `workflow_stages`, `workflow_transitions`; extends `scheme_versions` (`guideline_url`, `source_notes`, `created_by`, `activated_at`, `retired_at`); enum extensions `RuleSeverity.exception`, `RuleOutcome/RuleFailureResult.not_applicable`; partial unique index enforces one active version per scheme + academic year.
- [x] Seed scripts: `python -m app.seed` idempotently loads versioned config bundles in `app/seed/configs/` (`pre_matric_2025_26.json`: 26 rules / 9 doc slots / 6 benefits / 21 fields / 5 stages / 12 transitions; `post_matric_2025_26.json`: 19 / 9 / 13 / 24 / 5 / 12 with prose rules normalised as `PMT001`–`PMT010`, `PMTR001`–`PMTR009` per OQ-12; `nfst_2026_27.json`: 26 / 19 / 8 / 26 / 5 / 12), generated from the research files by `backend/scripts/build_scheme_configs.py` without modifying `01_Scheme_Data/`. Top Class and NOS remain `research_pending` catalogue entries only (OQ-21); guideline dates/URLs sourced, never invented.
- [x] Rules-engine package (`app/engines/rules/`): pure-Python evaluator, operator registry (including research-domain `equals_sum_of`, `equals_field`, `valid_for_class_IX_and_X`, `valid_for_class_X`, `verified`, `verified_or_not_yet_processed`), `applies_when` DSL, derived facts, outcome aggregation (`ELIGIBLE`/`NOT_ELIGIBLE`/`MANUAL_REVIEW_REQUIRED`/`INCOMPLETE_INFORMATION`), benefit calculator (additive fixed rates only in simulated totals per ADR-021), document completeness evaluator; adapted research test cases (Pre-Matric 30, Post-Matric 21, NFST 27) plus engine unit tests.
- [x] Scheme/rule/document/benefit APIs: public catalogue/detail/meta (`/public/*`), student config + document checklist (`/schemes/*`, role-gated), admin configuration CRUD + version lifecycle (`/admin/schemes*`, `/admin/scheme-versions*`, `/admin/rules|form-fields|document-requirements|benefit-components|workflow`) with shared seed validators, draft-only edits, clone-to-draft, activation validation + auto-retire previous active, audit on every change.
- [x] Admin configuration screens: `/admin/schemes`, `/admin/schemes/:id` (catalogue edit, version history, create draft) and `/admin/schemes/:id/versions/:versionId` (tabs Details / Rules / Form fields / Documents / Benefits / Workflow; JSON edit modals with templates and inline server validation errors; activate/retire confirmations; read-only active/retired).
- [x] Student scheme discovery pages: `/student/schemes` and `/student/schemes/:code` (active schemes actionable, research-pending non-actionable, config loaded with academic year/application type controls, eligibility summary, document checklist, display-only benefits, workflow stages, provenance/currency notice, prototype disclaimer); public `/schemes` and `/schemes/:code` show catalogue cards and verified summaries with "Start application" routed to student sign-in (intake arrives Phase 5).
- [x] Tests: backend 184 passed (`tests/engines/` rules/benefits/documents, `test_schemes_api.py` 15 API tests, migration/seed updates); frontend 43 passed in 4 files (new `features/schemes/schemes.test.tsx` with 16 tests covering public catalogue/detail, student discovery, admin catalogue/draft creation, draft editing, activation validation errors, retire confirmation and read-only snapshots).
- **Exit met:** the rules engine passes the adapted research test cases; the public catalogue, scheme details and student discovery are driven from DB configuration; administrators can clone/edit/activate/retire versioned configuration with audit trail; active/retired versions are immutable so past evaluations are never rewritten.

## Phase 5 — Application management ✅ (three schemes, 29 Dec 2026)
- [x] Models/migrations: applications, revisions/snapshots, form responses, status history, correction requests/items.
- [x] Application APIs: create draft, save/update, delete draft, eligibility pre-check endpoint, submit, withdraw (per policy), get/list own applications, timeline.
- [x] Application state machine validated server-side.
- [x] Frontend student wizard: scheme selection → eligibility pre-check → dynamic form → (documents placeholder) → preview → submit; dashboard application cards with separate statuses.
- [x] Notifications (in-app) for submission/status changes.
- [x] Tests: APP-01…09, STU-01…06, 09, 14.
- Correction tables exist; the correction loop itself is Phase 9.
- **Exit met:** student completes profile, runs pre-check, creates and submits a draft with scheme-specific fields; status/timeline visible; ownership tests pass.

## Phase 6 — Document management ✅ (three schemes, 29 Dec 2026)
- [x] Models/migrations: documents and versions. The processing job table moved to Phase 8, with the worker that uses it.
- [x] Storage service interface + local filesystem implementation (safe keys, no public serving).
- [x] Upload/list/replace/download/preview APIs with RBAC + ownership/assignment checks; validation (extension, MIME sniff, size, decode), checksum, duplicates, versioning.
- [x] Required-document completeness evaluation from config; conditional documents.
- [x] Frontend upload slots with per-document status, replace, validation feedback. The officer viewer moved to Phase 9, with the officer screens; its API access is done.
- [x] Tests: DOC-01…10 (bad type, oversized, corrupt, duplicate, unauthorized, path traversal).
- **Exit met:** student uploads/replace/downloads scheme documents securely; completeness results displayed and persisted; security tests pass.

## Phase 7 — Synthetic data generation (done 29 Dec 2026 for four document types)
> The owner asked for 400 files: 100 each of Aadhaar, income, caste and marksheet, and then zerox copies (25 of each). Other document types and renewal cases are not generated.
- [x] Extend/fix generator (OQ-15): scenario-specific defects encoded in ground truth; deterministic seeds; watermarked documents; fictional institutions/courses/officers.
- [x] Document classes and templates (four types so far); character/font variations; realistic layout variation without official logos.
- [x] Image-quality augmentation pipeline (grayscale, blur, noise, skew, brightness, JPEG, crop, rotation, resolution) with transformation metadata; applicant-level splits.
- [x] Outputs: applicant records, document manifest, field annotations, expected rule outcomes/matches, splits, dataset summary, validation/report file.
- [x] Dataset tooling + docs. The set is kept out of Git and recreated by script.
- [x] Tests: deterministic regeneration; split integrity; no real data patterns.
- **Exit:** documented, reproducible generator produces a validated versioned dataset covering all planned scenarios; defects proven by inspection.

## Phase 8 — AI/ML experimentation and implementation (waiting: the team tests the algorithms first)
> On hold on the owner's word (29 Dec 2026). The team compares algorithms for each step on the synthetic documents. Phase 8 starts when the owner gives the chosen ones.
- [ ] OCR engine benchmark (available engines) + OCR module storing raw/normalised text, confidence, positions, engine/version.
- [ ] Classifier must not learn the red synthetic marking: it is on every type, and tests should also mask it. A class for "other" documents needs examples.
- [ ] Preprocessing module (OpenCV) with strategy selection and quality metrics.
- [ ] Classification experiment (TF-IDF+NB, TF-IDF+Linear SVM, optional others); model selection, persistence, registry.
- [ ] Field extraction: regex/label parsers per document class; optional spaCy NER; normalisation; field confidence and provenance.
- [ ] Cross-document matching (normalisation, Levenshtein, Jaro-Winkler, token similarity); thresholds calibrated.
- [ ] Signature verification (AI-14, STU-15, `docs/design/10-signature-verification-design.md`): consent and sample capture, declaration page, chosen method, finding in the report. Needs OQ-28 and the team's test result.
- [ ] Verification report generator (explainable JSON + findings) and integration with rule engine inputs.
- [ ] Dataset evaluation report: classification metrics/confusion matrix, OCR CER/WER, extraction P/R, matching metrics, runtime — on applicant-level test split.
- [ ] AI pipeline evaluation tests + smoke tests on degraded documents.
- **Exit:** evaluation report produced from real runs on a named dataset version; models/pipeline versioned; findings explainable; no auto-decisions.

## Phase 9 — Officer workflow
- [ ] Side-by-side signature view for the assigned officer, only when there is a signature finding; each viewing audited.
- [ ] Show both NF003 sources (`policy_sources` in the stored rule result) on the officer review screen (OQ-05).
- [ ] NFST merit list: the owner reports a 50% qualifying-exam and 50% degree-marks ranking from the MoTA notice of 04-08-2026. Ranking only, never eligibility; read the notice before building it.
- [ ] Models/migrations: officer reviews/remarks, AI processing jobs, reports, findings, extracted fields, matching results.
- [ ] Async AI processing job runner (submission triggers job; statuses; retries; isolated failures).
- [ ] Routing engine using scheme workflow + institution + domicile State + active assignments; unassigned queue.
- [ ] Officer APIs: dashboard counts, queue with filters/pagination, application detail (data + docs + AI report + rules), review actions (verify/forward, request correction, remark, recommend, reject, approve for authorised role), overrides with reasons.
- [ ] Correction loop: officer/AI-initiated correction → student edits/reuploads → reprocess changed docs → return to configured stage; history preserved.
- [ ] Frontend officer portal: dashboard, queue, detail workspace (three-pane), action dialogs with reason fields, timeline; student correction response screens.
- [ ] Admin: user/officer/institution registry/assignment management, application monitoring.
- [ ] Audit logs on all sensitive actions; officer reports.
- [ ] Tests: OFF-01…10, AI-10, ADM-01…09, routing/jurisdiction tests (including domicile-State routing), correction loop E2E.
- **Exit:** full application lifecycle runs from submission through AI report to officer decision for researched schemes in demo; correction loop works; unauthorized officers blocked.

## Phase 10 — Simulated financial processing
- [ ] Models: sanctions, sanction items, simulated transactions, payment status history.
- [ ] Benefit calculator from scheme benefit configuration (day/hosteller, groups, months, disability conditional).
- [ ] Simulated payment provider + deterministic scenarios (success, failure, returned, retry).
- [ ] Trigger only after approval; idempotent; separate payment status; notifications; audit.
- [ ] Frontend: student payment view, admin finance monitor, officer sanction view with "SIMULATED" labels.
- [ ] Tests: FIN-01…06, no pre-approval payment, retry scenarios.
- **Exit:** approved applications obtain simulated sanction and transaction status lifecycles; application and payment statuses remain independent; labelled clearly.

## Phase 11 — Complete frontend integration and polish
- [ ] Public website pages (home, schemes, scheme detail, how to apply, FAQ, about, help) with real scheme data and disclaimers.
- [ ] All portals integrated against real APIs; loading/empty/error states; notifications UI; responsive layouts; accessibility pass.
- [ ] Mock integration adapters surfaced clearly where configured (e.g., MockDigiLocker, simulated payment).
- [ ] Signature consent wording and help text, checked on a phone.
- [ ] UI copy review for honesty, no placeholder text, no lorem ipsum, consistent terminology.
- [ ] Cross-browser check; bundle/build optimisation.
- **Exit:** every UI element works against backend; product walkthrough matches `REQUIREMENTS.md` acceptance criteria.

## Phase 12 — Testing and quality assurance
- [ ] Backend unit/integration coverage across all modules; negative security tests repeated.
- [ ] Frontend component tests; Playwright E2E for student, officer, admin journeys for each researched scheme including renewal, correction, rejection, payment failure.
- [ ] Signature samples: access, withdrawal and deletion tests; measured error rates in the test report.
- [ ] Data/performance checks; AI job failure recovery; concurrency on IDs (duplicate application, duplicate submission).
- [ ] Test report document with results and known limitations.
- **Exit:** E2E-01…07 met; test report written; no high-severity defects open.

## Phase 13 — Deployment and final demonstration
- [ ] Docker Compose production-like setup; `.env.example`; migration + seed on startup; persistent DB/volume; backup notes.
- [ ] Deployed demonstration instance (if hosting available) or documented offline demo on one machine.
- [ ] Documented demo script covering: student journey → AI report → officer review → correction → approval → simulated payment; admin configuration; security checks.
- [ ] Final documentation set: README, setup guide, demo guide, architecture diagram, evaluation summary, limitations and disclaimer.
- [ ] Repository cleanup, release tag, synced to GitHub.
- **Exit:** fresh machine setup verified from README; demo rehearsed; docs complete.

---

## Cross-phase checklists (apply to every phase)

- [ ] Code compiles/type-checks; tests added for new logic and run successfully.
- [ ] Requirement IDs referenced in commit message/PR noted in `DEVELOPMENT_STATUS.md`.
- [ ] No secrets, no real personal data, no unfounded claims in code/docs.
- [ ] API changes documented; migration runs forward and back.
- [ ] CHANGELOG and DEVELOPMENT_STATUS updated; decisions added to TECHNICAL_DECISIONS.
- [ ] Sync verified work to GitHub (and mirror to ProjectFolder as per workflow).
