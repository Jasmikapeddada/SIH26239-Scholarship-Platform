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
- **Status:** `[Accepted]` (27 Dec 2026; details in design doc 09; **implemented in Phase 3 per ADR-022**)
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

## ADR-022 — Phase 3 authentication implementation conventions
- **Status:** `[Accepted]` (28 Dec 2026; implemented and verified)
- **Context:** ADR-014/design doc 09 specify the security model; implementation needed concrete choices that affect tests, seeding and client behaviour.
- **Decision:**
  - **Passwords:** Argon2id via `argon2-cffi`; policy errors returned as field details; passwords never logged or stored in audit.
  - **Access token:** HS256 JWT, 20 min TTL (`ACCESS_TOKEN_TTL_MIN`), held only in frontend module memory (never localStorage/sessionStorage); `token_version` claim invalidates all existing access tokens after password change/reset.
  - **Refresh token:** 48 random bytes, opaque, stored only as SHA-256 hash with token-family id, 7-day TTL (`REFRESH_TOKEN_TTL_DAYS`); delivered as cookie `refresh_token` with `HttpOnly; SameSite=Strict; Path=/api/v1/auth; Max-Age=604800`. `Secure` is taken from explicit `COOKIE_SECURE`, otherwise true only when `ENV=production`. Every refresh rotates the token and revokes the previous row; presenting a revoked/rotated token returns 401, revokes the whole family and records `auth.refresh_reuse_detected`.
  - **CSRF:** refresh and logout require header `X-Requested-With: fetch` (missing → 403); all frontend requests send it with `credentials: 'include'`.
  - **Reset tokens:** 32 random bytes, SHA-256 hashed, 30 min TTL (`PASSWORD_RESET_TTL_MIN`), single-use; `forgot-password` always 202 with generic message; `dev_token` included only when `ENV=development` and omitted via `response_model_exclude_none=True` in other environments. No email provider exists yet (OQ-26).
  - **Rate limiting:** in-memory sliding window per process (prototype limitation, design 09 §12); login IP budget counts all attempts (`10/min`), per-email budget counts failed attempts only (`5/min`) and is checked before the attempt; other defaults: register `5/hour/IP`, forgot `3/15min/email`, reset `5/min/IP`, refresh `60/min/IP`. `429` includes `Retry-After`; tests disable the limiter via settings.
  - **Email validation:** custom `EmailAddress` using `email_validator` with `check_deliverability=False`, lowercasing, accepting reserved `.test`/`.example` domains so all synthetic/demo accounts use `@example.test`; `.invalid` rejected.
  - **RBAC:** permission codes in `app/core/permissions.py` (29 codes seeded). `SELECTION_COMMITTEE` deliberately excludes `ai:rerun_scoped` (security matrix §4.1); all other officer scoped permissions match the scoped officer set. `ADMIN` has 10 `admin:*` permissions.
  - **State codes:** stored as `String(5)` with `IN-` prefix (e.g. `IN-AP`, `IN-CG`, `IN-OD`, `IN-TS`, `IN-UK`) across models/migrations/seed (36 States/UTs).
  - **Migrations/runtime:** Alembic `0001_foundation` regenerated on SQLite then patched for PostgreSQL (`citext` extension for emails, `Text` columns, index drops); API container runs `python -m alembic upgrade head` before uvicorn; seeding is a manual idempotent CLI (`python -m app.seed`) using `SEED_ADMIN_EMAIL`/`SEED_ADMIN_PASSWORD`/`SEED_DEMO_PASSWORD` (blank passwords skip account creation).
  - **Frontend auth state:** `AuthProvider` bootstraps via refresh + `GET /auth/me`; access token in memory only; concurrent 401s share one refresh promise; auth endpoints never auto-retry; `must_change_password` forces `/change-password`; guards redirect anonymous users to role-appropriate login and wrong roles to `/forbidden`.
- **Consequences:** Session behaviour is testable and deterministic; production needs explicit `ENV=production` (Secure cookie) and a mail strategy for reset (OQ-26). In-memory rate limits reset on restart and do not share state across workers; acceptable for the single-process prototype and noted for Phase 12.

