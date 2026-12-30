# 05 — Workflow, Lifecycle and Routing Design

> Status: Phase 1 design (27 Dec 2026). Implements APP-01…09, OFF-01…10, FIN-01…06, CFG-11/12. ADR-011. Per-scheme chains below are **provisional configuration derived from repository research**; they are seeded in Phase 4 as data and flagged `[Pending verification]` where OQ-07/OQ-08 are open.

## 1. Two layers of state

| Layer | Stored in | Values |
|---|---|---|
| **Application status** (coarse) | `applications.status` | `DRAFT`, `SUBMITTED` (reserved transitional), `AI_PROCESSING`, `CORRECTION_REQUIRED`, `UNDER_REVIEW`, `APPROVED`, `REJECTED`, `WITHDRAWN` |
| **Review stage** (where in UNDER_REVIEW) | `applications.current_stage_key` | `INSTITUTION_REVIEW`, `DISTRICT_REVIEW`, `STATE_REVIEW`, `MINISTRY_REVIEW`, `COMMITTEE_REVIEW`; terminal marker `APPROVED`/`REJECTED` |
| Document/AI processing | `applications.ai_status` + per-document results | `NOT_STARTED`, `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`, `NEEDS_REUPLOAD` |
| Payment | `sanctions` + `payment_transactions.status` | separate entity: none → `PENDING` → `PROCESSING` → `SUCCESS`/`FAILED`/`RETURNED` |

Application status changes always append `status_history`; `UNDER_REVIEW` + stage is shown to users as a human label (e.g. “Under review — District Nodal Officer”).

## 2. Application lifecycle state machine (code-enforced)

```mermaid
stateDiagram-v2
    [*] --> DRAFT: create (owner)
    DRAFT --> DRAFT: update form / upload docs
    DRAFT --> [*]: delete (owner, revision 0)
    DRAFT --> AI_PROCESSING: submit (validated)
    AI_PROCESSING --> UNDER_REVIEW: AI job completed / failed-after-retries
    UNDER_REVIEW --> UNDER_REVIEW: remark / finding override (no stage change)
    UNDER_REVIEW --> CORRECTION_REQUIRED: request_correction (officer)
    CORRECTION_REQUIRED --> AI_PROCESSING: resubmit (student)
    CORRECTION_REQUIRED --> REJECTED: reject (officer, if configured)
    UNDER_REVIEW --> APPROVED: approve (authorised final role)
    UNDER_REVIEW --> REJECTED: reject (authorised role, reason)
    UNDER_REVIEW --> WITHDRAWN: student withdraw (only if configured)
    CORRECTION_REQUIRED --> WITHDRAWN: student withdraw (only if configured)
    APPROVED --> [*]
    REJECTED --> [*]
    WITHDRAWN --> [*]
```

Rules:
- `SUBMITTED` is retained in the enum for history/extension but submissions transition directly to `AI_PROCESSING` in v1.
- While `AI_PROCESSING`, student and officers cannot edit/act; the worker completion (or failure after attempts) moves to `UNDER_REVIEW`.
- Corrections are always resolved by resubmission (`CORRECTION_REQUIRED → AI_PROCESSING → UNDER_REVIEW`), never by direct approve or direct rejection (a rejection from `CORRECTION_REQUIRED` is not a configured transition; officers who wish to reject after an unresolved correction may only do so if a future verified workflow explicitly configures it — default config has no outgoing reject from `CORRECTION_REQUIRED`; the application remains `CORRECTION_REQUIRED` until resubmission or withdrawal).
- `WITHDRAWN` default: allowed only for `DRAFT` (via delete) and only for submitted apps if the seeded workflow adds a withdrawal permission; default seeded value = **configured per scheme (off unless research supports it)**. Student UI shows withdraw only when the action is configured for the current stage.
- Student edits after submission only via correction items; form keys not named in open correction items remain locked.

## 3. Submit transaction (APP-04)

