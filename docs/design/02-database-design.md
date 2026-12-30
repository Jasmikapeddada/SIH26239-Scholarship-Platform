# 02 — Database Design

> Status: Phase 1 logical design (27 Dec 2026). Implemented incrementally by phase with Alembic migrations; only tables needed by the current phase are created then, but the target model is fixed here so migrations don't conflict. Physical details (exact index names, check constraint names) are settled in migration code.

## 1. Conventions

- PostgreSQL 16. All timestamps `TIMESTAMPTZ NOT NULL DEFAULT now()`; dates `DATE`.
- Primary keys: `UUID` (`uuid4` generated in Python) except append-only log/event tables which use `BIGINT GENERATED ALWAYS AS IDENTITY`.
- Enum-like columns: `VARCHAR` + `CHECK` constraint + Python `StrEnum` in `app/core/enums.py` (avoids PostgreSQL enum migration pain). Controlled vocabularies are listed in §2.
- Human codes stored in separate unique columns (e.g. `applications.application_no`, `scheme_rules.rule_code`, `documents` slot key per application).
- JSONB used only for genuinely variable payloads: `expected_value` (operator operand), `applies_when`/`condition` expressions, `params`/`applies_to` benefit config, `form_data`, snapshots, report/evidence payloads, `metadata`, settings. Everything queried/filtered for authorisation or joins is a real column.
- Ownership columns are real FKs; scope checks use them.
- No `ON DELETE CASCADE` on audited/historical entities; restrict deletes. Draft applications may be deleted only when `status='DRAFT'` with no revisions.
- Provenance columns on config/research-derived data: `source_reference`, `source_url`, `retrieved_on`, `notes`.

## 2. Controlled vocabularies (Python StrEnum)

| Enum | Values |
|---|---|
| `UserStatus` | `active`, `disabled` |
| `RoleCode` | `STUDENT`, `INSTITUTION_OFFICER`, `DISTRICT_OFFICER`, `STATE_OFFICER`, `CENTRAL_OFFICER`, `SELECTION_COMMITTEE`, `ADMIN` |
| `ScopeType` | `institution`, `district`, `state`, `ministry`, `committee` |
| `AssignmentStatus` | `active`, `revoked` |
| `SchemeStatus` | `active`, `research_pending`, `inactive` |
| `VersionStatus` | `draft`, `active`, `retired` |
| `IntegrationMode` | `manual`, `mock`, `live` (live never seeded/enabled) |
| `RuleSet` | `eligibility`, `renewal` |
| `RuleSeverity` | `mandatory`, `conditional`, `informational`, `not_evaluated` |
| `RuleOutcome` | `PASS`, `FAIL`, `MISSING_INFORMATION`, `MANUAL_REVIEW`, `NOT_APPLICABLE` |
| `RuleFailureResult` | `fail`, `manual_review`, `missing_information` |
| `EligibilityOverall` | `ELIGIBLE`, `NOT_ELIGIBLE`, `INCOMPLETE_INFORMATION`, `MANUAL_REVIEW_REQUIRED` |
| `RequirementType` | `mandatory`, `conditional`, `informational` |
| `DocumentValidationCode` | `VALID`, `WRONG_TYPE`, `UNREADABLE`, `LOW_QUALITY`, `MISSING`, `DUPLICATE`, `SUPERSEDED`, `PENDING_AI`, `MANUAL_REVIEW` |
| `AppType` | `fresh`, `renewal` |
| `ApplicationStatus` | `DRAFT`, `SUBMITTED`, `AI_PROCESSING`, `CORRECTION_REQUIRED`, `UNDER_REVIEW`, `APPROVED`, `REJECTED`, `WITHDRAWN` |
| `AIStatus` | `NOT_STARTED`, `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`, `NEEDS_REUPLOAD` |
| `StageKey` | `INSTITUTION_REVIEW`, `DISTRICT_REVIEW`, `STATE_REVIEW`, `MINISTRY_REVIEW`, `COMMITTEE_REVIEW`, `APPROVED`, `REJECTED` |
| `ReviewAction` | `verify_forward`, `request_correction`, `remark`, `recommend_approve`, `recommend_reject`, `reject`, `approve` |
| `CorrectionSource` | `officer`, `ai_system` |
| `CorrectionStatus` | `open`, `resolved`, `cancelled` |
| `CorrectionItemType` | `field`, `document`, `other` |
| `JobStatus` | `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`, `NEEDS_REUPLOAD` |
| `JobType` | `initial_processing`, `document_rerun`, `full_rerun` |
| `FindingType` | `missing_document`, `wrong_document_type`, `unreadable_document`, `low_quality_image`, `classification_mismatch`, `low_confidence_extraction`, `missing_field`, `value_mismatch`, `possible_match`, `duplicate_document`, `exception_claim`, `ai_job_failed`, `other` |
| `FindingSeverity` | `info`, `warning`, `review_required`, `blocking` |
| `FindingStatus` | `open`, `acknowledged`, `overridden`, `resolved` |
| `ComponentType` | `classifier`, `ocr_engine`, `extractor`, `matcher`, `preprocessor`, `pipeline` |
| `PaymentStatus` | `PENDING`, `PROCESSING`, `SUCCESS`, `FAILED`, `RETURNED` |
| `NotificationType` | `application_submitted`, `ai_completed`, `ai_failed`, `correction_requested`, `correction_resolved`, `stage_changed`, `application_approved`, `application_rejected`, `payment_updated`, `system` |
| `WorkflowAction` | action keys configured per transition (same vocabulary as `ReviewAction` plus `resubmit`, `auto_route`) |

