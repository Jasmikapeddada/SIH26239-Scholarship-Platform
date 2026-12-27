# 04 — Rules Engine Design (Deterministic, Explainable, Versioned)

> Status: Phase 1 design (27 Dec 2026). Implements requirements CFG-03…08, ELIG-01…06, APP-04. ADR-004.
> Package location: `backend/app/engines/rules/` (pure Python; no FastAPI imports). Rules are **data** in `scheme_rules`; the engine is **code**.

## 1. Why deterministic

Eligibility criteria and document validation are official conditions with legal/policy meaning. An ML model cannot provide an auditable answer. The engine therefore evaluates explicit operators against structured facts and returns, per rule, an outcome + message + source reference. AI/OCR only supplies extracted field values that may become facts for comparison or manual review; it never decides outcomes.

## 2. Concepts

| Concept | Meaning |
|---|---|
| **Rule** | One row in `scheme_rules` (`rule_code`, `rule_set`, `field_key`, `operator`, `expected_value`, `severity`, `failure_result`, optional `applies_when`, messages, `source_reference`) |
| **Rule set** | `eligibility` or `renewal`; evaluated separately. Only renewal applications evaluate `renewal` rules (and eligibility rules applicable to renewal year as configured) |
| **Fact** | A named value resolved from a data source, e.g. `profile.category = "ST"`, `derived.family_income_total = 240000`, `institution.eligibility_status = "verified_eligible"` |
| **Fact resolver** | Resolves `field_key` paths from the `EvaluationContext`; missing path → `MISSING` sentinel (distinct from `null`/`false`/`0`) |
| **Derived fact** | Computed fact registered in code from raw facts (see §4) |
| **Condition expression (`applies_when`)** | JSON DSL evaluated by the engine to decide whether a rule applies (e.g. disability allowance only when `profile.disability_status = true`); never Python `eval` |
| **Outcome** | `PASS`, `FAIL`, `MISSING_INFORMATION`, `MANUAL_REVIEW`, `NOT_APPLICABLE` |
| **Overall** | Aggregated preliminary/eligibility result: `ELIGIBLE`, `NOT_ELIGIBLE`, `INCOMPLETE_INFORMATION`, `MANUAL_REVIEW_REQUIRED` |

## 3. Evaluation context (`EvaluationContext`)

Built by `ContextBuilder` from: student profile, application (`application_type`, `academic_year`, `form_data`), optional institution/program/empanelment records, optional document-derived verified values (only in officer-side re-evaluation).

Namespace layout (dot paths in `field_key`):

| Namespace | Example keys | Source |
|---|---|---|
| `profile.*` | `profile.category`, `profile.domicile_state_code`, `profile.guardian_status`, `profile.father_annual_income`, `profile.mother_annual_income`, `profile.guardian_annual_income`, `profile.disability_status`, `profile.disability_percent`, `profile.bank_account_active`, `profile.bank_aadhaar_linked`, `profile.bank_mobile_linked`, `profile.tribe_name`, `profile.is_pvtg` | `student_profiles` |
| `form.*` | scheme-specific answers, e.g. `form.class_level`, `form.course_level`, `form.course_group`, `form.hosteller`, `form.study_mode`, `form.qualifying_exam`, `form.other_scholarship`, `form.repeating_class`, `form.years_since_admission`, `form.admission_date` | `applications.form_data` validated against `form_fields` |
| `institution.*` | `institution.eligibility_status`, `institution.management_type`, `institution.recognition_valid`, `institution.course_approved`, `institution.state_empanelled` | registry tables for the application’s institution/scheme/year; `MISSING` when unset |
| `documents.*` | `documents.income_certificate.valid`, `documents.income_certificate.matches_declared_income`, `documents.qualifying_marksheet.present` | derived from document completeness + AI/verified extraction; `MISSING` before upload/AI |
| `application.*` | `application.application_type`, `application.academic_year` | application row |
| `derived.*` | see §4 | computed |

**Precedence and conflict [Design]:** declared values (`profile`/`form`) and document-extracted values are never silently overwritten. The context builder exposes extracted values under `documents.*` and matching flags. If a rule consumes a declared fact that conflicts with a document fact, the engine emits an additional synthetic finding `MANUAL_REVIEW` (rule `SYSTEM_CONFLICT`) for that rule rather than trusting either value automatically. The evaluation result carries `conflicts: [{field_key, declared, extracted, source_document}]`.

