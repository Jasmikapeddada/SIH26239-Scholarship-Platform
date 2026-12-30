# SIH26239 — Requirements Specification (Phase 0 Baseline)

> **Status:** Phase 0 baseline derived from the project knowledge base, scheme research in the repository, Review 0 material and reference recordings.
> **Notation:** `[Official]` official guideline rule; `[Decision]` team decision; `[Proposed]` requirement proposed here for Phase 1 confirmation; `[Pending verification]` depends on unresolved policy/data.
> **Priority:** M = must have for final demonstration; S = should have; C = could have if time permits.
> **Verification:** every requirement must be traceable to at least one automated test, documented manual test, or evaluation result before it is marked implemented.

---

## 1. Scope

### 1.1 In scope

- One web platform covering **five MoTA schemes** in scope: Pre-Matric, Post-Matric, Top Class, NFST, NOS; deeper implementation for the priority schemes Post-Matric, Top Class and NFST `[Decision]`.
- Configurable scheme data: eligibility rules, renewal rules, required/conditional documents, financial benefit components, workflow stages and officer role permissions.
- Student, Institution Officer, District/State Officer, Central/Scheme Officer (incl. NFST Ministry/Committee roles), Administrator portals with RBAC.
- AI-assisted document intelligence pipeline (OpenCV, classification, OCR, extraction, cross-document comparison, explanation report).
- Synthetic data generation and evaluation subsystem.
- Simulated sanction and payment processing.
- Audit logging, notifications, status tracking, reporting/analytics.
- Integration-ready interfaces with mock adapters (manual upload, mock DigiLocker, simulated payment).

### 1.2 Out of scope / non-goals

- Real government portal/API integration, real Aadhaar authentication, real DigiLocker, real NSP/PFMS/treasury/bank calls, real money transfer.
- Storing real student personal, Aadhaar, biometric or bank data; collecting real documents.
- Certificate authenticity/forgery detection or any automatic approval/rejection decision.
- Official government branding or claims of government affiliation.
- Native mobile apps, offline apps, multi-tenant SaaS, microservices.
- Replacing or reproducing CAP, NSP, Jnanabhumi or any other portal.

### 1.3 Assumptions

- Development and demonstration use synthetic applicants, institutions, officers, documents and payments only.
- PostgreSQL is the primary database. Local file storage is used initially behind a storage interface.
- AI processing can run locally in the prototype; heavy models are optional.
- Scheme rules will be loaded from versioned configuration derived from repository research; missing schemes (Top Class, NOS) must not be populated with invented values.

---

## 2. User roles and permissions (RBAC)

| Role code (proposed) | Role | Scope of access |
|---|---|---|
| `STUDENT` | Student / Scholar | Own profile and own applications/documents/notifications only |
| `INSTITUTION_OFFICER` | Institution Nodal Officer (incl. NFST Verification Officer / Maker / Checker as configured) | Applications assigned to own institution, for schemes covered by active assignment |
| `DISTRICT_OFFICER` | District Nodal Officer (where configured) | Applications in assigned district/jurisdiction |
| `STATE_OFFICER` | State/UT Nodal Officer (where configured) | Applications for assigned domicile State/UT and scheme |
| `CENTRAL_OFFICER` | Ministry / Scheme Officer (where configured) | Applications at Ministry scrutiny stage for assigned scheme |
| `SELECTION_COMMITTEE` | NFST Selection Committee (where configured) | NFST provisional selection stage only |
| `ADMIN` | System Administrator | Configuration, user/role management, registries, monitoring, audit, reports; no silent alteration of decisions |
| `SYSTEM` (internal) | AI processing / payment simulation jobs | Internal service actions only, always recorded with actor = system job |

### 2.1 Access control requirements