Officer roles: `CENTRAL_OFFICER` covers Ministry/Scheme Officer. NFST’s maker/checker users are both `INSTITUTION_OFFICER` with separate `officer_assignments` rows; the workflow does not hard-code a checker sub-role in v1 (can be added as a workflow transition condition in Phase 4 if seeded research needs distinct maker/checker actions — `[Pending verification]` details in OQ-07).

## 3. Identity and access

### `users`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| email | citext UNIQUE NOT NULL | login identifier |
| password_hash | text NOT NULL | Argon2id (or bcrypt fallback) |
| full_name | text NOT NULL | |
| mobile | text NULL | synthetic format only |
| status | varchar(16) NOT NULL | `UserStatus`, default `active` |
| token_version | int NOT NULL DEFAULT 1 | bump to invalidate access/refresh tokens |
| must_change_password | bool NOT NULL DEFAULT false | |
| last_login_at | timestamptz NULL | |
| created_at, updated_at | timestamptz | |

### `roles`, `permissions`, `role_permissions`, `user_roles`
- `roles(id UUID PK, code varchar(40) UNIQUE NOT NULL, name, description)` — seeded fixed roles; codes never user-editable.
- `permissions(id UUID PK, code varchar(80) UNIQUE NOT NULL, description)` — e.g. `application:create_own`, `application:review_scoped`, `scheme:manage`, `payment:simulate`.
- `role_permissions(role_id FK, permission_id FK)` PK composite.
- `user_roles(user_id FK, role_id FK, assigned_by FK users NULL, assigned_at)` PK `(user_id, role_id)`. A user can hold only roles valid for their account kind: students only `STUDENT`; officers never `STUDENT`; admin may also hold officer role? Decision: `ADMIN` is mutually exclusive with officer/student operational roles in v1 (admin is management, not reviewer).

### `refresh_tokens`
`id UUID PK, user_id FK, family_id UUID NOT NULL indexed (one sign-in session, ADR-024), token_hash text UNIQUE, issued_at, expires_at, revoked_at NULL, replaced_by_id UUID NULL FK self, ip text, user_agent text`. Raw refresh token only in httpOnly cookie; DB stores SHA-256 hash.

### `password_reset_tokens`
`id UUID PK, user_id FK, token_hash text UNIQUE, expires_at, used_at NULL, created_at`.

### `audit_logs` (append-only; no UPDATE/DELETE grants in app role)
`id bigint identity PK, actor_user_id UUID NULL FK users (NULL for system), actor_role varchar(40) NULL, action varchar(80) NOT NULL, entity_type varchar(60) NOT NULL, entity_id text NULL, summary text NOT NULL, metadata jsonb NOT NULL DEFAULT '{}', request_id text NULL, ip text NULL, user_agent text NULL, created_at timestamptz`. Indexes: `(entity_type, entity_id)`, `(actor_user_id, created_at)`, `(created_at)`. Sensitive values excluded/redacted by writer.

## 4. People, institutions, assignments

