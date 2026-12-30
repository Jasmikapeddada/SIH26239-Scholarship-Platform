# 03 — API Contract (REST, `/api/v1`)

> Status: Phase 1 contract baseline (27 Dec 2026); updated end of Phase 4 (28 Dec 2026) with the implemented auth (§3), public catalogue / student discovery (§4, §6) and admin scheme configuration (§11.4) payloads and behaviours. Later phases must follow this; changes go through this document + ADR.
> Auth model: `Authorization: Bearer <access JWT>` on every protected endpoint; refresh token in httpOnly cookie scoped to `/api/v1/auth`. Access token TTL 20 minutes, refresh TTL 7 days (rotating).

## 1. Conventions

- Base path `/api/v1`; JSON bodies UTF-8 (`application/json`), except document upload (`multipart/form-data`) and downloads (binary stream).
- IDs in URLs are internal UUIDs unless stated; lookups by human code use explicit `scheme_code`/`slot_key` query or body fields.
- All list endpoints paginated; default `page=1`, `page_size=20`, max 100.
- Timestamps ISO-8601 UTC (`2026-12-27T10:15:30Z`); dates `YYYY-MM-DD`; academic year `YYYY-YY` (e.g. `2026-27`).
- Request header `X-Request-ID` optional; API echoes/generated one in response header and error envelope.
- No endpoint returns password hashes, refresh tokens, storage keys or another user's data. Student-facing responses mask identifiers and never embed raw storage paths.

## 2. Response envelope and errors

**Single resource:** the resource object directly (e.g. `{ "id": "...", ... }`).
**List:** `{ "items": [...], "total": 123, "page": 1, "page_size": 20, "pages": 7 }`.
**Error** (non-2xx):

```json
{
  "error": {
    "code": "INVALID_STATE",
    "message": "Application cannot be submitted from its current status.",
    "details": [{ "field": "status", "issue": "DRAFT required, got UNDER_REVIEW" }],
    "request_id": "req_8f1c..."
  }
}
```

| HTTP | `error.code` | When |
|---|---|---|
| 400 | `BAD_REQUEST` | malformed JSON/query |
| 401 | `UNAUTHENTICATED` | missing/invalid/expired access token, bad credentials (login); generic message |
| 403 | `FORBIDDEN` | authenticated but lacking role/permission/ownership/assignment scope |
| 404 | `NOT_FOUND` | resource absent **or not visible to caller** (no existence leak to unauthorised users) |
| 409 | `CONFLICT` | optimistic lock (`row_version` mismatch), duplicate active application, duplicate code |
| 409 | `INVALID_STATE` | action not allowed from current status/stage (e.g. editing an `active`/`retired` scheme version, activating a non-draft version) |
| 409 | `SCHEME_NOT_OPEN` | scheme is `research_pending`/`inactive` where an open scheme is required (config, document checklist; later application creation) |
| 409 | `WORKFLOW_ACTION_NOT_ALLOWED` | action not configured for stage/role/reason requirements |
| 422 | `VALIDATION_ERROR` | Pydantic/body/field validation; `details` lists field issues |
| 413 | `FILE_TOO_LARGE` | upload exceeds configured limit |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | upload extension/MIME not accepted for slot |
| 429 | `RATE_LIMITED` | auth or sensitive endpoint limit exceeded |
| 503 | `INTEGRATION_UNAVAILABLE` | a `live` integration mode requested but not implemented |
| 500 | `INTERNAL_ERROR` | unexpected; no internals in response |

## 3. Authentication — `/auth`

