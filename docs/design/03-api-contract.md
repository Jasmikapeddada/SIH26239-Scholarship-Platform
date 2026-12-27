# 03 — API Contract (REST, `/api/v1`)

> Status: Phase 1 contract baseline (27 Dec 2026). Implementation in Phase 3+ must follow this; changes go through this document + ADR.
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
| 409 | `INVALID_STATE` | action not allowed from current status/stage |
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
| `POST /auth/refresh` | cookie | – | Rotates refresh token, returns new access token; reuse of revoked token → 401 and revoke family |
| `POST /auth/logout` | cookie/bearer | – | Revokes refresh token, clears cookie; 204 |
| `POST /auth/forgot-password` | public | `{email}` | Always 202 `{message}`; dev/test only may include `dev_token` when `ENV=development` |
| `POST /auth/reset-password` | public | `{token, new_password}` | Single-use token; bumps `token_version`; revokes sessions |
| `POST /auth/change-password` | authenticated | `{current_password, new_password}` | Bumps `token_version`, revokes refresh tokens, returns fresh tokens/cookie |
| `GET /auth/me` | authenticated | – | `{id, email, full_name, roles:[codes], permissions:[codes], status, must_change_password, student_profile?/officer_profile?}` |

User object returned in auth responses: `{id, email, full_name, mobile, roles, status}`. No permissions enumeration for unauthenticated callers.

## 4. Public — `/public`

| Method & path | Purpose |
|---|---|
| `GET /public/schemes` | Catalogue: active schemes (verified summary, guideline refs) + `research_pending` entries (`MOTA_TOP_CLASS_ST`, `MOTA_NOS_ST`) with `status` and `catalogue_note`; never fake rules/rates |
| `GET /public/schemes/{code}` | Public detail for active scheme: description, guideline reference, verified high-level eligibility/benefits/document checklist text from active version; 404 for unknown; research-pending returns `{code, name, status:'research_pending', catalogue_note}` only |
| `GET /public/meta` | `{active_academic_year? or configured academic years, states:[{code,name}], disclaimer}` |

## 5. Student — `/students/me` (role `STUDENT`, own data only)

| Method & path | Purpose / body |
|---|---|
| `GET /students/me/profile` | Profile + `missing_fields` for completeness indicator |
| `PUT /students/me/profile` | Update allowed profile fields (all synthetic); validation of ranges/enums; 200 updated profile |
| `GET /students/me/dashboard` | `{student_code, profile_completeness, active_applications_count, corrections_pending_count, unread_notifications, applications:[{id, application_no, scheme:{code,short_name}, academic_year, application_type, status, current_stage_label, ai_status, payment_summary:{status, amount}|null, updated_at}], next_actions:[...]}` |
| `POST /students/me/eligibility-precheck` | Body `{scheme_code, academic_year, application_type, application_id?}` — builds context from profile (+ application draft/form data if `application_id` belongs to caller); returns `{overall, evaluated_at, scheme_version:{id, version_label}, results:[{rule_code, name, outcome, message, field_key, source_reference}]}`; persisted as `rule_evaluations` with `application_id` nullable. Preliminary-only flag `disclaimer` in response. |

## 6. Scheme discovery for applicants — `/schemes`

| Method & path | Access | Purpose |
|---|---|---|
| `GET /schemes/{code}/config?academic_year=&application_type=` | STUDENT | Resolves active `scheme_version` for year (404 if none; 409 `SCHEME_NOT_OPEN` for `research_pending`/inactive); returns `{scheme_version_id, scheme:{code,name}, academic_year, application_type, form_fields:[...ordered], document_requirements:[...], benefit_components:[...display only], workflow_summary:[{stage_key,label,sequence}]}` |
| `GET /schemes/{code}/document-checklist?academic_year=&application_type=` | STUDENT, officers | Lightweight checklist view |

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

## 8. Documents — `/applications/{id}/documents`, `/documents/{id}`

| Method & path | Access | Purpose |
|---|---|---|
| `GET /applications/{id}/documents` | owner, scoped officers, admin | Current documents grouped by slot with version history metadata (no binary, no storage_key) |
| `POST /applications/{id}/documents` | owner; app in `DRAFT` or `CORRECTION_REQUIRED` | `multipart/form-data`: `slot_key`, `file`. Validates slot is configured for scheme/type; extension allow-list, magic-byte sniff, size limit, decodable image/PDF header, non-empty; checksum; stores; supersedes previous current for slot (new `version_no`); returns document metadata (201). Errors: 413/415/422 with clear message; duplicate checksum in same application recorded as flag. |
| `DELETE /documents/{id}` | owner; app `DRAFT` only and doc is current | Removes draft document (both row and stored file only if draft never submitted); non-draft → 409 `INVALID_STATE` |
| `GET /documents/{id}/file?disposition=inline\|attachment` | owner (any own app), scoped officer for apps in their scope, admin | Streams original bytes with detected content type, `Content-Disposition`, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`; audit `document.viewed`. 404 if unauthorised or absent. |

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

### 11.4 Scheme configuration (draft → active → retired)
| Method & path | Purpose |
|---|---|
| `GET /admin/schemes` / `POST /admin/schemes` / `PATCH /admin/schemes/{id}` | Scheme catalogue entries |
| `GET/POST /admin/schemes/{id}/versions` | List / create draft version (`clone_from_version_id?` for new year) |
| `GET /admin/scheme-versions/{id}` | Full bundle: metadata, rules, form fields, document requirements, benefit components, workflow |
| `PATCH /admin/scheme-versions/{id}` | Metadata (guideline title/date/url, notes) while draft |
| `POST /admin/scheme-versions/{id}/activate` | Allowed only for `draft`; validates completeness (rules active, doc slots, form fields, workflow has initial review stage + terminal transitions); retires previous active version for same scheme+academic_year; audit. Never modifies applications already bound to old version. |
| `POST /admin/scheme-versions/{id}/retire` | `active → retired` |
| `GET/POST /admin/scheme-versions/{id}/rules` | List/create (`rule_set` eligibility or renewal) |
| `PATCH/DELETE /admin/rules/{rule_id}` | Update/deactivate (only when parent version is `draft`; active versions immutable → clone to new draft version) |
| `GET/POST /admin/scheme-versions/{id}/form-fields`; `PATCH/DELETE /admin/form-fields/{id}` | Same draft-only rule |
| `GET/POST /admin/scheme-versions/{id}/document-requirements`; `PATCH/DELETE /admin/document-requirements/{id}` | Same |
| `GET/POST /admin/scheme-versions/{id}/benefit-components`; `PATCH/DELETE /admin/benefit-components/{id}` | Same |
| `GET/PUT /admin/scheme-versions/{id}/workflow` | Replace workflow stages+transitions bundle on a draft version; server validates references, terminal `APPROVED`/`REJECTED`, allowed role codes, action keys |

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