### `states` (reference data)
`code varchar(3) PK` (ISO 3166-2:IN style e.g. `IN-AP`), `name text UNIQUE`. Seeded at migration/seed. Districts stored as text on profiles/institutions/assignments (no full district master in v1; optional reference later).

### `student_profiles`
| Column | Type | Notes |
|---|---|---|
| user_id | UUID PK FK users | |
| student_code | varchar(24) UNIQUE NOT NULL | synthetic code |
| dob | date NULL | |
| gender | varchar(20) NULL | self-described optional vocabulary |
| domicile_state_code | varchar(3) NULL FK states | |
| domicile_district | text NULL | |
| category | varchar(20) NULL | e.g. `ST` |
| tribe_name | text NULL | from notified ST list (validation against seeded list in engine) |
| is_pvtg | bool NULL | |
| guardian_status | varchar(24) NULL | `both_parents`, `one_parent_alive`, `orphan_supported_by_guardian` |
| father_name, mother_name, guardian_name | text NULL | fictional only |
| father_annual_income, mother_annual_income, guardian_annual_income | numeric(12,2) NULL | self-declared gross annual income (synthetic) |
| income_certificate_ref | text NULL | synthetic reference only |
| disability_status | bool NOT NULL DEFAULT false | |
| disability_percent | numeric(5,2) NULL | only when declared |
| bank_account_masked | varchar(32) NULL | masked synthetic account, never full |
| bank_ifsc | varchar(16) NULL | synthetic |
| bank_account_active | bool NULL | declaration |
| bank_aadhaar_linked | bool NULL | declaration |
| bank_mobile_linked | bool NULL | declaration |
| created_at, updated_at | timestamptz | |

No full Aadhaar/bank numbers, no document images stored on profile. `profile_completeness(data, scheme)` is computed in service, not stored.

### `officer_profiles`
`user_id UUID PK FK users, designation varchar(120) NULL, official_ref varchar(60) NULL, phone text NULL, created_at, updated_at`. Officer visibility/power comes only from `officer_assignments`.

### `institutions`
`id UUID PK, code_type varchar(20) NOT NULL, code text NOT NULL, name text NOT NULL, institution_type varchar(24) NOT NULL, management_type varchar(24) NOT NULL, state_code varchar(3) NOT NULL FK states, district text NOT NULL, address text NULL, status varchar(16) NOT NULL DEFAULT 'active', source_url text NULL, retrieved_on date NULL, notes text NULL, created_at, updated_at, UNIQUE(code_type, code)`.
`code_type` vocab: `UDISE`, `AISHE`, `APSCHE`, `SYNTHETIC`, `OTHER`. `management_type`: `government`, `government_aided`, `private`, `other`.

### `institution_scheme_eligibility`
`id UUID PK, institution_id FK, scheme_id FK, academic_year varchar(9) NOT NULL, recognition_authority text NULL, recognition_reference text NULL, recognition_valid_from date NULL, recognition_valid_to date NULL, eligibility_status varchar(24) NOT NULL DEFAULT 'pending_verification', verified_by UUID NULL FK users, verified_at timestamptz NULL, source_url text NULL, retrieved_on date NULL, notes text NULL, created_at, updated_at, UNIQUE(institution_id, scheme_id, academic_year)`.
`eligibility_status`: `verified_eligible`, `pending_verification`, `not_eligible`, `not_enough_evidence`.

### `programs` (course approvals)
`id UUID PK, institution_id FK, course_name text NOT NULL, course_code text NULL, course_level varchar(40) NOT NULL, course_group varchar(40) NULL, regulator text NULL, approval_reference text NULL, approval_valid_from date NULL, approval_valid_to date NULL, academic_year varchar(9) NOT NULL, source_url text NULL, retrieved_on date NULL, verification_status varchar(24) NOT NULL DEFAULT 'pending_verification', notes text NULL, created_at, updated_at, UNIQUE(institution_id, course_code, academic_year)` (course_code nullable → unique index `NULLS NOT DISTINCT`).

### `state_empanelments`
`id UUID PK, institution_id FK, program_id UUID NULL FK programs, domicile_state_code varchar(3) NOT NULL FK states, empanelment_order_number text NULL, valid_from date NULL, valid_to date NULL, academic_year varchar(9) NOT NULL, source_url text NULL, retrieved_on date NULL, verification_status varchar(24) NOT NULL DEFAULT 'pending_verification', notes text NULL, created_at, updated_at`.