## 4. Derived facts (code registry)

| Derived key | Computation | Missing behaviour |
|---|---|---|
| `derived.family_income_total` | Sum of `profile.father_annual_income` + `profile.mother_annual_income` when both parents working; surviving parent only when `guardian_status='one_parent_alive'`; if `guardian_status='orphan_supported_by_guardian'` the value is **not applicable** (income rules are skipped by `applies_when`, see §7) | `MISSING` if required parent income fields are null |
| `derived.student_age_on_1_august` | Full years between `profile.dob` and 1 August of the application academic year’s starting year (e.g. 2026-27 → 2026-08-01) | `MISSING` if `dob` absent |
| `derived.is_orphan_under_guardian` | `profile.guardian_status == 'orphan_supported_by_guardian'` | `MISSING` if status absent |
| `derived.tribe_listed_for_domicile` | Membership of `profile.tribe_name` in seeded notified ST list for domicile State (list source must be official; if list not seeded → `MISSING`, never default true/false) | `MISSING` |
| `derived.has_other_scholarship_conflict` | `form.other_scholarship == true` | `MISSING` if unanswered |
| `derived.remaining_course_tenure_years` | `form.years_since_admission` evaluated against configured max tenure (NFST: <5 for Ph.D by guideline; exact expression configured) | `MISSING` |
| `derived.bank_ready` | `profile.bank_account_active`, `profile.bank_aadhaar_linked`, `profile.bank_mobile_linked` all true | `MISSING` if any null |

Derived keys must be registered in `DERIVED_FACTS` dict; an unknown `derived.*` key is a configuration error detected by the seed validator and returns `MISSING_INFORMATION` with config error message (never passes silently).

## 5. Operators (`OPERATOR_REGISTRY`)

| Operator | Semantics | Example `field_key` / `expected_value` |
|---|---|---|
| `equals` | Value == expected after normalisation (case-insensitive for configured string vocab, exact for bool/enum) | `profile.category` equals `"ST"` |
| `not_equals` | Inverse | |
| `in` | Value is one of list | `form.qualifying_exam` in `["UGC_NET","CSIR_UGC_NET","GATE","ICAR_ASRB_NET","GPAT"]` |
| `not_in` | Inverse | |
| `less_than`, `less_than_or_equal`, `greater_than`, `greater_than_or_equal` | Numeric (Decimal) or date comparison, both sides normalised; type mismatch → `MISSING_INFORMATION` with config error? No — mismatched input type yields `MANUAL_REVIEW` with message “value could not be interpreted” | `derived.family_income_total` less_than_or_equal `250000` |
| `between` | Inclusive numeric/date range `[min, max]` | `expected_value: [55, 100]` |
| `matches` | Full-string regex from config (anchored) for codes/patterns | |
| `is_true` / `is_false` | Boolean check (`expected_value` unused) | `profile.disability_status` is_true |
| `is_present` | Value is not `MISSING`/`None`/empty string (for informational completeness rules) | |
| `always_manual_review` | Always returns `MANUAL_REVIEW` when it applies (used for claims needing human verification, e.g. orphan/guardian exception attestation) | |
| `not_evaluated` | Always returns `NOT_APPLICABLE` with informational note (e.g. NFST income criterion: no income ceiling) | |

**Missing rule:** For all comparison operators, a `MISSING` or `None` fact returns `MISSING_INFORMATION` unless the rule’s `severity` is `informational` or `not_evaluated` (then `NOT_APPLICABLE` with “not evaluated”). An empty string is treated as missing for string operators. `failure_result` only controls what a **definite false comparison** maps to (`fail` → `FAIL`; `manual_review` → `MANUAL_REVIEW`; `missing_information` → not used for definite false; missing always `MISSING_INFORMATION`).

**Outcome mapping for a rule that applies:**