| Method & path | Access | Purpose / body | Notes |
|---|---|---|---|
| `POST /auth/register` | public | `{email, password, full_name, mobile?}` | Creates `STUDENT` user + `student_profiles` row + `student_code`; 201; auto-login optional (returns tokens like login). Rate-limited. |
| `POST /auth/login` | public | `{email, password}` | 200 `{access_token, token_type, expires_in, user}` + `Set-Cookie: refresh_token`; rate-limited; audit success/failure |
| `POST /auth/refresh` | cookie | – | Rotates refresh token, returns new access token; reuse of a revoked token after the 10 s grace window → 401 and revoke family (ADR-024) |
| `POST /auth/logout` | cookie/bearer | – | Revokes every token of this session, clears cookie; 204 |
| `POST /auth/forgot-password` | public | `{email}` | Always 202 `{message}`; `dev_token` only when `ENV=development`, `DEV_EXPOSE_RESET_TOKEN=true` and the account is student-only |
| `POST /auth/reset-password` | public | `{token, new_password}` | Single-use token; bumps `token_version`; revokes sessions |
| `POST /auth/change-password` | authenticated | `{current_password, new_password}` | Bumps `token_version`, revokes refresh tokens, returns fresh tokens/cookie |
| `GET /auth/me` | authenticated | – | `{id, email, full_name, roles:[codes], permissions:[codes], status, must_change_password, student_profile?/officer_profile?}` |

User object returned in auth responses: `{id, email, full_name, mobile, roles, status}`. No permissions enumeration for unauthenticated callers.

## 4. Public — `/public`

Public (no auth). Implemented in Phase 4.

| Method & path | Purpose |
|---|---|
| `GET /public/schemes?page=&page_size=` | Paginated catalogue ordered by `display_order, code`. Item: `{code, name, short_name, description, academic_level, scheme_type, ministry, status, display_order, catalogue_note, guideline_title, guideline_date}`. Active schemes carry guideline title/date resolved from the latest active version when the catalogue row has none; `research_pending` entries (`MOTA_TOP_CLASS_ST`, `MOTA_NOS_ST`) carry `status` + `catalogue_note` only — no rules/rates/benefits are ever invented. |
| `GET /public/schemes/{code}` | Active scheme: `{code, name, short_name, description, academic_level, scheme_type, ministry, status, catalogue_note, display_order, disclaimer, guideline_title, guideline_date, active_versions:[…]}` where each active version is `{id, academic_year, version_label, guideline_title, guideline_date, guideline_url, source_notes, effective_from, effective_to, eligibility_summary, benefits_summary, document_checklist, workflow_summary}`. `eligibility_summary` items expose `{rule_code, rule_set, name, description, severity, source_reference}` only (no operator, expected value, `applies_when` or messages). `benefits_summary` items: `{component_key, label, calc_kind, rate, months, reference_note, source_reference}` (money as decimal strings). `document_checklist`: `{fresh:[{slot_key, label, description, requirement_type, accepted_formats, sequence}], renewal:[…]}`. `workflow_summary`: `[{stage_key, label, sequence}]`. `research_pending`/non-active → `{code, name, status, catalogue_note}` only. Unknown code → 404 `NOT_FOUND`. |
| `GET /public/meta` | `{academic_years:[distinct academic years with an active scheme version, newest first], states:[{code, name} ×36 ordered by name], disclaimer}`. |

## 5. Student — `/students/me` (role `STUDENT`, own data only)

| Method & path | Purpose / body |
|---|---|
| `GET /students/me/profile` | Profile + `missing_fields` for completeness indicator |
| `PUT /students/me/profile` | Update allowed profile fields (all synthetic); validation of ranges/enums; 200 updated profile |
| `GET /students/me/dashboard` | `{student_code, profile_completeness, active_applications_count, corrections_pending_count, unread_notifications, applications:[{id, application_no, scheme:{code,short_name}, academic_year, application_type, status, current_stage_label, ai_status, payment_summary:{status, amount}|null, updated_at}], next_actions:[...]}` |
| `POST /students/me/eligibility-precheck` | Body `{scheme_code, academic_year, application_type, application_id?}` — builds context from profile (+ application draft/form data if `application_id` belongs to caller); returns `{overall, evaluated_at, scheme_version:{id, version_label}, results:[{rule_code, name, outcome, message, field_key, source_reference}]}`; persisted as `rule_evaluations` with `application_id` nullable. Preliminary-only flag `disclaimer` in response. |

## 6. Scheme discovery for applicants — `/schemes`

Implemented in Phase 4. `academic_year` matches `YYYY-YY` (422 otherwise); omitted resolves the latest active academic year for the scheme. `application_type` is `fresh` (default) or `renewal` (422 otherwise).