- **AUTH-01 (M)** `[Proposed]` Registration, login, logout, password reset/change flows; unique email + mobile per account (synthetic values); account status (active/disabled/locked).
- **AUTH-02 (M)** Passwords stored only as strong adaptive hashes (e.g., Argon2id or bcrypt); password policy enforced; never logged or returned.
- **AUTH-03 (M)** Authenticated sessions via signed tokens with expiry; secure handling in frontend; logout invalidates refresh/session.
- **AUTH-04 (M)** Every protected API endpoint enforces authentication and role permission on the **backend**; unauthorised role → 403; unauthenticated → 401.
- **AUTH-05 (M)** Ownership checks: students can only read/modify their own profile, applications, documents, notifications (IDOR tests mandatory).
- **AUTH-06 (M)** Officer assignment checks: officer can access only applications matching an **active** assignment (role + scheme + institution/district/state + effective dates); otherwise 403.
- **AUTH-07 (M)** Rate limiting on login, registration, password reset and other sensitive endpoints; generic error messages on failed login.
- **AUTH-08 (S)** Security headers, strict CORS allow-list, request size limits, structured error handling that does not leak internals.
- **AUTH-09 (M)** No secrets in code/repo; all configuration via environment variables; `.env.example` only.
- **AUTH-10 (M)** Every security-sensitive action (login failure patterns, role changes, assignments, rule/scheme changes, reviews, document access/download, payment simulations) written to audit log with actor, timestamp, entity, action, before/after where relevant.

---

## 3. Functional requirements

### 3.1 Public site (`PUB`)

- **PUB-01 (M)** Landing page explaining the platform, its advisory/simulated nature, and the five schemes; clear disclaimer that it is an academic prototype, not a government portal.
- **PUB-02 (M)** Public pages for schemes list, scheme details (eligibility, documents, benefits, workflow summary, currentness/verification status), how to apply, FAQ, about, help/contact.
- **PUB-03 (M)** Student registration/login pages and officer login page (no self-registration for officers).
- **PUB-04 (S)** Accessibility (labels, focus states, keyboard nav, colour contrast) and responsive layout.
- **PUB-05 (M)** No placeholder/lorem content in delivered pages.

### 3.2 Student portal (`STU`)

- **STU-01 (M)** Dashboard showing student ID, profile completeness, own applications with separate application status and payment status, pending correction requests and notifications.
- **STU-02 (M)** Profile management: personal details (name, DOB, gender as needed, contact, domicile State/UT, category, tribe, disability status only where relevant), family/income structure, academic history; validation; masked synthetic identifier (no real Aadhaar, no full bank numbers).
- **STU-03 (M)** Scheme discovery: list only active schemes for the selected academic year, with eligibility summary and document checklist.
- **STU-04 (M)** Eligibility pre-check: runs rules engine on profile data; shows per-condition result (pass / fail / missing information / manual review / not applicable) with reason; clearly labelled preliminary, not government approval.
- **STU-05 (M)** Create application (fresh/renewal) for a scheme and academic year; generate unique Application ID on submission (draft has its own ID); prevent duplicate invalid fresh applications; draft autosave/update.
- **STU-06 (M)** Render scheme-specific form fields from configuration (not bespoke hard-coded forms per scheme); client + server validation.
- **STU-07 (M)** Document upload per required document slot; supported formats and size limits from config; upload progress; replacement before submission; validation errors explained.
- **STU-08 (M)** Application preview and declaration before final submission; submission blocked only when mandatory information/documents are missing or invalid per configured policy, with clear list of what is missing; submission allowed with warnings where policy says officer review (e.g., possible mismatch) is acceptable.
- **STU-09 (M)** Application tracking: status timeline with stage, timestamp, actor role (not sensitive personal data), remarks; distinguish application status, document/AI verification status, and payment status.
- **STU-10 (M)** Correction response: view officer/AI correction requests, edit allowed fields or replace requested documents, resubmit; history preserved; resubmission triggers reprocessing and returns to the configured stage.
- **STU-11 (M)** Notifications list with read/unread state; notification generated on submission, AI result ready, correction request, stage change, final decision, payment status change.
- **STU-12 (M)** Payment view: simulated sanction amount, payment status, fictional transaction reference, date; clear “simulated” label.
- **STU-13 (S)** Download/print application summary (PDF) with synthetic disclaimer.
- **STU-14 (M)** Student cannot access another student’s records by changing IDs/URLs.
- **STU-15 (S)** `[Proposed]` After separate consent (a parent or guardian for students under 18), a student can give 3 to 5 signature samples, view, replace and delete them. Refusing never affects the application (`docs/design/10-signature-verification-design.md`).