## ADR-023 — Phase 4 scheme configuration, rules engine and catalogue implementation conventions
- **Status:** `[Accepted]` (28 Dec 2026; implemented and verified)
- **Context:** Design docs 02/04/05/08 and ADR-004/015/021 define the scheme configuration model; implementation needed concrete schema, validation and UI choices that later phases (applications, documents, workflow) depend on.
- **Decision:**
  - **Schema/migration:** Alembic `0002_scheme_config` adds `scheme_rules` (eligibility + renewal rule sets in one table keyed by `rule_set`), `form_fields`, `document_requirements`, `benefit_components`, `workflow_definitions`, `workflow_stages`, `workflow_transitions`; `scheme_versions` gains `guideline_url`, `source_notes`, `created_by`, `activated_at`, `retired_at`; partial unique indexes enforce one `active` version per scheme + academic year and unique `(scheme, academic_year, version_label)`. Rule severity adds `exception`; rule outcomes/failure results add `not_applicable` (used for PM008 / NF016 conditional-not-applicable rows); aggregate outcomes count only `mandatory`/`conditional` rules.
  - **Rules engine (`backend/app/engines/rules/`, pure Python, no FastAPI/SQLAlchemy):** `evaluate_rule_set` → `ELIGIBLE`/`NOT_ELIGIBLE`/`MANUAL_REVIEW_REQUIRED`/`INCOMPLETE_INFORMATION` (precedence FAIL > MANUAL_REVIEW > MISSING_INFORMATION; missing data never auto-fails); `calculate_benefits` → `BenefitCalculation` with `simulation_only=True` and only additive fixed kinds (`per_month_fixed`, `per_year_fixed`) contributing to `simulated_total` (ADR-021), conditional `applies_to` unknown → `not_evaluated`; `evaluate_document_completeness` → non-blocking `needs_attention` for unreadable/wrong-type/manual-review slots, blocking only MISSING/INVALID on mandatory or condition-true conditional slots, never auto-reject. Research-domain operators added: `equals_sum_of`, `equals_field`, `valid_for_class_IX_and_X`, `valid_for_class_X`, `verified`, `verified_or_not_yet_processed`; `MISSING`-aware/no-expected-value operator sets declared explicitly. Derived facts follow OQ-10 (tribe listing never inferred; returns `MISSING` unless the resolver supplies a boolean), guardian-status-aware family income, orphan-under-guardian flag, age on 1 August from DOB + academic year, `bank_ready`, and remaining course tenure.
  - **Config bundles and seeding:** canonical JSON bundles in `backend/app/seed/configs/` are generated/maintained by `backend/scripts/build_scheme_configs.py` from the existing research files without modifying them (`pre_matric_2025_26.json`, `post_matric_2025_26.json`, `nfst_2026_27.json`). `python -m app.seed` remains idempotent and additionally loads these three active versions: Pre-Matric 26 rules / 9 doc slots / 6 benefits / 21 fields / 5 stages / 12 transitions (guideline 2022-10-17, effective from 2022-10-17); Post-Matric 19 / 9 / 13 / 24 / 5 / 12 (guideline 2023-03-15, effective from 2022-04-01, prose rules normalised as `PMT001`–`PMT010` / `PMTR001`–`PMTR009` with OQ-12 notes); NFST 26 / 19 / 8 / 26 / 5 / 12 (guideline date not printed → `null`, effective from 2026-04-01). Top Class and NOS stay `research_pending` with no rules/rates (OQ-21). Guideline dates/URLs are never invented; academic-year applicability is recorded per version (OQ-01/OQ-02 remain open).
  - **Shared validation:** the seed validators in `app/seed/scheme_config.py` are reused by the admin API (rule DSL/operator/expected value/source reference, choice-field options, conditional document condition, additive/non-additive benefit kinds, workflow stages/terminal `APPROVED`+`REJECTED`/review stages/actions/officer role codes). API errors map to 422 `VALIDATION_ERROR` with `details:[{field, issue}]`.
  - **Versioning and immutability:** every scheme version is `draft → active → retired`; configuration rows (rules, form fields, document requirements, benefit components, workflow) can be created/edited/deactivated only while the parent version is `draft` (409 `INVALID_STATE` otherwise; DELETE deactivates `is_active=false`, PATCH `{is_active:true}` reactivates). Active and retired versions are read-only snapshots. Clicking/creating a new draft (`POST /admin/schemes/{id}/versions`) may clone an existing version of the same scheme (metadata + all children). Activation validates, retires any previous active version for the same scheme + year first, and is audited; applications bound to older versions are never modified. Every row creation, update, deactivation/reactivation, workflow replacement and version transition is audited (`scheme.created/updated`, `scheme_version.created/updated/activated/retired`, `scheme_rule.*`, `scheme_form_field.*`, `scheme_document_requirement.*`, `scheme_benefit_component.*`, `scheme_workflow.replaced`).
  - **Public vs authenticated projections:** public catalogue/detail endpoints expose only sanitised summaries (no operators, expected values, `applies_when`, conditions, messages); `research_pending`/inactive schemes return `{code, name, status, catalogue_note}` only and 409 `SCHEME_NOT_OPEN` on config/checklist. Student config is STUDENT-only; document checklist is STUDENT + officer roles (not ADMIN); all admin endpoints require `admin:schemes` and live under `/admin`.
  - **Admin UI editing:** Phase 4 admin screens (`/admin/schemes`, `/admin/schemes/:id`, `/admin/schemes/:id/versions/:versionId` with tabs Details/Rules/Form fields/Documents/Benefits/Workflow) edit draft rows through schema-shaped JSON modals with templates, client-side JSON parsing and inline server validation errors; activation/retirement use explicit confirmation modals and render server validation details. Richer per-field rule/workflow builders are deferred to the Phase 11 frontend polish, and the JSON modals remain for complex condition/applies_when payloads.