| Method & path | Access | Purpose |
|---|---|---|
| `GET /schemes/{code}/config?academic_year=&application_type=` | STUDENT only (officers/admin 403) | Resolves the active `scheme_version` for the scheme + year. Returns `{scheme_version_id, scheme:{code, name, short_name}, academic_year, application_type, version_label, guideline:{title, date, url}, source_notes, disclaimer, form_fields:[active fields for the application type, ordered by sequence], document_requirements:[active requirements for the application type or `both`, ordered], benefit_components:[active components, display only], workflow_summary:[{stage_key, label, sequence}]}`. Errors: unknown scheme → 404; scheme `research_pending`/`inactive` → 409 `SCHEME_NOT_OPEN` (details `scheme_code`); no active version for the requested year → 404 (details `academic_year`). |
| `GET /schemes/{code}/document-checklist?academic_year=&application_type=` | STUDENT + the five officer roles (ADMIN 403) | Same resolution rules as config. Returns `{scheme_version_id, scheme:{code, name, short_name}, academic_year, application_type, version_label, items:[active document requirement rows], disclaimer}`; errors as for config. |

## 7. Applications — `/applications` (STUDENT owns; officer/admin use their own prefix)

| Method & path | Access | Purpose / rules |
|---|---|---|
| `POST /applications` | STUDENT | Body `{scheme_code, academic_year, application_type, prior_application_id?}`; creates `DRAFT` bound to current active scheme version; 201 full draft; 409 `CONFLICT` if active application exists for same student+scheme+year+type; 409 `SCHEME_NOT_OPEN` if version not active |
| `GET /applications?status=&scheme_code=&academic_year=` | STUDENT | Own applications list (dashboard-style items + payment summary) |
| `GET /applications/{id}` | owner | Full draft/detail: application fields, `form_data`, documents (current versions with validation/AI state), open corrections, latest AI report summary (student-safe), timeline, payment summary |
| `PUT /applications/{id}` | owner | Body `{form_data: {...partial or full per field keys}, row_version}`; allowed only `DRAFT` or `CORRECTION_REQUIRED` (for fields named in open correction); validates keys/types against `form_fields`; 409 optimistic lock; returns updated resource |
| `DELETE /applications/{id}` | owner | Only `DRAFT` with `revision_no=0`; 204; drafts with history or non-draft → 409 `INVALID_STATE` |
| `POST /applications/{id}/submit` | owner | Validates mandatory form fields and mandatory document slots (current docs); transactional submit (see architecture §5.1); returns updated application (status `AI_PROCESSING`); 422 with `details` listing missing fields/slots; 409 invalid state |
| `POST /applications/{id}/resubmit` | owner | Only when `status=CORRECTION_REQUIRED` and all required correction items addressed; creates revision, enqueues reprocessing, returns status `AI_PROCESSING`; 422 lists unresolved correction items |
| `POST /applications/{id}/withdraw` | owner | Allowed only if workflow config permits and status in (`DRAFT` handled by delete, `SUBMITTED`/`UNDER_REVIEW`/`CORRECTION_REQUIRED` where configured); 409 otherwise; append status history `WITHDRAWN` |
| `GET /applications/{id}/timeline` | owner | `{items:[{id, from_status, to_status, from_stage_key, to_stage_key, action, actor_role, remarks (student-safe), reason, created_at}]}` chronological |
| `GET /applications/{id}/ai-report` | owner | Student-safe report: per-document `{slot_key, label, status, issues:[{type,message,requires_action}]}`, `summary`, `manual_review_recommended`; no raw OCR text/evidence confidence internals |
| `GET /applications/{id}/payment` | owner | `{sanction: {id, total_amount, currency, breakdown, created_at, is_simulated:true}, transactions:[{txn_ref, attempt_no, amount, status, initiated_at, completed_at, failure_reason, is_simulated:true}], payment_status}`; 404 if no sanction |
| `GET /applications/{id}/corrections` | owner | Open + historical correction requests with items and return-stage label |