### 3.3 Scheme, rule and document configuration (`CFG`)

- **CFG-01 (M)** Schemes stored as data with: code/ID, name, description, academic level, scheme type, objective, academic year applicability, guideline reference/date, status (active/inactive/draft), workflow binding, benefit config.
- **CFG-02 (M)** Academic-year/version support: a scheme version applies to an academic year; rules/benefits have effective dates/versions; old applications keep the version they were evaluated under.
- **CFG-03 (M)** Eligibility rules stored in DB (seeded from repository JSON) with: rule identifier, scheme/version, rule name, category, field/condition, operator, expected value, severity, failure result, messages, source reference (document/section/page), notes, active flag.
- **CFG-04 (M)** Rule engine supports operators needed by research: `equals`, `in`, `less_than`, `less_than_or_equal`, `greater_than_or_equal`, `not_evaluated`, boolean, numeric, sum-of-parents, range/age-by-date; extendable via registry.
- **CFG-05 (M)** Rule evaluation returns one of: `PASS`, `FAIL`, `MISSING_INFORMATION` / `INCOMPLETE`, `MANUAL_REVIEW` (incl. conflicting information), `NOT_APPLICABLE`; each with reason message and source reference.
- **CFG-06 (M)** Missing information never becomes an automatic ineligibility (`FAIL`) unless the rule explicitly defines it; default is `MISSING_INFORMATION`/`MANUAL_REVIEW` `[Decision]`.
- **CFG-07 (M)** Exceptions supported as data: orphan supported by guardian (income rule not applicable, subject to officer verification), disability certificate/allowance as conditional benefit, one-parent income, both-parents combined income; do not auto-apply/auto-reject.
- **CFG-08 (M)** Renewal rules stored separately and evaluated only for renewal applications, with their own outcomes/messages.
- **CFG-09 (M)** Required documents stored per scheme, application type (fresh/renewal), and condition (mandatory / conditional on declared circumstances / informational / State-specific) with accepted formats, expected fields, validation policy, source and notes.
- **CFG-10 (M)** Document completeness check: missing mandatory docs, missing conditional docs only if condition applies, wrong-type/readability/AI flags, duplicate detection; results distinguish complete / incomplete / resubmission / manual review.
- **CFG-11 (M)** Workflow configuration: ordered stages per scheme, allowed roles per stage, allowed actions/transitions, conditions, and next-stage rules; distinct configs for Pre-Matric/Post-Matric, Top Class, NFST and NOS (the latter two `[Pending verification]` details; placeholders only if explicitly marked unverified and disabled for production demo until researched).
- **CFG-12 (M)** Financial benefit configuration per scheme: component, recipient type (day scholar/hosteller, group, JRF/SRF etc.), rate, months, annual amount, conditions, effective date/source; used for simulated calculations only.
- **CFG-13 (M)** Admin UI/API to view and edit config with validation, audit logging and version history; edits must not alter past evaluations/applications.
- **CFG-14 (M)** Seed mechanism idempotent and reproducible from repository data; records provenance.

### 3.4 Eligibility and rules engine (`ELIG`)

- **ELIG-01 (M)** Independent Python module (no web framework dependency) that takes scheme version + structured applicant/document data and returns structured rule results.
- **ELIG-02 (M)** Evaluates Pre-Matric 16 rules, NFST 16 rules and Post-Matric conditions imported from research; mechanics general for Top Class/NOS once rules exist.
- **ELIG-03 (M)** Preliminary eligibility summary combines results: provisionally eligible / not eligible under verified condition(s) / incomplete information / manual review required — never a final sanction decision.
- **ELIG-04 (M)** Conflicting information between declared data and extracted fields is flagged `MANUAL_REVIEW`, not auto-rejected.
- **ELIG-05 (M)** Rule evaluation results are persisted with rule version, inputs summary (no sensitive raw values beyond necessary), result, message, timestamp.
- **ELIG-06 (M)** Unit tests cover the repository test cases for the three researched schemes (eligible/ineligible/incomplete/mismatch) and special cases (orphan exception, conditional disability, low confidence, spelling variation, missing field).