Service `ApplicationService.submit(application_id, actor)`:
1. Load app FOR UPDATE; verify owner, `status='DRAFT'`, scheme version still `active`.
2. Validate `form_data` against active `form_fields` for application type: required fields present, types/options valid.
3. Resolve current documents per slot; run document completeness gate (§04 doc §9) — mandatory current document required; conditional required when condition true.
4. If `application_type='renewal'`: require `prior_application_id` belonging to student and same scheme, status `APPROVED` (rule details `[Pending verification]`; repository renewal rules evaluated after AI too).
5. Assign `application_no` (sequence per scheme prefix + academic year, generated under transaction; retry on unique conflict).
6. `revision_no += 1`; create `application_revisions` snapshot (form_data + current document ids + sha256s); increment `row_version`.
7. Set `status='AI_PROCESSING'`, `ai_status='QUEUED'`, `submitted_at=now()` (first time), `current_stage_key=null`, `is_unassigned=false`.
8. Insert `processing_jobs` (`initial_processing`), `status_history` (`DRAFT → AI_PROCESSING`, action `submit`), notification to student, audit log.
9. Commit. API returns app. Worker takes over asynchronously.

## 4. Workflow configuration model

Per `scheme_version_id`, a `workflow_definition` has stages (`workflow_stages`) and transitions (`workflow_transitions`). Seeded review stages have `is_review_stage=true` and ordered `sequence`; terminal stage rows `APPROVED`/`REJECTED` are `is_terminal=true`.

**Actions (vocabulary):**

| `action_key` | Meaning | Transition effect | Required inputs |
|---|---|---|---|
| `verify_forward` | Officer verifies at current stage and forwards | To next review stage in configured chain (or `APPROVED` if configured as final verify+recommend) | `remarks` optional (config) |
| `request_correction` | Send back for student correction | `status=CORRECTION_REQUIRED`; `return_stage_key` = current stage; open correction request with ≥1 item | `reason` (summary) + `correction_items` |
| `remark` | Record note without changing status/stage | None (still writes `officer_reviews` + audit; not a transition row? Represented as action with self-transition `to_stage_key=from_stage_key`) | `remarks` required |
| `recommend_approve` | Recommend approval to a later role | Move to next configured stage (e.g. committee → ministry) with recommendation recorded | optional remarks |
| `recommend_reject` | Recommend rejection; final rejection by authorised role later or same role if configured | To next stage / remains, recommendation recorded; only a `reject` action changes status to REJECTED | `reason` required |
| `reject` | Final rejection | `status=REJECTED`, stage `REJECTED`, `is_unassigned=false` | `reason` required |
| `approve` | Final approval/sanction | `status=APPROVED`, stage `APPROVED`; creates sanction (Phase 10) | optional remarks; actor role must be in allowed roles |

`to_stage_key='__CORRECTION__'` is a sentinel for `request_correction`; `remark` uses `from_stage_key` as `to_stage_key`. `verify_forward` from the last review stage without an explicit next review stage is rejected by the validator (last stage must define `approve`/`reject` or forward to a decision stage). The workflow bundle is validated on save (draft versions only).

**Actor role check:** transition `allowed_role_codes` must include caller’s role AND caller must hold an active assignment covering the application scope for this stage (§6). Role membership alone is insufficient.

## 5. Provisional seeded chains (Phase 4, marked in `source_reference`/`notes`)

These are **configuration for the prototype, derived from repository summaries**; they do not claim current AP/NFST practice (OQ-07, OQ-08).

| Scheme version (research) | Stage chain | Actions per stage (role) |
|---|---|---|
| Pre-Matric (guideline 2022) | `INSTITUTION_REVIEW` → `DISTRICT_REVIEW` → `STATE_REVIEW` → terminal `APPROVED`/`REJECTED` | Institution: `verify_forward`, `request_correction`, `remark`, (reject? repository shows institute “verify, reject or mark defective” → allow `reject` at institution too, reason required) · District: `verify_forward`, `request_correction`, `remark`, `reject` · State: `approve`, `reject`, `request_correction`, `remark` |
| Post-Matric (guideline 2023) | `INSTITUTION_REVIEW` → `DISTRICT_REVIEW` → `STATE_REVIEW` → terminal `APPROVED`/`REJECTED` (State/UT sanction) | Same pattern as Pre-Matric; `[Pending verification]` district stage applicability |
| NFST (revised guidelines 2026-27) | `INSTITUTION_REVIEW` → `MINISTRY_REVIEW` → `COMMITTEE_REVIEW` → terminal `APPROVED`/`REJECTED` | Institution (University Nodal/Verification Officer): `verify_forward`, `request_correction`, `remark`, `reject` · Ministry: `verify_forward` (to committee), `recommend_reject`, `request_correction`, `remark` · Committee: `recommend_approve` to Ministry final? — **Simplified v1**: Committee `approve`/`reject` final (selection committee selects; Ministry issues letter) or Ministry final approval after committee recommendation. **Chosen v1 config:** Committee: `recommend_approve` → `MINISTRY_REVIEW`? A cycle is confusing. Use linear chain `INSTITUTION_REVIEW → MINISTRY_REVIEW (scrutiny) → COMMITTEE_REVIEW (recommendation) → MINISTRY_FINAL` would need a second ministry stage. To keep stages simple: **v1 NFST chain:** `INSTITUTION_REVIEW → MINISTRY_REVIEW → COMMITTEE_REVIEW → terminal` where Committee holds `approve` (final selection) and Ministry finalises award letter in operations; flagged `[Pending verification]` OQ-07. Alternative linear order with final approval by Ministry after committee recommendation can be configured as `... → COMMITTEE_REVIEW → MINISTRY_REVIEW` if research confirms; the engine supports revisiting the same stage key only if separate stages exist — not in v1. Note this limitation. |
| Top Class, NOS | none | Not seeded; `research_pending` |