> **Implemented in Phase 5** (differences from the table above): `PUT` also takes `institution_id` and, for renewals, `prior_award_reference`; `form_data` is sent whole and unanswered questions are allowed. `submit` takes `{row_version, declaration_accepted}` and returns the full application with status `SUBMITTED` until Phase 8. `withdraw` takes `{row_version, reason?}`. Errors: 409 `STALE_VERSION`, 409 `SCHEME_UPDATED`, 409 `CONFLICT` (with the existing `application_id`), 422 listing every missing item. `GET /schemes/{code}/institutions` lists the institutions a student can choose. The pre-check returns `summary` and `checked_by` per condition instead of the raw `overall`. Not built yet: documents, resubmit, corrections, AI report and payment endpoints.

## 8. Documents — `/applications/{id}/documents`, `/documents/{id}`

Implemented in Phase 6 (ADR-026).

| Method & path | Access | Purpose |
|---|---|---|
| `GET /applications/{id}/documents` | owner, officer whose assignment covers the application, admin | `{items}`: every configured document with its current file and earlier versions. Officers and admins get submitted files only, and 404 for a draft |
| `POST /applications/{id}/documents` | owner; app in `DRAFT` (`CORRECTION_REQUIRED` in Phase 9) | `multipart/form-data`: `slot_key`, `file`. A new file replaces the current one, which becomes an earlier version. Returns the updated application (201). Errors: 413 `FILE_TOO_LARGE`, 415 `UNSUPPORTED_MEDIA_TYPE`, 422 damaged, locked, empty or not needed, 429 over 60 uploads an hour |
| `DELETE /documents/{id}` | owner; app `DRAFT`, never submitted | Deletes the document with its earlier versions and files. Returns the updated application. Otherwise 409 `INVALID_STATE` |
| `GET /documents/{id}/file?disposition=inline\|attachment` | as the list | The original bytes after a checksum check, with `nosniff` and `no-store`; audited as `document.viewed`. 404 when not allowed. 500 `FILE_UNAVAILABLE` when the stored file is missing or altered |

Each document in `ApplicationDetail.documents`: `{slot_key, label, description, requirement_type, needed, accepted_formats, max_size_mb, is_identity, file, earlier_files, same_file_as}`. A file is `{id, version_no, filename, mime_type, size_bytes, uploaded_at, carried_forward}`. Storage keys and checksums are never returned.

Every request body is limited to `MAX_UPLOAD_MB` + 1 MB and must state its length (411 otherwise).

## 9. Notifications — `/notifications` (authenticated user, own only)

| Method & path | Purpose |
|---|---|
| `GET /notifications?unread=true` | Paginated own notifications, newest first |
| `POST /notifications/{id}/read` | Mark own notification read (idempotent) |
| `POST /notifications/read-all` | Mark all own unread read |

## 10. Officer — `/officer` (roles `INSTITUTION_OFFICER`, `DISTRICT_OFFICER`, `STATE_OFFICER`, `CENTRAL_OFFICER`, `SELECTION_COMMITTEE`)

All officer queries are filtered by the caller's **active assignments** (role + scheme + scope + validity dates + status active) against the application's scheme, institution, institution district, and student domicile State. Anything outside scope → 403/404 as in §2.

| Method & path | Purpose |
|---|---|
| `GET /officer/dashboard` | Scoped counts: queue by stage, pending correction resubmissions, unassigned-visible? (unassigned only for admin; officer sees only routed), AI-flagged count, recent actions |
| `GET /officer/queue?stage_key=&scheme_code=&application_type=&ai_flagged=&sort=submitted_at&page=&page_size=` | Queues of applications in stages the caller can act on or view within scope; items: `{id, application_no, student_display_name, scheme, academic_year, application_type, status, current_stage_key, submitted_at, ai_status, findings_summary:{review_required, warnings}, institution_name}` |
| `GET /officer/applications/{id}` | Scoped full detail: student profile summary (synthetic), form data, institution/program info (if captured), documents (current + history), student-declared vs extracted comparisons, AI report summary + findings (with evidence/confidence), rule evaluation results, review history, timeline, available actions for caller `{action_key, label, requires_reason, requires_remarks, requires_correction_items, allowed}` |
| `POST /officer/applications/{id}/actions` | Body `{action, remarks?, reason?, correction_items?:[{item_type, field_key?, slot_key?, description, required}], row_version}`. Validates workflow transition for `(current_stage_key, action)` + caller role + requirements; executes transition transactionally; returns updated application + timeline entry. `approve` also records sanction + breakdown (Phase 10). |
| `GET /officer/applications/{id}/ai-report` | Detailed report JSON (same as stored report + findings with ids) |
| `POST /officer/applications/{id}/rerun-ai` | Scoped recovery: enqueue `full_rerun` for submitted app in `UNDER_REVIEW`/`CORRECTION_REQUIRED` if no active job; audited |
| `POST /officer/findings/{finding_id}/override` | Body `{decision: "accepted"|"overridden", reason (required)}`; only for finding on application in caller scope and open finding; records `finding_overrides`, sets finding status; audit |
| `POST /officer/applications/{id}/comments`? | Not in v1 — remarks are attached to actions only (`remark` action with no transition) |
| `GET /officer/reports/workload` | Scoped aggregate: pending counts by stage/scheme, processed counts, average time per stage (hours) |