### 3.5 Application lifecycle (`APP`)

- **APP-01 (M)** Application fields: application ID, student, scheme version, academic year, fresh/renewal, institution, course/class, status, substatus fields, timestamps, current stage/assignee, submitted snapshot reference.
- **APP-02 (M)** Unique human-readable Application ID generated on submission, with scheme prefix and year (format finalized in Phase 1); uniqueness enforced by DB.
- **APP-03 (M)** Draft can be saved/updated/deleted by owner before submission; drafts not visible to officers.
- **APP-04 (M)** On submit: validate required fields/docs per scheme; create immutable submission snapshot (form data + document list); set status SUBMITTED; create notification; enqueue AI processing job; create initial status history record.
- **APP-05 (M)** Application state machine validated server-side (allowed transitions only) and configured per scheme; every transition writes history row (from, to, actor, role, timestamp, remarks, reason, linked review/document/job).
- **APP-06 (M)** Application status and payment status are separate fields/histories; approval does not mark payment complete.
- **APP-07 (M)** Students may withdraw a draft or submitted application only if the configured workflow allows; withdrawal recorded.
- **APP-08 (M)** Post-submission edits allowed only via the correction workflow; every resubmission creates a new snapshot/revision (original retained).
- **APP-09 (M)** Duplicate rule: same student + scheme + academic year + application type should not create multiple active applications (configurable); second attempt requires renewal/withdrawal or admin resolution.

### 3.6 Document management (`DOC`)

- **DOC-01 (M)** Upload endpoint per application/document slot; ownership and application status checks.
- **DOC-02 (M)** Validation: extension allow-list (PDF/JPG/JPEG/PNG per config), MIME sniffing / magic bytes, size limit, non-empty, openability, image decode; reject with clear error without storing invalid content permanently.
- **DOC-03 (M)** Safe storage: random generated storage key under a controlled root, original filename stored as metadata only; path traversal impossible; no public URL.
- **DOC-04 (M)** Store metadata: document id, application, slot/document type, original filename, stored key, MIME, size, SHA-256 checksum, upload time, uploader, status, version, whether original/processed.
- **DOC-05 (M)** Duplicate detection by checksum within application (and flag cross-application duplicates only in admin analytics where appropriate); same file in two slots flagged for review.
- **DOC-06 (M)** Replacement/correction creates new document version; superseded versions retained for audit; AI reprocesses changed files only.
- **DOC-07 (M)** Authorised download/preview endpoint: student owner, assigned officers, admin (audit-logged); inline preview for images/PDF where safe (`Content-Disposition`, no-sniff); no direct static path exposure.
- **DOC-08 (M)** Document viewer in officer UI shows original alongside extracted fields and page/region where available.
- **DOC-09 (M)** Storage behind `StorageService` interface with local implementation; cloud adapter replaceable later.
- **DOC-10 (M)** Tests: wrong extension/MIME, oversized, corrupted, empty, duplicate, unauthorized access.

### 3.7 AI-assisted document intelligence (`AI`)