### `officer_assignments`
`id UUID PK, user_id FK users NOT NULL, role_code varchar(40) NOT NULL, scheme_id UUID NULL FK schemes, scope_type varchar(16) NOT NULL, institution_id UUID NULL FK institutions, state_code varchar(3) NULL FK states, district text NULL, appointment_reference text NOT NULL, valid_from date NOT NULL, valid_to date NULL, status varchar(16) NOT NULL DEFAULT 'active', revoked_by UUID NULL FK users, revoked_at timestamptz NULL, notes text NULL, created_by UUID FK users, created_at, updated_at`.
CHECK: `scope_type='institution'` requires `institution_id`; `state` requires `state_code`; `district` requires `state_code` and `district`; `ministry`/`committee` require none of them. Index `(user_id, status)`, `(scheme_id, scope_type, status)`. `scheme_id NULL` means assignment valid for any scheme (e.g., admin-created generic ministry assignment) — seeding prefers explicit scheme rows; routing query treats NULL as wildcard but requires role match.

## 5. Scheme configuration

### `schemes`
`id UUID PK, code varchar(60) UNIQUE NOT NULL, name text NOT NULL, short_name varchar(40) NOT NULL, description text NOT NULL, academic_level text NULL, scheme_type varchar(32) NULL, ministry text NOT NULL DEFAULT 'Ministry of Tribal Affairs', guideline_title text NULL, guideline_date date NULL, status varchar(24) NOT NULL, display_order int NOT NULL DEFAULT 0, catalogue_note text NULL, created_at, updated_at`.
Seeded: `MOTA_PRE_MATRIC_ST` (active), `MOTA_POST_MATRIC_ST` (active), `MOTA_NFST_ST` (active), `MOTA_TOP_CLASS_ST` (research_pending placeholder internal code — OQ-14), `MOTA_NOS_ST` (research_pending placeholder). `catalogue_note` holds verified one-line description and “research pending” text for the latter two.

### `scheme_versions`
`id UUID PK, scheme_id FK, academic_year varchar(9) NOT NULL, version_label varchar(40) NOT NULL, status varchar(16) NOT NULL DEFAULT 'draft', guideline_title text NULL, guideline_date date NULL, guideline_url text NULL, source_notes text NULL, effective_from date NULL, effective_to date NULL, created_by UUID NULL FK users, created_at, activated_at timestamptz NULL, retired_at timestamptz NULL, UNIQUE(scheme_id, academic_year, version_label)`.
Partial unique index: one `active` version per `(scheme_id, academic_year)`.

### `scheme_rules`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| scheme_version_id | UUID FK | |
| rule_set | varchar(16) | `eligibility` or `renewal` |
| rule_code | varchar(24) | e.g. `PM001`, `PMR001`, `NF001`, `NFR001`; UNIQUE(scheme_version_id, rule_set, rule_code) |
| sequence | int | evaluation order |
| name | text | |
| description | text NULL | |
| field_key | text | path in evaluation context (may be derived fact) |
| operator | varchar(40) | registered operator name |
| expected_value | jsonb NULL | operand (literal, list, range) |
| severity | varchar(20) | `RuleSeverity` |
| failure_result | varchar(24) NULL | `RuleFailureResult` (null for informational/not_evaluated) |
| applies_when | jsonb NULL | condition expression; null = always |
| pass_message, fail_message, missing_message | text NULL | |
| source_reference | text NULL | guideline section/page |
| notes | text NULL | |
| is_active | bool NOT NULL DEFAULT true | |

### `form_fields`
`id UUID PK, scheme_version_id FK, application_type varchar(10) NOT NULL, field_key text NOT NULL, section varchar(60) NOT NULL, label text NOT NULL, input_type varchar(24) NOT NULL, required bool NOT NULL DEFAULT false, options jsonb NULL, validation jsonb NULL, help_text text NULL, sequence int NOT NULL, is_active bool DEFAULT true, UNIQUE(scheme_version_id, application_type, field_key)`. `input_type` vocab: `text`, `textarea`, `number`, `date`, `select`, `radio`, `checkbox`, `multiselect`, `institution_select`, `program_select`. `validation` holds min/max/regex/date rules.