## 11. Admin — `/admin` (role `ADMIN` only unless stated)

### 11.1 Users and officers
| Method & path | Purpose |
|---|---|
| `GET /admin/users?role=&status=&q=&page=` | List users (id, email, full_name, roles, status, created_at) |
| `POST /admin/officers` | Create officer account: `{email, full_name, mobile?, role_code, designation?, initial_password?}`; role must be an officer role; returns created user (no password echoed); officer not usable for queues until assignments created. `ADMIN` accounts are created only by seed/CLI, not API. |
| `PATCH /admin/users/{id}/status` | `{status: "active"|"disabled"}`; disabling bumps token_version and revokes refresh tokens; audited |
| `POST /admin/users/{id}/reset-password` | `{new_password?}` → sets must_change_password; if omitted generates temporary password returned **once** in response (dev-friendly, audited); revokes sessions |

### 11.2 Institution registry
| Method & path | Purpose |
|---|---|
| `GET /admin/institutions?scheme_code=&state_code=&verification_status=&q=` | Paginated |
| `POST /admin/institutions` | Create record with provenance fields |
| `GET /admin/institutions/{id}` | Detail incl. scheme eligibility, programs, empanelments |
| `PATCH /admin/institutions/{id}` | Update metadata/provenance |
| `GET/POST /admin/institutions/{id}/eligibility` | Scheme-year eligibility rows |
| `PATCH /admin/institution-eligibility/{id}` | Update status/provenance/verified_by (verified_eligible requires source_url+retrieved_on or notes) |
| `GET/POST /admin/institutions/{id}/programs` | Course approval rows |
| `PATCH /admin/programs/{id}` | Update |
| `GET/POST /admin/state-empanelments` | Filter by institution/state/academic_year; create |
| `PATCH /admin/state-empanelments/{id}` | Update |

### 11.3 Officer assignments
| Method & path | Purpose |
|---|---|
| `GET /admin/assignments?user_id=&scheme_id=&status=&scope_type=` | List |
| `POST /admin/assignments` | `{user_id, role_code, scheme_id?, scope_type, institution_id?/state_code?/district?, appointment_reference, valid_from, valid_to?}`; validates scope fields and that user holds the role |
| `POST /admin/assignments/{id}/revoke` | `{reason}`; sets `revoked` + `revoked_at`; history retained |

### 11.4 Scheme configuration (draft → active → retired) — implemented Phase 4
All routes require permission `admin:schemes` (role `ADMIN`). List endpoints are paginated (`page`, `page_size`, max 100; catalogue/version lists default to 20, the per-version child lists default to 100). Request bodies forbid unknown fields (`extra="forbid"`), so create payloads must not include server-managed keys (`id`, `scheme_version_id`, `is_active`); update payloads are partial.