- **AI-01 (M)** Separate Python package/modules: `preprocessing`, `classification`, `ocr`, `extraction`, `matching`, `eligibility` (integration), `reporting`, `evaluation`, `common`, with stable interfaces and version metadata.
- **AI-02 (M)** Preprocessing (OpenCV): validate image, resize with aspect ratio, grayscale, denoise, contrast/illumination correction, deskew, threshold/binarization, orientation as needed; strategy chosen from measured image quality; original preserved; processed image stored separately; heuristics documented.
- **AI-03 (M)** Document classification: train and compare at least TF-IDF + Naive Bayes and TF-IDF + Linear SVM (plus optional alternatives if justified); select on validation metrics; report accuracy, macro precision/recall/F1, confusion matrix on applicant-level held-out test split; persist model + vectorizer + label mapping + version.
- **AI-04 (M)** OCR: benchmark available engines (PaddleOCR primary; Tesseract and/or EasyOCR where feasible) on the same evaluation set; record CER/WER, runtime, installation constraints, language support; select with justification; confidence thresholds calibrated on validation data.
- **AI-05 (M)** OCR output stores raw text, normalised text, confidence (calibrated or clearly marked per-engine), word positions where supported, engine/version, errors/unreadable regions.
- **AI-06 (M)** Field extraction: document-type-specific regex/label-based parsers plus normalisation; optional NER only where it demonstrably helps; each extracted field stores name, value, source document, page/region, confidence, method, validation status; field-level accuracy metrics.
- **AI-07 (M)** Cross-document matching for name, DOB, institution, course, academic year, income, community/tribe, certificate details where present; normalisation (case, titles, initials, spacing, dates, amounts, common spelling variants); exact/Levenshtein/Jaro-Winkler/token similarity; labels `MATCH`, `POSSIBLE_MISMATCH`, `AMBIGUOUS/MANUAL_REVIEW`; never auto-reject; thresholds calibrated and documented.
- **AI-08 (M)** Completeness and eligibility integration: map extracted fields to rule inputs; declared vs extracted discrepancies flagged; report missing fields/doc and unreadable regions.
- **AI-09 (M)** Verification report JSON (and UI rendering) containing: application ID, scheme/version, document list, predicted class + confidence vs expected upload type, OCR status, extracted fields + confidence, quality issues, cross-document comparison results, eligibility rule results, missing docs/fields, detected inconsistencies, manual-review recommendations, processing metadata/versions/timestamps. Every finding has an explanation/reason.
- **AI-10 (M)** Pipeline runs asynchronously: submission updates status to AI_PROCESSING and enqueues a job; worker updates job progress/status (QUEUED, RUNNING, COMPLETED, FAILED, NEEDS_REUPLOAD); failure isolated per document; application never blocked indefinitely; retry supported.
- **AI-11 (M)** AI results are advisory; no automatic application approval/rejection or certificate authenticity claim; UI labels uncertainty and requires human review.
- **AI-12 (M)** Evaluation module produces a metrics report on the synthetic test split: classification metrics/confusion matrix, OCR CER/WER, field extraction P/R, matching P/R/false-match rate, rule-engine pass rate, processing time; report dataset size, seed, versions and limitations honestly.
- **AI-13 (S)** Model/pipeline version records stored (model registry table) and referenced by reports/jobs; re-running evaluation is reproducible.
- **AI-14 (S)** `[Proposed]` Compare the student's signature on a page the student signs with their stored samples (proposed: Siamese CNN, chosen after team testing). Report false acceptance, false rejection and equal error rates. The result goes to an officer, never decides, and is never shown as proof that a certificate is genuine. Certificates signed by an issuing officer are outside this check.

### 3.8 Officer workflow (`OFF`)

- **OFF-01 (M)** Officer dashboard: counts and queues for assigned applications by stage, scheme, status, age; quick filters; no access to unassigned data.
- **OFF-02 (M)** Queue list: application ID, student name (synthetic), scheme, academic year, institution, application type, submitted date, AI flags summary, stage/status; filter/sort/paginate server-side.
- **OFF-03 (M)** Application detail: student/profile data, application form data, institution/course, document viewer, AI verification report (findings grouped, confidence, evidence), rule results, previous reviews/comments, timeline.
- **OFF-04 (M)** Review actions configurable per role/stage: verify & forward, request correction (reason required, itemized fields/documents), raise query/remark, recommend approval/rejection (where permitted), reject with reason, approve/sanction (final role only); each action server-authorized and audited.
- **OFF-05 (M)** Correction request creates structured items visible to student; application status becomes CORRECTION_REQUIRED (or configured); on resubmission returns to configured stage (typically the one that returned it or institution stage per config).
- **OFF-06 (M)** Officer can annotate/override an AI flag only with a reason; override recorded alongside AI finding (AI finding retained unaltered).
- **OFF-07 (M)** Routing engine assigns initial stage/queue on submission and next stage/assignee on transition using scheme workflow + institution + domicile State + district + active officer assignments; missing assignment sends to admin/unassigned queue with alert (never silently misrouted).
- **OFF-08 (M)** Jurisdiction rules: Pre-Matric/Post-Matric routed using institution officer for institution stage and **student domicile State** for State-level authority (not institution location); NFST via university/Institute Nodal & Verification Officer then Ministry; NOS Ministry-managed (details `[Pending verification]`).
- **OFF-09 (M)** Application timeline/history complete and immutable (append-only); admin cannot silently modify; correction of errors via audited action only.
- **OFF-10 (M)** Officer reports: workload/pending counts per stage/scheme/district; processing time; AI flag frequency (de-identified aggregate).

