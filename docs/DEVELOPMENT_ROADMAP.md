# SIH26239 — Development Roadmap (14 Phases)

> **Status:** Baseline created in Phase 0 (27 December 2026). Each phase is complete only when its **Exit criteria** are met and recorded in `docs/DEVELOPMENT_STATUS.md`.
> **Principles:** Integrate end-to-end in vertical slices; never fabricate policy or data; keep AI advisory; keep payments simulated; test every requirement.

---

## Phase 0 — Project knowledge ingestion ✅
- [x] Inspect knowledge base, repo clone, staging copy, supported documents, two recordings, synthetic pilot, UDISE+ files.
- [x] Inventory existing research vs missing material.
- [x] Write Phase 0 docs and decision log.
- **Exit:** docs exist; gaps registered in `OPEN_QUESTIONS.md`.

## Phase 1 — System design and architecture (next)
- [ ] High-level design document (components, boundaries, data flow, deployment topology) refined from `PROJECT_OVERVIEW.md` §13.
- [ ] Database design: ER diagram + table/column draft for all entities in `REQUIREMENTS.md` §4; enum/status tables; audit and versioning approach.
- [ ] API contract: endpoint inventory by module (auth, profile, schemes, eligibility, applications, documents, AI jobs/reports, reviews, payments, notifications, admin, reports), request/response shapes, error model, pagination.
- [ ] Rules-engine design: rule schema, operator registry, evaluation context, outcome aggregation, versioning, exceptions, decision logic, fixture format (resolves OQ-13).
- [ ] Workflow/routing design: stage catalogue, transition matrix, role permissions per scheme, assignment model, correction loop, SLA/tracking metadata.
- [ ] Document management and AI pipeline design: storage interface, job lifecycle, module interfaces, report schema, versioning.
- [ ] Synthetic data design: generator architecture, scenario catalogue, defect encoding, augmentation and splitting policy (resolves OQ-15/OQ-16 direction).
- [ ] UI/UX design: information architecture, page inventory per portal, design tokens (colour/typography), wireframes for 10–12 key screens.
- [ ] Security design: threat notes, auth flows, RBAC matrix, upload safety, secrets, rate-limiting, audit events list.
- [ ] Architecture Decision Records written in `TECHNICAL_DECISIONS.md`.
- **Exit:** design docs in `docs/design/`; self-review against `REQUIREMENTS.md`; no open design blockers for Phase 2.

## Phase 2 — Repository and development foundation
- [ ] Confirm environment availability (PostgreSQL, Docker, Python/Node package installs) — resolves OQ-17.
- [ ] Final repository layout; `.gitignore`, `.editorconfig`, lint/format config; `.env.example`.
- [ ] Backend scaffold: FastAPI app factory, settings, logging, health endpoint, versioned router, error handling, CORS, security headers.
- [ ] Frontend scaffold: Vite + React + TS + Tailwind, routing, API client, layout shell, design tokens, base components (Button, Input, Card, Badge, Table, Modal, EmptyState, Stepper).
- [ ] Docker Compose (app + db) if environment allows; run instructions in README.
- [ ] CI (lint + tests) if GitHub Actions can be used.
- **Exit:** `docker compose up` (or documented local commands) serves backend `/api/v1/health` and frontend; lint passes; README setup verified on a clean checkout.

## Phase 3 — Database and authentication
- [ ] SQLAlchemy models + Alembic initial migration for identity/access, profiles, institutions, assignments, schemes config and core application tables (implemented incrementally; no speculative tables without use).
- [ ] Seed data: roles/permissions, admin user from env, demo synthetic institution/officers.
- [ ] Auth endpoints: register student, login, refresh, logout, change password, password reset placeholder-free flow; password hashing; JWT handling.
- [ ] Backend RBAC dependency + ownership/assignment helpers; audit log on auth events.
- [ ] Frontend login/register pages, auth state, protected routes, role-aware shells.
- [ ] Tests: AUTH-01…10 (positive + negative), IDOR attempts, expired token, rate limiting.
- **Exit:** student can register/login/logout and see role-appropriate empty shell; tests pass; migration upgrade/downgrade verified.