- **Consequences:** Later phases read configuration exclusively from these versioned tables/APIs (no hard-coded rules/rates in UI). Policy gaps (OQ-01/02/05/06/07/10/12) remain explicitly recorded as manual-review or reference-only choices; Post-Matric normalised rules and unresolved NFST conflicts still need team/Guide research verification before claiming currency for 2026-27. Postgres partial unique indexes are relied on for one-active-version integrity (SQLite tests exercise the same service logic). Any future new endpoint must be appended to `docs/design/03-api-contract.md` in the same commit.

## ADR-024 — Session families, trusted proxy and corrected scheme versions
- **Status:** `[Accepted]` (29 Dec 2026). Amends ADR-022 and ADR-023.
- **Context:** The takeover audit found that two open tabs signed the user out, all visitors shared one limit behind nginx, and corrected scheme bundles had no safe way to reach an existing database.
- **Decision:**
  - **Session family:** every refresh token carries a `family_id` (migration `0003`). A token presented again within `REFRESH_REUSE_GRACE_SECONDS` (10) of its rotation gets its own new token in the same family. After that window, reuse returns 401 and revokes. Logout revokes the whole family and ends the window.
  - **Visitor address:** `X-Forwarded-For` is read only when the direct peer is in `TRUSTED_PROXIES`, walking from the right. Compose gives nginx a fixed address for this.
  - **Reset token in responses:** only in development, with `DEV_EXPOSE_RESET_TOKEN=true`, for student-only accounts.
  - **Production start-up:** refuses sample or trivial `JWT_SECRET` values and `COOKIE_SECURE=false`.
  - **Corrected bundles:** ship under a new version label. The seed replaces only a version it created itself; if an administrator has managed that year, the new one arrives as a draft.
  - **Active schemes:** a scheme needs an active version to be active, and its only active version cannot be retired.
- **Consequences:** a stolen refresh token could be used once within the 10-second window without detection; accepted for usability. Other proxies in front of nginx must be added to `TRUSTED_PROXIES`.

## ADR-025 — Applications: snapshots, numbering and who answers a condition
- **Status:** `[Accepted]` (29 Dec 2026).
- **Decision:**
  - **Unmet rules never block submission.** The student is warned and an officer decides. Only missing answers block it.
  - **Snapshots:** each submission stores answers, profile and the raw rule result. Submitted applications are shown from the snapshot.
  - **Student view of a result:** says who acts next (student, document or officer) and leaves out operators, expected values and `policy_sources`.
  - **Inputs:** a missing registry or officer fact becomes "an officer checks this", never a failure. `application.processing_state` is the home State. Only the profile fields a scheme's own rules read are required, so NFST never asks for income.
  - **Versions:** a draft follows the active version. If it changed, submission returns 409 `SCHEME_UPDATED` once so the student reviews it. Submitted applications keep their version.
  - **Integrity:** a partial unique index allows one live application; `row_version` stops lost updates; a locked counter row issues numbers.
  - **Privacy:** only the last four bank digits are accepted, and text that looks like an Aadhaar number is refused. Another student's id returns 404. Audit rows hold field names, not values.
  - **Withdrawal** follows `workflow_definitions.student_withdrawal` (OQ-27).