| Method & path | Purpose / behaviour |
|---|---|
| `GET /admin/schemes?status=&page=&page_size=` | Paginated catalogue entries ordered by `display_order, code`; optional `status` filter (`active`/`research_pending`/`inactive` 422 otherwise). Each item includes `versions:[{id, academic_year, version_label, status, guideline_title, guideline_date, effective_from, effective_to, created_at, activated_at, retired_at}]`. |
| `POST /admin/schemes` | `{code, name, short_name, description?, academic_level?, scheme_type?, ministry?, guideline_title?, guideline_date?, status?, display_order?, catalogue_note?}`; `code` pattern `^[A-Z][A-Z0-9_]*$`; `status` defaults to `research_pending`; `status='active'` requires a non-empty description (422 `VALIDATION_ERROR`, `details:[{field:'description', …}]`); duplicate code → 409 `CONFLICT`. 201. |
| `PATCH /admin/schemes/{scheme_id}` | Partial update of the same fields; duplicate code → 409 `CONFLICT`; switching to `active` requires non-empty description; audited `scheme.created`/`scheme.updated`. |
| `GET /admin/schemes/{scheme_id}/versions` | Paginated version summaries for the scheme (newest academic year first). |
| `POST /admin/schemes/{scheme_id}/versions` | `{academic_year, version_label, clone_from_version_id?, guideline_title?, guideline_date?, guideline_url?, source_notes?, effective_from?, effective_to?}`. Always creates a `draft`; duplicate `(scheme, academic_year, version_label)` → 409 `CONFLICT`; `clone_from_version_id` must belong to the same scheme (422 otherwise, 404 if absent) and copies metadata unless overridden plus every rule, form field, document requirement, benefit component and workflow stage/transition. Dates validated (`effective_from <= effective_to`, 422). 201 full bundle. Audited `scheme_version.created`. |
| `GET /admin/scheme-versions/{version_id}` | Full bundle: `{id, scheme_id, scheme_code, academic_year, version_label, status, guideline_title, guideline_date, guideline_url, source_notes, effective_from, effective_to, created_by, created_at, activated_at, retired_at, counts:{rules, form_fields, document_requirements, benefit_components, workflow_stages, workflow_transitions}, rules:[…], form_fields:[…], document_requirements:[…], benefit_components:[…], workflow?}`. |
| `PATCH /admin/scheme-versions/{version_id}` | Metadata only (`guideline_title`, `guideline_date`, `guideline_url`, `source_notes`, `effective_from`, `effective_to`) and only while `draft`; other statuses → 409 `INVALID_STATE`. Audited `scheme_version.updated`. |
| `POST /admin/scheme-versions/{version_id}/activate` | `draft` only (else 409 `INVALID_STATE`). Validates via the same validators used by seeding: ≥1 active rule and at least one active rule in each of `eligibility` and `renewal`; every active rule valid (dotted `field_key` in an allowed namespace, registered operator, expected value rules, valid severity/applies_when, non-empty `source_reference`); ≥1 active form field for `fresh` and for `renewal`, each valid; ≥1 active document requirement covering `fresh` and `renewal` (`both` counts for both), each valid; ≥1 active benefit component, each valid (additive fixed kinds require `rate`, monthly also `months`; non-additive kinds require `is_additive=false`); workflow present with valid stages (terminal `APPROVED` and `REJECTED` stages with `is_terminal=true`/`is_review_stage=false`, ≥1 other review stage) and transitions (known stage keys, non-empty `allowed_role_codes` restricted to officer roles — never `STUDENT`/`ADMIN`, registered action keys `verify_forward`/`request_correction`/`remark`/`recommend_approve`/`recommend_reject`/`reject`/`approve`, `approve`→`APPROVED`, `reject`→`REJECTED`, `request_correction` targeting the correction sentinel with items + reason, `remark` self-transition with remarks, last review stage defining `approve` + `reject`, earlier review stages forwarding). Any issue → 422 `VALIDATION_ERROR` with `details:[{field, issue}]` and nothing changes. On success: any previous `active` version for the same scheme + academic year is retired first, this version becomes `active` with `activated_at`, audited `scheme_version.activated` (metadata lists retired version ids). Never modifies applications bound to older versions. |
| `POST /admin/scheme-versions/{version_id}/retire` | `active` only (draft/retired → 409 `INVALID_STATE`); sets `retired` + `retired_at`; audited `scheme_version.retired`. Retired versions are permanent history. |
| `GET/POST /admin/scheme-versions/{version_id}/rules` | List (paginated) / create rule: `{rule_set:'eligibility'\|'renewal', rule_code (≤24), sequence, name, description?, field_key, operator, expected_value?, severity:'mandatory'\|'conditional'\|'informational'\|'not_evaluated'\|'exception', failure_result?, applies_when?, pass_message?, fail_message?, missing_message?, source_reference, notes?}`. Create is draft-only; duplicate `(rule_set, rule_code)` on the version → 409 `CONFLICT`; schema/DSL errors → 422 `VALIDATION_ERROR`. 201. |
| `PATCH/DELETE /admin/rules/{rule_id}` | Draft-only (else 409 `INVALID_STATE`). PATCH is partial and accepts `is_active` to reactivate; the merged row is re-validated (422 on failure); uniqueness conflicts → 409 `CONFLICT`. DELETE deactivates (`is_active=false`) and returns the row. Audited `scheme_rule.created/updated/deactivated`. |
| `GET/POST /admin/scheme-versions/{version_id}/form-fields`; `PATCH/DELETE /admin/form-fields/{id}` | Form fields: `{application_type:'fresh'\|'renewal', field_key, section, label, input_type, required, options?, validation?, help_text?, sequence}`; choice input types need non-empty `options:[{value,label}]`. Same draft-only, validation, uniqueness (`application_type`+`field_key`), conflict and audit (`scheme_form_field.*`) rules. |
| `GET/POST /admin/scheme-versions/{version_id}/document-requirements`; `PATCH/DELETE /admin/document-requirements/{id}` | Document slots: `{application_type:'fresh'\|'renewal'\|'both', slot_key, label, description?, requirement_type:'mandatory'\|'conditional'\|'informational', condition? (required for conditional, DSL validated), accepted_formats (non-empty), max_size_mb?, expected_document_type?, sequence, ai_validation_policy?, source_reference}`. Same draft-only / validation / uniqueness (`application_type`+`slot_key`) / audit (`scheme_document_requirement.*`) rules. |
| `GET/POST /admin/scheme-versions/{version_id}/benefit-components`; `PATCH/DELETE /admin/benefit-components/{id}` | Benefit components: `{component_key, label, calc_kind:'per_month_fixed'\|'per_year_fixed'\|'reference_only'\|'percent_tier'\|'fee_cap_reference', applies_to?, rate?, months?, params?, is_additive, reference_note?, source_reference, sequence}`. Additive fixed kinds contribute to simulated totals; other kinds must be `is_additive=false` (ADR-021). Same draft-only / validation / uniqueness (`component_key`) / audit (`scheme_benefit_component.*`) rules. |
| `GET/PUT /admin/scheme-versions/{id}/workflow` | GET returns `{id, scheme_version_id, version_label, status, notes, stages:[{id, stage_key, label, sequence, is_review_stage, is_terminal, description}], transitions:[{id, from_stage_key, action_key, to_stage_key, allowed_role_codes, requires_reason, requires_remarks, requires_correction_items, condition, sequence, is_active}]}` (404 if no workflow). PUT (draft-only) replaces the bundle: `{version_label?, status?, notes?, stages:[{stage_key, label, sequence, is_review_stage, is_terminal, description?}], transitions:[{from_stage_key, action_key, to_stage_key, allowed_role_codes, requires_reason?, requires_remarks?, requires_correction_items?, condition?, sequence?}]}`; validates with the same `validate_workflow` rules as activation (stage keys, terminal/review stages, transition targets, action vocabulary, officer role codes, conditions) → 422 `VALIDATION_ERROR` on failure; audited `scheme_workflow.replaced`. |