### `document_requirements`
`id UUID PK, scheme_version_id FK, application_type varchar(10) NOT NULL, slot_key text NOT NULL, label text NOT NULL, description text NULL, requirement_type varchar(16) NOT NULL, condition jsonb NULL, accepted_formats jsonb NOT NULL DEFAULT '["pdf","jpg","jpeg","png"]', max_size_mb int NULL, expected_document_type varchar(40) NULL, sequence int NOT NULL DEFAULT 0, ai_validation_policy jsonb NULL, source_reference text NULL, is_active bool DEFAULT true, UNIQUE(scheme_version_id, application_type, slot_key)`. `application_type` may be `fresh`, `renewal`, or `both` (stored as `both` and expanded by service).

### `benefit_components`
`id UUID PK, scheme_version_id FK, component_key varchar(60) NOT NULL, label text NOT NULL, calc_kind varchar(32) NOT NULL, applies_to jsonb NULL, rate numeric(12,2) NULL, months numeric(5,2) NULL, params jsonb NULL, is_additive bool NOT NULL DEFAULT true, reference_note text NULL, source_reference text NULL, sequence int NOT NULL DEFAULT 0, is_active bool DEFAULT true, UNIQUE(scheme_version_id, component_key)`.
`calc_kind` vocab: `per_month_fixed`, `per_year_fixed`, `reference_only`, `percent_tier` (HRA-style params, marked reference-only until rules verified), `fee_cap_reference` (Post-Matric private caps, not added to stipend total). Calculator implemented in `engines/benefits.py` with tests; `reference_only` components are displayed with notes and excluded from simulated sanction total.

### Workflow tables
- `workflow_definitions(id UUID PK, scheme_version_id FK UNIQUE, version_label varchar(40), status varchar(16), notes text, created_at, updated_at)` — one workflow per scheme version in v1.
- `workflow_stages(id UUID PK, workflow_definition_id FK, stage_key varchar(32) NOT NULL, label text NOT NULL, sequence int NOT NULL, is_review_stage bool NOT NULL DEFAULT true, is_terminal bool NOT NULL DEFAULT false, description text NULL, UNIQUE(workflow_definition_id, stage_key))`.
- `workflow_transitions(id UUID PK, workflow_definition_id FK, from_stage_key varchar(32) NOT NULL, action_key varchar(32) NOT NULL, to_stage_key varchar(32) NOT NULL, allowed_role_codes jsonb NOT NULL, requires_reason bool NOT NULL DEFAULT false, requires_remarks bool NOT NULL DEFAULT false, requires_correction_items bool NOT NULL DEFAULT false, condition jsonb NULL, sequence int NOT NULL DEFAULT 0, is_active bool DEFAULT true, UNIQUE(workflow_definition_id, from_stage_key, action_key))`. Terminal decisions: `to_stage_key` `APPROVED`/`REJECTED`; correction action has special `to_stage_key='__CORRECTION__'` resolved by service to `CORRECTION_REQUIRED` and return-stage capture.

## 6. Applications and documents

### `applications`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | internal id used in URLs |
| application_no | varchar(32) UNIQUE NULL | generated at first submission, e.g. `PM-2025-26-000123` (prefix from scheme code, academic year, zero-padded sequence) |
| student_user_id | UUID FK users NOT NULL | |
| scheme_id | UUID FK NOT NULL | denormalised for filtering; matches version |
| scheme_version_id | UUID FK NOT NULL | fixed at creation; draft may be updated to newer active version before submission only if same scheme & academic year |
| academic_year | varchar(9) NOT NULL | |
| application_type | varchar(10) NOT NULL | `fresh`/`renewal` |
| institution_id | UUID NULL FK institutions | required before submission per scheme form config |
| prior_application_id | UUID NULL FK applications | renewal link |
| status | varchar(24) NOT NULL DEFAULT 'DRAFT' | `ApplicationStatus` |
| current_stage_key | varchar(32) NULL | workflow stage when `UNDER_REVIEW` (and TERMINAL stage `APPROVED`/`REJECTED`) |
| ai_status | varchar(16) NOT NULL DEFAULT 'NOT_STARTED' | `AIStatus` |
| is_unassigned | bool NOT NULL DEFAULT false | routing computed flag for current review stage |
| unassigned_reason | text NULL | |
| form_data | jsonb NOT NULL DEFAULT '{}' | draft/current answers, validated against `form_fields` |
| revision_no | int NOT NULL DEFAULT 0 | increments on each submission/resubmission |
| row_version | int NOT NULL DEFAULT 0 | optimistic lock |
| submitted_at | timestamptz NULL | first submission |
| last_status_changed_at | timestamptz NULL | |
| created_at, updated_at | timestamptz | |