### 3.9 Administration (`ADM`)

- **ADM-01 (M)** User management: list/search/create/disable students; create officer accounts only with role, institution/jurisdiction scope and effective dates; no public officer self-registration.
- **ADM-02 (M)** Institution registry management with provenance: scheme, code type (UDISE/AISHE/APSCHE etc.), official code, name, type, district, State, recognition/approval status, academic year, source URL, verification status (`verified_eligible`, `pending_verification`, `not_eligible`, `not_enough_evidence`), notes.
- **ADM-03 (M)** Officer assignment management (institution, district, state, ministry/committee roles) with scheme, scope, appointment/authorisation reference, effective-from/to, status, audit history; deactivation preserves history.
- **ADM-04 (M)** Scheme/rule/document/workflow/benefit configuration screens (see CFG) with validation, versioning, audit.
- **ADM-05 (M)** Application monitoring: all applications with filters, status, current assignment, AI job status, flags; admin can view details read-only and take only permitted recovery actions (e.g., reassign queue) with audit.
- **ADM-06 (M)** Simulated payment monitoring: sanctions, transactions, statuses, retry simulation; create test scenarios for success/failure.
- **ADM-07 (M)** Audit log viewer with filters (actor, action, entity, date) and export; logs exclude secrets and unnecessary sensitive values.
- **ADM-08 (S)** System settings: academic year active, upload limits/formats, AI thresholds, integration flags (all mock/simulated default), maintenance announcements.
- **ADM-09 (S)** Analytics dashboard: counts by scheme/status/stage/district/institution; common deficiency reasons; AI confidence distribution; turnaround; no personal data exposure beyond admin need.

### 3.10 Simulated financial processing (`FIN`)

- **FIN-01 (M)** Sanction record created only for approved applications (idempotent per application/version) with scheme benefit breakdown computed from configuration (e.g., day scholar/hosteller, group, months, disability allowance where verified) and labelled SIMULATED.
- **FIN-02 (M)** Simulated payment provider interface with methods to initiate/query/retry payment; local implementation creates fictional transaction reference (e.g., `SIMTXN-...`).
- **FIN-03 (M)** Payment statuses: `PENDING`, `PROCESSING`, `SUCCESS`, `FAILED`, `RETURNED` (simulation only); separate from application status; history rows with timestamps and reason.
- **FIN-04 (M)** Deterministic test scenarios for success/failure/returned, configurable in admin/demo fixture; failed payment can be retried (new attempt, history retained).
- **FIN-05 (M)** Student and officer/admin views of sanction/payment details; no real bank/account/DBT data; masked synthetic payment identifier.
- **FIN-06 (M)** No payment initiation possible before approval; no real external calls; tests assert this.

### 3.11 Notifications, audit and reports (`NOT`, `AUD`, `REP`)

- **NOT-01 (M)** In-app notifications generated for key events (submission, AI completed/failed, correction requested, forwarded, decision, payment status change); per-user read state; stored idempotently.
- **NOT-02 (S)** Email/SMS channel abstraction with console/mock adapter only (no real sending unless configured); disabled by default.
- **AUD-01 (M)** Append-only audit log: actor (user/system), action type, entity type/id, timestamp, IP/user-agent where appropriate, summary of change; no passwords/tokens/full sensitive identifiers.
- **AUD-02 (M)** Audit entries for: auth events (login, logout, failures), role/assignment changes, scheme/rule/config changes, application status transitions, document upload/download, AI job runs, review actions, payment simulations, admin overrides.
- **REP-01 (M)** Student/officer/admin reports as listed above; CSV/JSON export for admin tables where useful.

### 3.12 Future integrations (`INT`)