Error `details` for configuration validation have the shape `[{ "field": "rules.PM001" | "workflow" | "description" | …, "issue": "human-readable explanation" }]`. All create/update/activate/retire actions record audit rows with actor, entity and before/after-relevant metadata.

### 11.5 Operations, finance simulation, audit
| Method & path | Purpose |
|---|---|
| `GET /admin/applications?scheme_code=&status=&stage_key=&ai_status=&is_unassigned=&academic_year=&q=` | Read-only monitoring across all applications |
| `GET /admin/applications/{id}` | Read-only full detail (same projection as officer detail + scope-agnostic) |
| `POST /admin/applications/{id}/reroute` | Recompute `is_unassigned` for current stage; audited |
| `POST /admin/applications/{id}/rerun-ai` | Enqueue `full_rerun` if none active; audited |
| `GET /admin/sanctions?scheme_code=&payment_status=&academic_year=` | Simulated finance list |
| `GET /admin/sanctions/{id}` | Sanction + transactions + histories |
| `POST /admin/sanctions/{id}/payments` | `{outcome: "success"|"failure"|"returned"|"default"}` → creates next attempt transaction via simulated provider; only for `ACTIVE` sanction; returns transaction |
| `POST /admin/payments/{transaction_id}/retry` | `{outcome: "success"|"failure"|"returned"|"default"}` → new attempt on same sanction (only when last transaction is `FAILED`/`RETURNED`); returns transaction |
| `GET /admin/audit-logs?actor_user_id=&action=&entity_type=&entity_id=&from=&to=&page=` | Filtered audit log |
| `GET /admin/audit-logs/export?format=csv&...` | CSV export of filtered logs (no secrets) |
| `GET /admin/integrations` / `PATCH /admin/integrations/{provider_key}` | View/update mode (`manual`/`mock` only) and enabled flag; `live` rejected with 422 `INTEGRATION_UNAVAILABLE`; audit |
| `GET /admin/settings` / `PATCH /admin/settings` | Allow-listed keys (active academic year, upload limits display, maintenance announcement, simulation defaults) |
| `GET /admin/reports/analytics?scheme_code=&academic_year=` | Counts by scheme/status/stage/district; AI flag frequency; average turnaround by stage; no raw personal fields |