Indexes: partial unique `(student_user_id, scheme_id, academic_year, application_type) WHERE status IN ('DRAFT','SUBMITTED','AI_PROCESSING','CORRECTION_REQUIRED','UNDER_REVIEW','APPROVED')` (APP-09; rejected/withdrawn do not block a new application); `(status, current_stage_key, is_unassigned)`; `(student_user_id, created_at)`; `(scheme_id, academic_year, status)`.

### `application_revisions`
`id UUID PK, application_id FK, revision_no int NOT NULL, source varchar(24) NOT NULL` (`initial_submission` | `resubmission`), `submitted_by UUID FK users, submitted_at timestamptz, form_data_snapshot jsonb NOT NULL, documents_snapshot jsonb NOT NULL, ai_report_id UUID NULL, created_at`. UNIQUE(application_id, revision_no). Immutable (service never updates).

### `status_history` (append-only)
`id bigint identity PK, application_id FK, from_status varchar(24) NULL, to_status varchar(24) NOT NULL, from_stage_key varchar(32) NULL, to_stage_key varchar(32) NULL, action varchar(40) NULL, actor_user_id UUID NULL FK, actor_role varchar(40) NULL, remarks text NULL, reason text NULL, metadata jsonb NOT NULL DEFAULT '{}', created_at`. Index `(application_id, created_at)`.

### `documents`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| application_id | UUID FK NOT NULL | |
| slot_key | text NOT NULL | matches `document_requirements.slot_key` |
| version_no | int NOT NULL | per (application, slot) starting 1 |
| is_current | bool NOT NULL DEFAULT true | only one current per slot |
| original_filename | text NOT NULL | sanitised basename only |
| storage_key | text UNIQUE NOT NULL | random key, e.g. `2026/12/{uuid}.png` |
| mime_type | varchar(100) NOT NULL | detected sniffed type |
| size_bytes | bigint NOT NULL | |
| sha256 | char(64) NOT NULL | hex |
| uploaded_by | UUID FK users NOT NULL | |
| uploaded_at | timestamptz | |
| superseded_at | timestamptz NULL | |
| submitted_revision_no | int NULL | first submission that included the file; null = only the student has seen it |
| carried_from_id | UUID NULL FK documents | set when a renewal reuses an approved file |
| UNIQUE(application_id, slot_key, version_no) | | partial unique `(application_id, slot_key) WHERE is_current` |

Index `(application_id)`, `(sha256)`. Duplicate checksum within an application flags duplicate finding; same file in two slots is a finding, not a DB error.

### `rule_evaluations`
`id UUID PK, application_id UUID NULL FK, student_user_id UUID FK, scheme_version_id UUID FK, application_type varchar(10), overall varchar(32), results jsonb NOT NULL, input_summary jsonb NOT NULL DEFAULT '{}', rules_hash char(64) NOT NULL, created_at`. Used for pre-check (application_id null) and persisted application checks.

> **Migration `0004_applications` (Phase 5):** `applications` (with `prior_award_reference`), `application_counters`, `application_revisions` (with `profile_snapshot`), `status_history`, `rule_evaluations`, `correction_requests`, `correction_items`, `notifications` (with `dedupe_key`). New columns: `student_profiles.bank_account_type`, `institution_scheme_eligibility.recognition_status`, `scheme_rules.policy_sources`, `workflow_definitions.student_withdrawal`.

## 7. AI results and verification

### `processing_jobs`
`id UUID PK, application_id FK NOT NULL, revision_no int NOT NULL, job_type varchar(24) NOT NULL, document_id UUID NULL FK documents, status varchar(16) NOT NULL DEFAULT 'QUEUED', attempts int NOT NULL DEFAULT 0, max_attempts int NOT NULL DEFAULT 3, worker_id text NULL, available_at timestamptz NOT NULL DEFAULT now(), started_at timestamptz NULL, heartbeat_at timestamptz NULL, finished_at timestamptz NULL, last_error text NULL, pipeline_version varchar(40) NULL, created_at, updated_at`. Partial unique index on `(document_id) WHERE status IN ('QUEUED','RUNNING') AND document_id IS NOT NULL`. Index `(status, available_at)`.