| Situation | Outcome |
|---|---|
| severity `not_evaluated` | `NOT_APPLICABLE` |
| `applies_when` false | `NOT_APPLICABLE` |
| fact missing (and severity not informational/not_evaluated) | `MISSING_INFORMATION` (message = `missing_message` or default) |
| comparison true | `PASS` (message = `pass_message`) |
| comparison false, `failure_result='fail'` | `FAIL` (message = `fail_message`) |
| comparison false, `failure_result='manual_review'` | `MANUAL_REVIEW` (message = `fail_message`) |
| severity `informational` and false | `MANUAL_REVIEW` if `failure_result='manual_review'`, otherwise `FAIL`? → **informational rules never contribute to overall**; outcome recorded for officer context (`FAIL`/`MANUAL_REVIEW`) but excluded from aggregation |
| unexpected type mismatch | `MANUAL_REVIEW` with explanatory message |

## 6. `applies_when` condition DSL

JSON forms:
```json
{ "fact": "profile.disability_status", "equals": true }
{ "all": [cond, cond, ...] }
{ "any": [cond, cond, ...] }
{ "not": cond }
{ "fact": "derived.family_income_total", "less_than_or_equal": 250000 }
```
- Evaluated with the same operators; any missing fact makes the condition **unknown** → rule result `MANUAL_REVIEW` (“cannot determine whether this condition applies”) — never silently skipped, except when used intentionally with a default: for conditional document requirements, unknown condition → treat as required? Document rule: conditional document whose condition cannot be evaluated → flagged `MANUAL_REVIEW_REQUIRED` and student sees it as “needed or upload if applicable” (see §9). For rules, unknown applicability always surfaces manual review.
- For the orphan exception: income rules carry `"applies_when": {"not": {"fact": "derived.is_orphan_under_guardian", "equals": true}}`; a companion rule with severity `informational` and operator `always_manual_review` applies when the student declared orphan-under-guardian, producing a manual-review item for officer verification of the claim. If `guardian_status` is missing, income rules yield `MANUAL_REVIEW` (unknown applicability).
- Disability allowance is not an eligibility rule: it is a `benefit_components` row with `applies_to` condition `{profile.disability_status = true}` plus a conditional document requirement and informational rule; absence of disability never fails eligibility.

## 7. Aggregation (`aggregate`)

Only rules with `severity='mandatory'` or `'conditional'` (when they applied) contribute.

Order of precedence:
1. Any contributing rule outcome `FAIL` → overall `NOT_ELIGIBLE` (failing rule codes listed). Missing/manual items are still reported alongside.
2. Else any contributing `MANUAL_REVIEW` or any unresolved conflict → `MANUAL_REVIEW_REQUIRED`.
3. Else any contributing `MISSING_INFORMATION` → `INCOMPLETE_INFORMATION`.
4. Else → `ELIGIBLE`.

`not_evaluated` and `informational` rules never affect the overall value. Rationale: a definite failed mandatory condition is definitive; everything uncertain is surfaced for humans. This is a preliminary result only — the label `ELIGIBLE` means “no blocking condition found from the data provided”, never an award.

Renewal evaluation: `rule_set='renewal'` evaluated for `application_type='renewal'`; overall renewal result uses the same precedence. Pre-check endpoint returns both eligibility (if evaluated) and renewal results in separate sections.

## 8. Result object

```json
{
  "rule_set": "eligibility",
  "scheme_version_id": "…",
  "rules_hash": "sha256:…",
  "overall": "MANUAL_REVIEW_REQUIRED",
  "evaluated_at": "2026-12-27T10:00:00Z",
  "results": [
    {
      "rule_code": "PM004", "name": "Family Income Ceiling",
      "severity": "mandatory", "outcome": "PASS",
      "field_key": "derived.family_income_total", "operator": "less_than_or_equal",
      "expected_value": 250000, "actual_value": 240000,
      "message": "Family income is within the ceiling.",
      "source_reference": "Guideline §3.2"
    }
  ],
  "conflicts": [],
  "summary": { "PASS": 10, "FAIL": 0, "MISSING_INFORMATION": 0, "MANUAL_REVIEW": 1, "NOT_APPLICABLE": 5 }
}
```
`actual_value` may contain declared numeric/categorical data; never raw identifiers. Persisted as `rule_evaluations.results`; `rules_hash` is SHA-256 of the canonical JSON of rule rows used, so a later config change is detectable.

## 9. Document completeness evaluator (separate from eligibility rules)

Implemented in `engines/documents/completeness.py`; consumes `document_requirements` + current documents + latest per-document AI states.