## Phase 4 — Scholarship scheme management
- [ ] Models/migrations: schemes, scheme_versions, eligibility_rules, renewal_rules, document_requirements, benefit_components, workflow definitions/stages/transitions/role permissions.
- [ ] Seed scripts: Pre-Matric, Post-Matric (normalised — OQ-12), NFST; Top Class/NOS placeholders only as `research_pending` catalogue entries if agreed.
- [ ] Rules-engine package: schema, operator registry, evaluator, aggregation, explanations; unit tests on repository test cases (30 + 21 + 27).
- [ ] Scheme/rule/document/benefit APIs (read for students, CRUD for admin with validation + audit + versioning).
- [ ] Admin configuration screens: scheme list/detail/version, rules table, document requirements, benefit components.
- [ ] Student scheme discovery pages with eligibility summary, document checklist and provenance/currency notice.
- [ ] Tests: CFG-01…14, ELIG-01…06 (except UI-dependent parts), admin versioning rules.
- **Exit:** rules engine passes all adapted research test cases; scheme catalogue and details driven from DB; admin can edit config with audit trail without changing past evaluations.

## Phase 5 — Application management
- [ ] Models/migrations: applications, revisions/snapshots, form responses, status history, correction requests/items.
- [ ] Application APIs: create draft, autosave/update, delete draft, eligibility pre-check endpoint, submit, withdraw (per policy), get/list own applications, timeline.
- [ ] Application state machine validated server-side.
- [ ] Frontend student wizard: scheme selection → eligibility pre-check → dynamic form → (documents placeholder) → preview → submit; dashboard application cards with separate statuses.
- [ ] Notifications (in-app) for submission/status changes.
- [ ] Tests: APP-01…09, STU-01…06, 09, 14.
- **Exit:** student completes profile, runs pre-check, creates and submits a draft with scheme-specific fields; status/timeline visible; ownership tests pass.

## Phase 6 — Document management
- [ ] Models/migrations: documents, versions, processing job placeholders.
- [ ] Storage service interface + local filesystem implementation (safe keys, no public serving).
- [ ] Upload/list/replace/download/preview APIs with RBAC + ownership/assignment checks; validation (extension, MIME sniff, size, decode), checksum, duplicates, versioning.
- [ ] Required-document completeness evaluation from config; conditional documents.
- [ ] Frontend upload slots with per-document status, replace, validation feedback; officer document viewer.
- [ ] Tests: DOC-01…10 (bad type, oversized, corrupt, duplicate, unauthorized, path traversal).
- **Exit:** student uploads/replace/downloads scheme documents securely; completeness results displayed and persisted; security tests pass.

## Phase 7 — Synthetic data generation
- [ ] Extend/fix generator (OQ-15): scenario-specific defects encoded in ground truth; deterministic seeds; watermarked documents; fictional institutions/courses/officers.
- [ ] Document classes and templates for priority schemes; character/font variations; realistic layout variation without official logos.
- [ ] Image-quality augmentation pipeline (grayscale, blur, noise, skew, brightness, JPEG, crop, rotation, resolution) with transformation metadata; applicant-level splits.
- [ ] Outputs: applicant records, document manifest, field annotations, expected rule outcomes/matches, splits, dataset summary, validation/report file.
- [ ] Dataset tooling + docs; small versioned sample placed in repo (large images kept out or via release/script).
- [ ] Tests: deterministic regeneration; split integrity; no real data patterns.
- **Exit:** documented, reproducible generator produces a validated versioned dataset covering all planned scenarios; defects proven by inspection.

## Phase 8 — AI/ML experimentation and implementation
- [ ] OCR engine benchmark (available engines) + OCR module storing raw/normalised text, confidence, positions, engine/version.
- [ ] Preprocessing module (OpenCV) with strategy selection and quality metrics.
- [ ] Classification experiment (TF-IDF+NB, TF-IDF+Linear SVM, optional others); model selection, persistence, registry.
- [ ] Field extraction: regex/label parsers per document class; optional spaCy NER; normalisation; field confidence and provenance.
- [ ] Cross-document matching (normalisation, Levenshtein, Jaro-Winkler, token similarity); thresholds calibrated.
- [ ] Verification report generator (explainable JSON + findings) and integration with rule engine inputs.
- [ ] Dataset evaluation report: classification metrics/confusion matrix, OCR CER/WER, extraction P/R, matching metrics, runtime — on applicant-level test split.
- [ ] AI pipeline evaluation tests + smoke tests on degraded documents.
- **Exit:** evaluation report produced from real runs on a named dataset version; models/pipeline versioned; findings explainable; no auto-decisions.

## Phase 9 — Officer workflow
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
- [ ] UI copy review for honesty, no placeholder text, no lorem ipsum, consistent terminology.
- [ ] Cross-browser check; bundle/build optimisation.
- **Exit:** every UI element works against backend; product walkthrough matches `REQUIREMENTS.md` acceptance criteria.

## Phase 12 — Testing and quality assurance
- [ ] Backend unit/integration coverage across all modules; negative security tests repeated.
- [ ] Frontend component tests; Playwright E2E for student, officer, admin journeys for each researched scheme including renewal, correction, rejection, payment failure.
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