### `document_classifications`
`id UUID PK, document_id FK, job_id FK, predicted_class varchar(40), confidence numeric(6,5) NULL, scores jsonb NULL, matches_expected bool NULL, model_version_id UUID NULL FK model_versions, created_at`.

### `ocr_results`
`id UUID PK, document_id FK, job_id FK, engine varchar(40), engine_version varchar(40), status varchar(16) NOT NULL, raw_text text NULL, normalized_text text NULL, mean_confidence numeric(6,5) NULL, confidence_bands jsonb NULL, word_boxes jsonb NULL, error_message text NULL, created_at`.

### `extracted_fields`
`id UUID PK, document_id FK, job_id FK, field_key text NOT NULL, raw_value text NULL, normalized_value jsonb NULL, value_type varchar(20) NULL, page int NULL, bbox jsonb NULL, confidence numeric(6,5) NULL, method varchar(40) NOT NULL` (`regex`, `label_parser`, `ner`, `manual`), `validation_status varchar(24) NULL, created_at`.

### `verification_reports`
`id UUID PK, application_id FK, job_id FK UNIQUE, pipeline_version varchar(40), overall_status varchar(24) NOT NULL` (`processed`, `partial`, `needs_reupload`, `failed`), `report jsonb NOT NULL, summary jsonb NOT NULL DEFAULT '{}', generated_at timestamptz, created_at`.

### `verification_findings`
`id UUID PK, report_id FK, application_id FK, document_id UUID NULL FK, finding_type varchar(40) NOT NULL, severity varchar(20) NOT NULL, field_key text NULL, slot_key text NULL, message text NOT NULL, evidence jsonb NOT NULL DEFAULT '{}', ai_confidence numeric(6,5) NULL, status varchar(24) NOT NULL DEFAULT 'open', created_at, updated_at`.

### `finding_overrides`
`id UUID PK, finding_id FK, officer_user_id FK, decision varchar(16) NOT NULL` (`accepted`, `overridden`), `reason text NOT NULL, created_at`.

### Model/data registry
- `dataset_versions(id UUID PK, name text, version_label text, seed bigint, generator_version varchar(40), params jsonb, manifest_hash char(64), split_counts jsonb, storage_ref text, created_at, UNIQUE(name, version_label))`.
- `model_versions(id UUID PK, component varchar(24), name varchar(80), version varchar(40), artifact_ref text NULL, metrics jsonb NULL, dataset_version_id UUID NULL FK, is_active bool DEFAULT false, created_at, UNIQUE(component, name, version))`.
- `evaluation_runs(id UUID PK, dataset_version_id UUID FK, pipeline_version varchar(40), metrics jsonb NOT NULL, report_ref text NULL, run_at timestamptz)`.

## 8. Reviews, corrections, notifications

### `officer_reviews`
`id UUID PK, application_id FK, officer_user_id FK, stage_key varchar(32) NOT NULL, action varchar(32) NOT NULL, remarks text NULL, reason text NULL, metadata jsonb NOT NULL DEFAULT '{}', created_at`. Index `(application_id, created_at)`. Immutable.

### `correction_requests`
`id UUID PK, application_id FK, requested_by_user_id UUID NULL FK users, requested_by_role varchar(40) NULL, source varchar(16) NOT NULL, return_stage_key varchar(32) NOT NULL, summary text NOT NULL, status varchar(16) NOT NULL DEFAULT 'open', resolved_by_revision_no int NULL, created_at, resolved_at timestamptz NULL, cancelled_at timestamptz NULL`.

### `correction_items`
`id UUID PK, correction_request_id FK, item_type varchar(16) NOT NULL, field_key text NULL, slot_key text NULL, description text NOT NULL, required bool NOT NULL DEFAULT true`.

### `notifications`
`id UUID PK, user_id FK, type varchar(32) NOT NULL, title text NOT NULL, body text NOT NULL, entity_type varchar(40) NULL, entity_id text NULL, read_at timestamptz NULL, created_at`. Index `(user_id, read_at, created_at)`. Notification creation helper is idempotent per `(user_id, type, entity_type, entity_id, metadata.dedupe_key)` where relevant; dedupe key stored in a `dedupe_key text NULL` column with partial unique index.

## 9. Finance (simulated) and integrations