| Condition | Result |
|---|---|
| `mandatory` slot with no current document | `MISSING` blocking |
| `conditional` slot: condition evaluates true → treated as mandatory; false → `NOT_REQUIRED`; unknown → `MANUAL_REVIEW` (student prompted, officer verifies) |
| Document present but AI status queued/processing/failed | `PENDING_AI` / `MANUAL_REVIEW` (not auto-fail) |
| Uploaded document classified as a different type with sufficient evidence | `WRONG_TYPE` finding (`review_required`) |
| Document low quality/unreadable | `UNREADABLE`/`LOW_QUALITY` → correction suggestion (`review_required` or `blocking` when unreadable for mandatory slot?) — **never auto-rejects**; report recommends re-upload; officer decides |
| Same checksum in another slot of the same application | `DUPLICATE` finding |
| `informational` slot | Never blocks submission; shown as optional |

Submission gate (APP-04/STU-08): draft can be submitted when all mandatory slots have a current document and all conditional slots whose condition is definitively true have a document. AI findings do not block submission (they are produced after); missing mandatory documents block with a clear list. AI wrong-type/unreadable findings advise correction and are surfaced to the student.

## 10. Fixture format (resolves OQ-13)

Canonical JSON fixture schema for rule-engine tests; existing research test cases are converted to this shape by an adapter script without changing their expected meaning.

```json
{
  "schema_version": "1.0",
  "scheme_code": "MOTA_PRE_MATRIC_ST",
  "suite": "eligibility",
  "cases": [
    {
      "id": "PM-ELIG-001",
      "legacy_id": "PME01",
      "description": "Eligible hosteller with both parents working",
      "input": {
        "profile": {
          "category": "ST", "tribe_name": "…", "domicile_state_code": "IN-AP",
          "guardian_status": "both_parents",
          "father_annual_income": 150000, "mother_annual_income": 80000,
          "bank_account_active": true, "bank_aadhaar_linked": true, "bank_mobile_linked": true
        },
        "form": { "class_level": "IX", "hosteller": true, "other_scholarship": false },
        "institution": { "eligibility_status": "verified_eligible" }
      },
      "expected": {
        "overall": "ELIGIBLE",
        "rules": { "PM001": "PASS", "PM004": "PASS" }
      }
    }
  ]
}
```
- `expected.rules` is a subset of rules to assert (existing cases often assert a single rule outcome); `expected.overall` optional when legacy case only asserted a rule flag.
- Legacy strings map: `NOT_ELIGIBLE_RULE_FLAG` → rule `FAIL` / overall `NOT_ELIGIBLE`; `MANUAL_REVIEW_REQUIRED` → rule/overall `MANUAL_REVIEW`; `INCOMPLETE`/`MISSING_INFORMATION_REQUIRED` → `MISSING_INFORMATION`; `ELIGIBLE` → `PASS`/`ELIGIBLE`. Adapter table is versioned in test code.
- Institution-eligibility tests (separate suites in repo) are evaluated by a small `engines/institutions/eligibility.py` using registry values and remain separate from student eligibility rules.
- Tests: `backend/tests/engines/test_rules_{pre_matric,post_matric,nfst}.py` execute all adapted research cases plus dedicated tests for missing facts, unknown `applies_when`, orphan exception, disability conditional benefit, NFST `not_evaluated` income, conflicting declared/extracted values, and registry hash stability.

## 11. Seeding expectations (Phase 4)

| Scheme version source | Rules available | Normalisation work |
|---|---|---|
| Pre-Matric 2022 guideline (2021-22…2025-26) | 16 eligibility (PM001–PM016) + 10 renewal (PMR001–PMR010) + conditional benefit PMB001 | Map JSON fields/operators to this schema; verify each `field_key` exists in context/derived registry; keep `[Pending verification]` continuation note on version |
| Post-Matric 2023 guideline | Prose lists (10 eligibility, 9 renewal) | **OQ-12**: normalise each condition into rule rows with operators/sources from the PDF; ambiguous conditions encoded `manual_review`; no invented numeric values |
| NFST revised guideline (2026-27 onwards) | 16 eligibility (NF001–NF016) + 10 renewal (NFR001–NFR010) | Map directly; keep NF003 (PG ≥55%) `conditional → manual_review` pending OQ-05; NF017/income `not_evaluated` |
| Top Class, NOS | none | No version seeded until official research (OQ-03/OQ-04) |