- **INT-01 (M)** Integration configuration table/flags (provider name, mode: `manual` / `mock` / `live`, enabled, settings) with mock-only defaults; UI clearly shows simulated mode.
- **INT-02 (M)** `DocumentProvider` interface with `ManualUploadProvider` (default) and `MockDigiLockerProvider` (demo; clearly labelled, returns synthetic document metadata only, no network calls).
- **INT-03 (S)** `PaymentProvider`, `IdentityVerificationProvider`, `InstitutionRegistryProvider` interfaces with simulated/mock implementations and explicit `UnavailableIntegrationError` for live mode without credentials.
- **INT-04 (M)** No hard-coded credentials/tokens; real adapters never enabled by default; docs explain how a future authorised integration would be plugged in.

### 3.13 Synthetic data subsystem (`SYN`)

- **SYN-01 (M)** Deterministic, seeded generator producing N synthetic applicants with scenarios distributed by configurable proportions: eligible, ineligible, incomplete, mismatched, boundary, renewal, wrong-document, OCR-degraded, duplicate, unreadable, manual-review.
- **SYN-02 (M)** Each applicant has unique synthetic ID and consistent ground truth across all documents; scenario-specific defects encoded in data (not just labels).
- **SYN-03 (M)** Document templates for each document class with visible watermark `SYNTHETIC — NOT VALID` and fictional values; no real identifiers/logos/seals/signatures/QR codes.
- **SYN-04 (M)** Configurable image-quality transformations (grayscale, blur, Gaussian noise, skew, brightness, uneven lighting, JPEG compression, crop, rotation, resolution variation) with ground truth preserved and transformation metadata recorded.
- **SYN-05 (M)** Applicant-level train/validation/test split before augmentation; no applicant crosses splits; split files and manifest saved; dataset version/seed/parameters recorded.
- **SYN-06 (M)** Outputs: documents, ground truth (applicant records, document manifest, field annotations, expected rule outcomes, expected matches/missing docs), splits, dataset summary; validated by consistency checks.
- **SYN-07 (M)** Existing NFST pilot generator is the starting point; fix known defects (see `docs/OPEN_QUESTIONS.md` OQ-15) and extend to other document classes needed by priority schemes without inventing official policy rules for scenario outcomes.
- **SYN-08 (M)** Synthetic data clearly labelled; documentation warns results do not prove real-world performance or fraud detection.

### 3.14 Cross-cutting workflow requirements

- **WF-01 (M)** End-to-end slice order: each feature is integrated frontend ↔ backend ↔ DB before being marked done; no fake data left in finished features.
- **WF-02 (M)** Status enums managed centrally; UI and backend consistent; historical labels preserved if labels change.
- **WF-03 (M)** Every sensitive action linked to an audit record and (where applicable) notification.
- **WF-04 (M)** Simulated operations visibly labelled `SIMULATED`/`DEMO` in UI and data.

---

## 4. Data requirements (high level)

The Phase 1 database design will normalize at least:

- **Identity & access:** users, roles, permissions, role_permissions, user_roles, refresh/session tokens (or server sessions), password reset tokens.
- **People:** student_profiles, officer_profiles, institutions, institution_programs/courses, jurisdictions, officer_assignments (with scheme + scope + effective dates + authorisation reference + status).
- **Scheme config:** schemes, scheme_versions (academic year/effective date/source/status), eligibility_rules, renewal_rules, document_requirements, benefit_components, workflow_definitions, workflow_stages, workflow_transitions, stage_role_permissions.
- **Applications:** applications, application_revisions/snapshots, application_form_responses (normalized or justified JSONB), status_history, correction_requests, correction_items, officer_reviews/remarks.
- **Documents & AI:** documents (versions, checksum, storage key), processing_jobs, ocr_results, extracted_fields, document_comparisons, verification_reports, verification_findings, model_versions, dataset_versions, evaluation_runs.
- **Finance:** sanctions, sanction_items, payment_transactions (simulated), payment_status_history.
- **System:** notifications, audit_logs, integration_configs/integration_records.

Rules: primary/foreign keys, unique constraints, indexes on lookups (application ID, student, status, assignment scope, checksum), timestamps (created/updated), status enums/controlled vocabularies, migrations via Alembic. Sensitive identifiers stored masked or synthetic only. Provenance fields (source, version, academic year) on scheme rules/documents/institutions.