Role codes used: `INSTITUTION_OFFICER` for institution stage; `DISTRICT_OFFICER` district; `STATE_OFFICER` state; `CENTRAL_OFFICER` ministry; `SELECTION_COMMITTEE` committee.

> Note for Phase 4: if NFST needs both Ministry scrutiny before and Ministry approval after the Committee, add a distinct stage key `MINISTRY_APPROVAL` (StageKey enum + seed) rather than reusing `MINISTRY_REVIEW` twice. This is a cheap extension; recorded here so Phase 4 decides with the verified guideline.

## 6. Officer routing and scoping

### 6.1 Scope resolution

An assignment matches an application when ALL hold:
- `assignment.status='active'` AND `valid_from <= today` AND (`valid_to IS NULL OR valid_to >= today`)
- `assignment.role_code` equals caller’s role that is permitted at the stage
- `assignment.scheme_id IS NULL OR assignment.scheme_id = application.scheme_id`
- Scope key matches step function below.

| Stage | `scope_type` | Matched value |
|---|---|---|
| `INSTITUTION_REVIEW` | `institution` | `application.institution_id = assignment.institution_id` |
| `DISTRICT_REVIEW` | `district` | `assignment.state_code = institution.state_code AND assignment.district = institution.district` (institution district default; configurable via `workflow_transitions.condition.routing_district='domicile'` → student’s `profile.domicile_state_code`/`domicile_district`; `[Pending verification]` OQ-08) |
| `STATE_REVIEW` | `state` | `assignment.state_code = student_profile.domicile_state_code` (**student domicile State, not institution State**) |
| `MINISTRY_REVIEW` | `ministry` | any active assignment with role + scheme match |
| `COMMITTEE_REVIEW` | `committee` | any active assignment with role + scheme match |

Queue visibility for an officer = applications in `UNDER_REVIEW` whose `current_stage_key` is one of the stages where their active assignments match. Admin monitoring sees all. `pending correction` apps are not in officer queues until resubmitted.

### 6.2 Routing on transition

After each transition to a review stage:
1. Compute whether at least one active assignment matches (query above).
2. If yes: `is_unassigned=false`, `unassigned_reason=null`; notify? (officer notifications optional, not required v1 — notification generated for student on stage change).
3. If no: `is_unassigned=true`, `unassigned_reason='no_active_assignment'`; application stays in stage and appears in admin unassigned queue; audit/notification to admins (in-app + admin dashboard count).
4. Never auto-pick an officer, never drop/auto-reject, never fall back to a different State.

When an assignment is created/revoked, admin can call `POST /admin/applications/{id}/reroute` or a batch recalculation job computes `is_unassigned` for all `UNDER_REVIEW` apps (Phase 9: `RoutingService.recompute_unassigned()`); revocation does **not** remove already-recorded reviews; it only affects future access/queues (officers who lose access can no longer open/act; history stays).

### 6.3 Administrative recovery

- Reassign queue: no per-officer ownership in v1 — applications are queue-based per stage. Recovery = create/fix assignment, then reroute flag.
- AI re-run allowed at officer/admin with scoped checks only when no active job exists.

## 7. Correction loop