- **Consequences:** status stays `SUBMITTED` until Phases 8 and 9 move it on.

## ADR-026 — Documents: checks, versions, access and reuse
- **Status:** `[Accepted]` (29 Dec 2026). Implements ADR-006 for DOC-01 to DOC-10 except the officer viewer (DOC-08, Phase 9).
- **Decision:**
  - **The file's own content decides its type**, never the browser's claim. Images are fully decoded with Pillow (60 megapixels at most) and PDFs opened with pypdf. Damaged, empty, locked and mismatched files are refused and not kept.
  - **Storage:** random names under `STORAGE_ROOT`, behind `StorageService`. Files are reachable only through the API, which checks access and the SHA-256 each time.
  - **Versions:** a replacement keeps the earlier file. Removing a document from an unsubmitted draft deletes its files. Submitted files cannot be changed.
  - **Submission needs every required document.** File contents are not judged until Phase 8. The snapshot stores each document's version and checksum.
  - **Staff see submitted files only.** Anything replaced or no longer needed before submission stays with the student. An officer needs an assignment in force that covers the application, at any stage.
  - **The same file used twice is reported, not refused**, because one scan can hold two certificates.
  - **Reuse at renewal** is a setting on the document (`carry_forward`), on only for the Pre-Matric income certificate (rules PM009 and PMR007). The renewal gets its own copy.
  - **Privacy:** students are told to use made-up documents only. A 12-digit number in a filename is masked.
- **Consequences:** no virus scan. A photo's hidden data, such as location, is kept with the original file. Uploading a real document cannot be prevented by software alone.

## ADR-027 — Synthetic documents follow the real layouts but can't pass as real
- **Status:** `[Accepted]` (29 Dec 2026). Implements ADR-007, ADR-008 and SYN-01 to SYN-08 for four document types.
- **Decision:**
  - **Realistic where the software reads:** field names, order, wording and layout follow the owner's samples, in Telugu and English where the original is.
  - **Unmistakable for a person:** banner and marks on every page, numbers that can't exist, cartoon photos, placeholder emblems, stamps, signatures and codes, reserved test web addresses. The marks are part of the drawing code, with no option to remove them.
  - **One applicant, four documents.** Problems are written into the data, and expected rule results come from the project's own rules engine.
  - **Zerox copies** sit beside their colour original, share its applicant and split, and carry the same marks.
  - **Effects keep positions:** each file records its effects and the position of every field after them.
  - **The set stays out of Git** (about 250 MB) and is recreated from a fixed seed. Fonts are bundled so every machine draws the same page.
- **Consequences:** results on this set must be reported as synthetic. The marks may influence a classifier, so Phase 8 must test with them masked.

## ADR-028 — Signature verification is an advisory check on pages the student signs
- **Status:** `[Accepted as a plan]` (29 Dec 2026). The owner approved adding it after Review 0. Not built. The method is chosen after the team's tests.
- **Decision:**
  - Compare the student's signature with samples given earlier, using a Siamese CNN such as SigNet unless testing finds something better.
  - It does not apply to certificates signed by an issuing officer, and a match is never shown as proof that a certificate is genuine.
  - A difference goes to an officer. It never rejects a student.
  - Samples need separate consent, are encrypted, are seen only by the student and the assigned officer when there is a finding, and are deleted when consent is withdrawn. Refusing has no effect on the application.
- **Test data:** invented signatures and signed pages were added to the synthetic set on 29 Dec 2026. They test the flow and compare methods, not real accuracy.
- **Consequences:** needs a page signed by the student (OQ-28) and public signature sets for training, which is a limited exception to ADR-007. Expected accuracy on Indian scripts is well below the figures for CEDAR.

## ADR-029 — Published demo accounts, created automatically in development
- **Status:** `[Accepted]` (30 Dec 2026, owner's decision). Replaces the manual seed step of Phase 3.
- **Decision:** the API container runs `python -m app.seed --startup`. In development it adds missing reference data and the fictional demo accounts, with passwords published in the code unless `.env` sets others. Existing accounts are never changed.
- **Limits:** nothing is created in production, and the API refuses to start there while an `@example.test` account has a published password. The website listens on `127.0.0.1` unless `FRONTEND_BIND` says otherwise.
- **Consequences:** anyone who can reach a development copy can sign in as administrator. Never put a development copy on the internet.