---

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-SEC-01 | Backend authorization and ownership/assignment checks on every protected endpoint; negative tests required (IDOR, role escalation, cross-institution access). |
| NFR-SEC-02 | OWASP-aware input validation, ORM parameterisation, safe file handling, no path traversal, no secrets in repo/logs, secure headers/CORS. |
| NFR-SEC-03 | Passwords hashed; tokens/sessions expire; reset tokens single-use and time-limited; rate limits on auth endpoints. |
| NFR-PRIV-01 | Only synthetic/fictional personal data in dev/test/demo; no real Aadhaar/bank/OTP/biometric data; masked identifiers only; logs minimised. Exception: published research signature sets may be used to train and test AI-14, under their own terms and outside Git and the application (ADR-028). |
| NFR-PERF-01 | Typical API responses < 1 s locally for normal list/detail operations; lists paginated; uploads/processing asynchronous. |
| NFR-REL-01 | AI job failures do not corrupt application state; idempotent job/notification handling; clear error states and retry. |
| NFR-USE-01 | Professional, consistent, responsive UI; meaningful empty/loading/error/success states; clear status labels and timestamps; no dead buttons. |
| NFR-A11Y-01 | Accessible labels, keyboard navigation, focus management, sufficient contrast, semantic tables/forms. |
| NFR-MAINT-01 | TypeScript frontend, Python type hints, modular backend layers (api/services/repositories/workflows/integrations), reusable components, no giant files, tests for important logic. |
| NFR-PORT-01 | Reproducible setup on a new machine (README, `.env.example`, Docker Compose if used, migrations, seed scripts). |
| NFR-OBS-01 | Structured backend logging (no secrets/PII), health endpoint, audit trail. |
| NFR-DATA-01 | All decision-relevant data persisted in DB with provenance; no critical state only in browser/localStorage. |

---

## 6. Evaluation and quality requirements

- **E2E-01 (M)** Automated backend tests (pytest) for auth, RBAC, ownership, rules engine, applications, documents, AI integration, officer workflow, payments.
- **E2E-02 (M)** Frontend component tests (Vitest + React Testing Library) for key flows/components.
- **E2E-03 (M)** End-to-end tests (Playwright or equivalent) covering at minimum: student register → profile → pre-check → apply → upload → AI report → submit → institution officer review → correction loop → approval → simulated payment → student sees status; plus rejection and unauthorized-access checks.
- **E2E-04 (M)** Scheme scenarios tested for all five schemes: valid, invalid, incomplete, mismatch, manual-review, renewal; for Top Class/NOS use whatever verified rules exist by then (`[Pending verification]`).
- **E2E-05 (M)** AI evaluation report with measured metrics on the synthetic test split; no invented numbers; dataset/seed/version recorded.
- **E2E-06 (M)** Documented test report with pass/fail evidence and known limitations.
- **E2E-07 (M)** Performance and error-recovery checks (job failure, unreadable file, duplicate upload, wrong assignment) included in tests.

---

## 7. Acceptance criteria for the overall project

The project is complete for demonstration when:

1. All five schemes are represented via configuration with verified source data for their rules, documents, benefits and workflows (no invented policy values); priority schemes have deeper, tested workflows.
2. A student can register/login, manage profile, run preliminary eligibility, submit fresh or renewal application with scheme-specific form and documents, receive AI-assisted feedback, respond to corrections, track status and view decision and simulated payment.
3. Authorised officers see only assigned applications, can inspect documents and the AI report, record remarks/actions, and move applications through the correct scheme-specific route with a complete audit trail.
4. Administrators can manage users, officers, assignments, schemes, rules, documents, workflows, payments and audit logs through working screens backed by APIs.
5. AI pipeline runs independently and via backend jobs on synthetic documents, with real published evaluation metrics and an explainable report.
6. Synthetic dataset generator is reproducible and produces watermarked data with ground truth, applicant-level splits and scenario coverage.
7. Security tests (authentication, authorization, ownership, assignment, file upload) pass; no real personal data or secrets are present.
8. Automated unit/integration/E2E tests pass; setup instructions allow a new machine to run the system; documentation is complete and honest about simulated boundaries.