1. Officer `request_correction` (or AI finding requires action → officer-initiated request; AI itself never creates a correction without officer? Requirement OFF-05 says correction request creates items; AI flags appear as findings; design: when AI report has `findings` with `blocking`/`review_required` requiring student action, application still routes to first review stage; officer can one-click “request correction” using prefilled items derived from AI findings; **no automatic student-facing correction solely from AI** in v1 to keep humans in the loop. Document this interpretation of AI advisory-only).
2. Service creates `correction_requests` (`return_stage_key=current stage`, source `officer`), `correction_items`, sets `status=CORRECTION_REQUIRED`, keeps `current_stage_key` as the stage to return to (stored also on request), clears `is_unassigned`, adds history/notification/audit.
3. Student sees items on dashboard and application page; edits allowed only named field keys; document items require replacing/uploading the named slot; `POST /resubmit` validates every required item:
   - field item: non-empty valid value present in `form_data`;
   - document item: a current document exists for the slot uploaded **after** the correction request creation (or explicitly confirmed unchanged? default: must be replaced).
4. Resubmit creates new revision, marks correction request `resolved` with `resolved_by_revision_no`, enqueues `document_rerun` for changed slots (+ comparisons/report regeneration) or `full_rerun` if form fields changed; status → `AI_PROCESSING`.
5. Worker completes → status `UNDER_REVIEW`, `current_stage_key = correction_request.return_stage_key`; routing evaluated again; notifications/audit.

Original documents, previous revisions, prior reports/findings remain stored (DOC-06).

## 8. Finding overrides

`POST /officer/findings/{finding_id}/override` inserts `finding_overrides`, updates finding `status` to `overridden`/`acknowledged`; officer must provide reason. AI finding row/text is never edited. Reports remain as generated (new report after rerun is a new row).

## 9. Sanction and simulated payment hook (Phase 10)

On `approve` action, within the same transaction after status update:
- `BenefitService.compute_breakdown(application, scheme_version)` returns `{items:[{component_key, label, calc_kind, rate, months, amount, included_in_total, reference_note, source_reference}], total_amount, config_version}` using `benefit_components` and context (hosteller, course_group, disability, tenure year for NFST etc. as configured). `reference_only`/`fee_cap_reference`/`percent_tier` components are informational unless verified and marked additive.
- Insert `sanctions` (unique application_id; `is_simulated=true`), status `ACTIVE`, audit + notification.
- Payment transactions are **not** auto-created on approval unless `system_settings` enables auto-initiate simulation; default: admin/officer initiates via `POST /admin/sanctions/{id}/payments` with deterministic `outcome` scenario (`default` = success), creating `payment_transactions` via `SimulatedPaymentProvider` (fictional `SIMTXN-YYYYMMDD-######`), status `PENDING → PROCESSING → SUCCESS/FAILED/RETURNED`, with `payment_status_history` and notification.
- Retry: allowed when latest transaction is `FAILED`/`RETURNED`; creates attempt_no+1; previous attempts retained.
- Application status is **never** changed by payment outcomes; payment status is never inferred from application status.

## 10. Officer review detail projection (OFF-03)

`GET /officer/applications/{id}` returns assembled JSON:
- `application`: summary + form_data + status/stage/ai_status + flags;
- `student`: name, synthetic student_code, profile summary;
- `institution`: record + eligibility/program/empanelment snapshot (or “not configured/not captured”);
- `documents`: current versions (slot, label, state, AI class/confidence, quality, links to file endpoint) + history;
- `ai_report`: summary + findings (id, type, severity, message, evidence) + comparisons + extracted fields per doc (with confidence bands);
- `rule_evaluation`: latest persisted result;
- `reviews`: prior reviews (officer display name, role, stage, action, remarks, timestamps);
- `timeline`: status history;
- `available_actions`: derived from workflow transitions for current stage + caller role.

## 11. Notification events

`application_submitted`, `ai_completed`, `ai_failed`, `correction_requested`, `correction_resolved` (on resubmit), `stage_changed` (to student; no officer PII), `application_approved`, `application_rejected`, `payment_updated`. In-app only; stored in `notifications` with dedupe key. Each notification creation is part of the triggering transaction.

## 12. Performance/consistency notes

- Queue queries filter on `(status, current_stage_key)` plus EXISTS scope predicates; indexes from 02-document support this.
- Transition execution locks the application row `FOR UPDATE` and checks `row_version`; concurrent officer actions → one succeeds, other 409.
- Status history and reviews are append-only; timeline assembled by query ordered by `created_at, id`.