### `sanctions`
`id UUID PK, application_id UUID UNIQUE FK NOT NULL, scheme_version_id UUID FK, academic_year varchar(9) NOT NULL, sanctioned_by_user_id UUID FK users NULL, breakdown jsonb NOT NULL, total_amount numeric(12,2) NOT NULL, currency char(3) NOT NULL DEFAULT 'INR', is_simulated bool NOT NULL DEFAULT true, status varchar(16) NOT NULL DEFAULT 'ACTIVE', created_at`. Breakdown stored from `BenefitService` with component labels, rates, months, notes and config version.

### `payment_transactions`
`id UUID PK, sanction_id FK, txn_ref varchar(40) UNIQUE NOT NULL` (`SIMTXN-...`), `attempt_no int NOT NULL, amount numeric(12,2) NOT NULL, status varchar(16) NOT NULL DEFAULT 'PENDING', provider_mode varchar(16) NOT NULL DEFAULT 'simulated', failure_code varchar(40) NULL, failure_reason text NULL, initiated_by UUID NULL FK users, initiated_at, completed_at NULL, created_at, updated_at, UNIQUE(sanction_id, attempt_no)`.

### `payment_status_history` (append-only)
`id bigint identity PK, transaction_id FK, from_status varchar(16) NULL, to_status varchar(16) NOT NULL, reason text NULL, actor_user_id UUID NULL FK users, created_at`.

### `integration_configs`
`id UUID PK, provider_key varchar(60) UNIQUE NOT NULL` (`document_provider`, `payment_provider`, `identity_provider`, `institution_registry_provider`), `mode varchar(16) NOT NULL DEFAULT 'manual', enabled bool NOT NULL DEFAULT false, settings jsonb NOT NULL DEFAULT '{}', updated_by UUID NULL FK, updated_at`. CHECK mode != `live` enforced in service/settings (`live` not implementable in prototype).

### `integration_records`
`id UUID PK, provider_key varchar(60) NOT NULL, mode varchar(16) NOT NULL, application_id UUID NULL FK, operation varchar(40) NOT NULL, request_summary jsonb NOT NULL DEFAULT '{}', response_summary jsonb NOT NULL DEFAULT '{}', status varchar(16) NOT NULL, created_at`. Stores only summaries, never secrets.

### `system_settings`
`key varchar(80) PK, value jsonb NOT NULL, updated_by UUID NULL FK, updated_at`.

## 10. Suggested migration order (aligned with phases)

| Migration group | Phase | Tables |
|---|---|---|
| 0001 foundation | 2/3 | users, roles, permissions, role_permissions, user_roles, refresh_tokens, password_reset_tokens, audit_logs, states, student_profiles, officer_profiles, institutions, institution_scheme_eligibility, programs, state_empanelments, officer_assignments, integration_configs, system_settings |
| 0002 scheme config | 4 | schemes, scheme_versions, scheme_rules, form_fields, document_requirements, benefit_components, workflow_definitions, workflow_stages, workflow_transitions, rule_evaluations |
| 0003 applications | 5 | applications, application_revisions, status_history, correction_requests, correction_items, notifications |
| 0004 documents | 6 | documents |
| 0005 AI | 6/8/9 | processing_jobs, document_classifications, ocr_results, extracted_fields, verification_reports, verification_findings, finding_overrides, dataset_versions, model_versions, evaluation_runs |
| 0006 reviews | 9 | officer_reviews |
| 0007 finance | 10 | sanctions, payment_transactions, payment_status_history, integration_records |

## 11. Data integrity invariants

1. `applications.scheme_version_id` must belong to `scheme_id` and its `academic_year` (service check + FK).
2. Documents can be added only when application is `DRAFT` or `CORRECTION_REQUIRED` (or an open correction exists); submission snapshots reference only `is_current=true` documents.
3. At most one `open` correction request per application.
4. `sanctions` can only exist for an application whose `status='APPROVED'`; payment transactions only for an existing sanction; transaction creation is idempotent on `(sanction_id, attempt_no)`.
5. `status_history`, `officer_reviews`, `application_revisions`, `audit_logs`, `payment_status_history` are append-only at service level; no update/delete endpoints exist.
6. One `active` scheme version per scheme+academic_year; applications remain bound to the version active when created even after retirement.
7. `institutions`/`programs`/`state_empanelments` provenance fields required when status becomes `verified_eligible` (service validation: source_url + retrieved_on or notes reference).