## 12. Health

| Method & path | Access | Purpose |
|---|---|---|
| `GET /health` | public | Liveness `{status:"ok", version}` |
| `GET /api/v1/health` | public | Readiness with DB `SELECT 1` and storage root writable check (boolean only) |

## 13. Key payload examples

### 13.1 Submit response (`POST /applications/{id}/submit`) — 200
```json
{
  "id": "0b9d…",
  "application_no": "PM-2025-26-000042",
  "scheme_id": "…", "scheme_version_id": "…",
  "academic_year": "2025-26", "application_type": "fresh",
  "status": "AI_PROCESSING", "current_stage_key": null,
  "ai_status": "QUEUED",
  "submitted_at": "2026-12-27T10:15:30Z",
  "revision_no": 1, "row_version": 4
}
```

### 13.2 Officer action request
```json
{
  "action": "request_correction",
  "reason": "Bank passbook page is blurred; please upload a clear copy.",
  "correction_items": [
    { "item_type": "document", "slot_key": "bank_passbook", "description": "Upload a clear front page showing account holder name and IFSC.", "required": true }
  ],
  "row_version": 6
}
```

### 13.3 Eligibility pre-check response
```json
{
  "overall": "INCOMPLETE_INFORMATION",
  "disclaimer": "Preliminary check based on the information you entered. Not a government decision. Final decisions are made by authorised officers.",
  "scheme_version": { "id": "…", "version_label": "Guidelines 2022 (2021-22 to 2025-26)" },
  "evaluated_at": "2026-12-27T10:00:00Z",
  "results": [
    { "rule_code": "PM001", "name": "ST Category", "outcome": "PASS", "message": "Applicant belongs to a Scheduled Tribe.", "field_key": "profile.category", "source_reference": "Guideline §3.2" },
    { "rule_code": "PM004", "name": "Family Income Ceiling", "outcome": "MISSING_INFORMATION", "message": "Family income details are incomplete.", "field_key": "derived.family_income_total", "source_reference": "Guideline §3.2" }
  ]
}
```

### 13.4 Verification report summary (officer projection)
```json
{
  "report_id": "…",
  "overall_status": "processed",
  "pipeline_version": "ai-pipeline-0.1.0",
  "generated_at": "2026-12-27T10:16:02Z",
  "summary": { "documents_total": 5, "documents_processed": 5, "needs_reupload": 0, "findings": { "review_required": 2, "warning": 1, "info": 3 } },
  "manual_review_recommended": true
}
```

## 14. Endpoint construction rules for Phase 2+

- Router files mirror the prefixes above; every route declares `response_model` and required permission dependency.
- Mutating endpoints accepting `row_version` return 409 `CONFLICT` on stale versions (applications, reviews, actions).
- Any new endpoint added later must be appended to this document in the same commit.
