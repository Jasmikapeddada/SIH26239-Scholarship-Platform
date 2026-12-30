"""Build seedable scheme-configuration bundles from the research package.

Run from the repository root or ``backend/``::

    python scripts/build_scheme_configs.py

Reads the preserved research files under ``01_Scheme_Data/`` (read-only), maps
research field names to the canonical evaluation-context namespaces described in
docs/design/04-rules-engine-design.md and writes JSON bundles to
``app/seed/configs/``. The generated JSON files are committed so runtime seeding never
depends on the research folder. Provenance and normalisation decisions are recorded
in ADR-023 and in each bundle's ``source_notes``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "01_Scheme_Data"
OUT = Path(__file__).resolve().parents[1] / "app" / "seed" / "configs"

PRE = RESEARCH / "01_Pre_Matric"
POST = RESEARCH / "02_Post_Matric"
NFST = RESEARCH / "05_NFST"

PUBLIC_AI_POLICY = {"role": "advisory_only", "authenticity_proof": False, "human_verification_required": True}
UPLOAD_NOTE = "Prototype upload setting (formats/size configurable); not an official portal specification."
DOC_FORMATS_DEFAULT = ["pdf", "jpg", "jpeg", "png"]


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(name: str, payload: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def research_source(rule: dict[str, Any]) -> str | None:
    src = rule.get("source")
    if not isinstance(src, dict):
        return None
    parts = [str(src.get("document") or "").strip()]
    section = str(src.get("section") or "").strip()
    page = src.get("pdf_page")
    text = " ".join(part for part in parts if part)
    if section:
        text += f" §{section}"
    if page is not None:
        text += f" p.{page}"
    return text.strip() or None


def map_rules(
    research_rules: list[dict[str, Any]],
    rule_set: str,
    overrides: dict[str, dict[str, Any]],
    *,
    note_suffix: str | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for sequence, rule in enumerate(research_rules, start=1):
        code = str(rule["rule_id"])
        if code not in overrides:
            raise KeyError(f"No canonical mapping for rule {code}")
        mapped = overrides[code]
        notes = rule.get("notes")
        if mapped.get("note"):
            notes = f"{notes} {mapped['note']}" if notes else mapped["note"]
        if note_suffix and rule_set == "renewal" and not rule.get("source"):
            notes = f"{notes} {note_suffix}" if notes else note_suffix
        rows.append(
            {
                "rule_set": rule_set,
                "rule_code": code,
                "sequence": sequence,
                "name": str(rule["rule_name"]),
                "description": None,
                "field_key": mapped["field_key"],
                "operator": mapped["operator"],
                "expected_value": mapped.get("expected_value"),
                "severity": str(rule["severity"]),
                "failure_result": rule.get("failure_result"),
                "applies_when": mapped.get("applies_when"),
                "pass_message": None,
                "fail_message": mapped.get("fail_message") or rule.get("failure_message"),
                "missing_message": None,
                "source_reference": research_source(rule)
                or (
                    "Project-derived renewal rule from the research package continuation requirements "
                    "(no official source object; [Pending verification])"
                ),
                "notes": notes,
                "policy_sources": mapped.get("policy_sources"),
                "is_active": True,
            }
        )
    return rows


# ---------------------------------------------------------------------------------------
# Form fields (canonical field keys)
# ---------------------------------------------------------------------------------------


def field(
    key: str,
    section: str,
    label: str,
    input_type: str,
    required: bool = False,
    options: list[dict[str, str]] | None = None,
    help_text: str | None = None,
    validation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "field_key": key,
        "section": section,
        "label": label,
        "input_type": input_type,
        "required": required,
        "options": options,
        "validation": validation,
        "help_text": help_text,
        "is_active": True,
    }


# Readable labels for option values that plain title case would spoil.
OPTION_LABELS = {
    "IX": "Class IX", "X": "Class X", "XI": "Class XI", "XII": "Class XII",
    "I": "Group I", "II": "Group II", "III": "Group III", "IV": "Group IV",
    "UG": "Undergraduate (UG)", "PG": "Postgraduate (PG)", "MPHIL": "M.Phil", "PHD": "Ph.D", "ITI": "ITI",
    "mbbs_ms_md": "MBBS / MS / MD", "pass": "Passed", "fail": "Failed",
    "UGC_NET": "UGC-NET", "CSIR_UGC_NET": "CSIR-UGC NET", "GATE": "GATE", "ICAR_ASRB_NET": "ICAR ASRB NET",
    "GPAT": "GPAT", "hss": "Humanities and Social Sciences", "sci": "Science, Engineering and Technology",
    "JRF": "JRF", "SRF": "SRF", "government_recognised": "Recognised by the Government",
    "school_recognised_by_central_or_state_board": "Recognised by a Central or State Board",
    "regular_full_time": "Regular, full-time", "part_time": "Part-time",
    "not_applicable": "Not applicable",
}


def opts(*values: str) -> list[dict[str, str]]:
    return [
        {"value": value, "label": OPTION_LABELS.get(value) or value.replace("_", " ").capitalize()}
        for value in values
    ]


def yes_no(key: str, section: str, question: str, help_text: str | None = None,
           show_when: dict[str, Any] | None = None) -> dict[str, Any]:
    """A yes/no question. It is always answered, because "no" and "not answered" differ."""

    return field(key, section, question, "checkbox", True, None, help_text,
                 {"show_when": show_when} if show_when else None)


ACCOMMODATION = opts("day_scholar", "hosteller")


def pre_matric_form_fields() -> dict[str, list[dict[str, Any]]]:
    fresh = [
        field("form.class_level", "academic", "Current class", "select", True, opts("IX", "X")),
        field("form.accommodation_type", "benefits", "Accommodation type", "radio", True, ACCOMMODATION,
              "Day scholar or hosteller for scholarship rate."),
        field("form.school_type", "institution", "School type", "select", True,
              opts("government", "government_recognised", "school_recognised_by_central_or_state_board")),
        yes_no("form.studying_outside_domicile_state", "institution", "Are you studying outside your home State/UT?"),
        yes_no("form.previous_award_for_same_class", "academic", "Have you already received this scholarship for the same class?"),
        yes_no("form.other_scholarship", "declarations", "Do you receive any other scholarship or stipend?"),
        yes_no("form.good_conduct_status", "declarations", "Has your institution confirmed your good conduct?"),
        yes_no("form.regular_attendance_confirmed", "declarations", "Has your institution confirmed your regular attendance?"),
        yes_no("form.disability_allowance_claimed", "benefits", "Are you claiming the additional disability allowance?",
               "Requires a valid certificate from the competent medical authority and officer verification."),
    ]
    renewal = [
        field("form.previous_class", "academic", "Previous class", "select", True, opts("IX")),
        field("form.class_level", "academic", "Current class", "select", True, opts("X")),
        field("form.previous_class_result", "academic", "Previous class result", "select", True, opts("pass", "fail", "repeated")),
        field("form.accommodation_type", "benefits", "Accommodation type", "radio", True, ACCOMMODATION),
        field("form.school_type", "institution", "School type", "select", True,
              opts("government", "government_recognised", "school_recognised_by_central_or_state_board")),
        yes_no("form.previous_award_for_class_x", "academic", "Have you already received this scholarship for Class X?"),
        yes_no("form.previous_award_for_same_class", "academic", "Have you already received this scholarship for the same class?"),
        yes_no("form.other_scholarship", "declarations", "Do you receive any other scholarship or stipend?"),
        yes_no("form.good_conduct_status", "declarations", "Has your institution confirmed your good conduct?"),
        yes_no("form.regular_attendance_confirmed", "declarations", "Has your institution confirmed your regular attendance?"),
        yes_no("form.disability_allowance_claimed", "benefits", "Are you claiming the additional disability allowance?"),
        yes_no("form.information_changed", "documents", "Has any of your information changed since the previous award?",
               "If yes, upload updated documents as requested."),
    ]
    return {"fresh": fresh, "renewal": renewal}


def post_matric_form_fields() -> dict[str, list[dict[str, Any]]]:
    fresh = [
        field("form.course_group", "course", "Course group", "select", True,
              opts("I", "II", "III", "IV"),
              "Group I Professional/PG/MPhil/PhD; II Non-professional graduate/PG; III Vocational/ITI/Polytechnic; IV Class XI-XII and similar non-degree."),
        field("form.course_level", "course", "Course level", "select", True,
              opts("XI", "XII", "UG", "PG", "MPHIL", "PHD", "DIPLOMA", "ITI", "POLYTECHNIC")),
        field("form.course_duration_years", "course", "Duration of the course (years)", "number", True, None,
              "The award runs until the course ends, subject to yearly renewal.", {"min": 1, "max": 10}),
        field("form.institution_management", "institution", "Institution management", "radio", True, opts("government", "private")),
        field("form.private_fee_cap_category", "institution", "Type of course at the private institution", "select", True,
              opts("engineering", "mbbs_ms_md", "other"),
              "Fee caps are shown for reference and are not part of the simulated stipend.",
              {"show_when": {"fact": "form.institution_management", "equals": "private"}}),
        field("form.accommodation_type", "benefits", "Accommodation type", "radio", True, ACCOMMODATION),
        yes_no("form.passed_class_x_or_higher", "academic", "Have you passed Class X or a higher recognised examination?"),
        yes_no("form.completed_course_in_other_stream", "academic",
               "Have you already completed a course in a different stream?",
               "Example: applying for B.Com after completing B.A, or MBBS after B.Tech."),
        yes_no("form.top_class_transition", "academic", "Are you covered by, or moving from, the Top Class scheme?",
               "Requires academic-year-specific verification."),
        yes_no("form.other_scholarship", "declarations", "Do you receive any other scholarship or stipend?"),
        yes_no("form.studying_outside_domicile_state", "institution", "Are you studying outside your home State/UT?"),
        yes_no("form.disability_allowance_claimed", "benefits", "Are you claiming the additional disability allowance?"),
    ]
    renewal = [
        field("form.course_group", "course", "Course group", "select", True, opts("I", "II", "III", "IV")),
        field("form.accommodation_type", "benefits", "Accommodation type", "radio", True, ACCOMMODATION),
        field("form.previous_class_result", "academic", "Previous class result", "select", True, opts("pass", "fail")),
        yes_no("form.promoted_to_next_class", "academic", "Have you been promoted to the next class or year?"),
        yes_no("form.illness_or_unforeseen_exception_certified", "academic", "Has the Head of Institution certified an illness or unforeseen event?",
               show_when={"fact": "form.previous_class_result", "equals": "fail"}),
        yes_no("form.continuous_course_verified", "academic", "Are you continuing the same course?"),
        yes_no("form.course_or_institution_changed", "academic", "Have you changed your course or institution?"),
        yes_no("form.course_or_institution_change_approved", "academic", "Did the State/UT approve the change in advance?",
               show_when={"fact": "form.course_or_institution_changed", "equals": True}),
        yes_no("form.course_discontinued", "academic", "Have you discontinued the course?"),
        yes_no("form.remunerated_internship_active", "declarations", "Do you have a paid internship or training during this period?"),
        yes_no("form.good_conduct_status", "declarations", "Has your institution confirmed your good conduct?"),
        yes_no("form.regular_attendance_confirmed", "declarations", "Has your institution confirmed your regular attendance?"),
        yes_no("form.other_scholarship", "declarations", "Do you receive any other scholarship or stipend?"),
        yes_no("form.disability_allowance_claimed", "benefits", "Are you claiming the additional disability allowance?"),
    ]
    return {"fresh": fresh, "renewal": renewal}


def nfst_form_fields() -> dict[str, list[dict[str, Any]]]:
    fresh = [
        field("form.course_level", "academic", "Course", "select", True, opts("PHD", "MPHIL")),
        field("form.study_mode", "academic", "Study mode", "select", True, opts("regular_full_time", "part_time")),
        field("form.pg_percentage", "academic", "Post-graduation percentage", "number", True, None,
              "Enter the percentage. If your marks are in CGPA or grades, use the conversion certificate.",
              {"min": 0, "max": 100}),
        yes_no("form.pg_marks_reported_as_cgpa", "academic", "Are your PG marks given as CGPA or grades?"),
        field("form.qualifying_exam", "academic", "Qualifying examination", "select", True,
              opts("UGC_NET", "CSIR_UGC_NET", "GATE", "ICAR_ASRB_NET", "GPAT")),
        field("form.admission_date", "academic", "Date of admission", "date", True),
        field("form.years_since_admission", "academic", "Completed years since admission", "number", True, None,
              "Enter 0 if you joined less than a year ago.", {"min": 0, "max": 20}),
        field("form.stream", "academic", "Stream", "radio", True, opts("hss", "sci"),
              "HSS = Humanities/Social Sciences; SCI = Science/Engineering/Technology."),
        field("form.award_stage", "benefits", "Award stage", "radio", True, opts("JRF", "SRF"),
              "Ph.D: JRF for the first 2 years, SRF for the remaining tenure. M.Phil: choose JRF."),
        yes_no("form.receiving_other_fellowship", "declarations", "Do you receive any other fellowship?"),
        yes_no("form.aadhaar_consent", "declarations", "Do you consent to Aadhaar being used for verification?",
               "This prototype never asks for your Aadhaar number."),
        yes_no("form.nsp_otr_done", "declarations", "Have you completed One Time Registration on the National Scholarship Portal?"),
        yes_no("form.disability_claimed", "declarations", "Are you claiming Divyangjan (disability) benefits?",
               "Requires valid disability certificate (40% or more); enables escort/reader assistance and disability certificate slot."),
        yes_no("form.pvtg_claimed", "declarations", "Do you belong to a Particularly Vulnerable Tribal Group (PVTG)?"),
    ]
    renewal = [
        yes_no("form.award_record_exists", "renewal", "Do you already hold an NFST award?"),
        field("form.course_level", "academic", "Course", "select", True, opts("PHD", "MPHIL")),
        field("form.stream", "academic", "Stream", "radio", True, opts("hss", "sci")),
        field("form.award_stage", "benefits", "Award stage", "radio", True, opts("JRF", "SRF")),
        yes_no("form.full_time_continuing", "academic", "Are you continuing regular full-time study?"),
        field("form.years_completed", "academic", "Years of the fellowship completed", "number", True, None, None, {"min": 0, "max": 20}),
        field("form.srf_upgradation", "academic", "JRF to SRF upgradation", "select", True, opts("completed", "pending", "not_applicable")),
        yes_no("form.thesis_submitted", "academic", "Have you submitted your thesis?"),
        field("form.leave_days_in_year", "academic", "Leave taken this year (days)", "number", True, None, "Enter 0 if you took no leave.", {"min": 0, "max": 366}),
        field("form.claim_age_years", "claims", "How old is this claim (years)?", "number", True, None, "Enter 0 for the current year.", {"min": 0, "max": 20}),
        yes_no("form.receiving_other_fellowship", "declarations", "Do you receive any other fellowship?"),
        yes_no("form.hra_claimed", "benefits", "Are you claiming House Rent Allowance (HRA)?",
               "Requires HRA certificate (Annexure V); HRA is a reference-only component."),
        yes_no("form.contingency_claimed", "benefits", "Are you claiming contingency?",
               "Requires contingency claim (Annexure VI) with bills; reference-only component."),
    ]
    return {"fresh": fresh, "renewal": renewal}


# ---------------------------------------------------------------------------------------
# Document requirements
# ---------------------------------------------------------------------------------------


def doc_row(
    application_type: str,
    slot_key: str,
    label: str,
    requirement_type: str,
    sequence: int,
    *,
    description: str | None = None,
    condition: dict[str, Any] | None = None,
    formats: list[str] | None = None,
    expected_document_type: str | None = None,
    source_reference: str | None = None,
    max_size_mb: int = 5,
    carry_forward: bool = False,
) -> dict[str, Any]:
    return {
        "application_type": application_type,
        "slot_key": slot_key,
        "label": label,
        "description": description,
        "requirement_type": requirement_type,
        "condition": condition,
        "accepted_formats": formats or list(DOC_FORMATS_DEFAULT),
        "max_size_mb": max_size_mb,
        "expected_document_type": expected_document_type,
        "sequence": sequence,
        **({"carry_forward": True} if carry_forward else {}),
        "ai_validation_policy": dict(PUBLIC_AI_POLICY),
        "source_reference": source_reference,
        "is_active": True,
    }


def pre_matric_documents() -> list[dict[str, Any]]:
    source = load(PRE / "04_Document_Requirements" / "required_documents.json")
    slot_by_id = {
        "PMDOC001": "aadhaar_details",
        "PMDOC002": "domicile_certificate",
        "PMDOC003": "st_certificate",
        "PMDOC004": "income_certificate",
        "PMDOC005": "disability_certificate",
        "PMDOC006": "photograph",
    }
    rows: list[dict[str, Any]] = []
    for sequence, item in enumerate(source["fresh_application_documents"], start=1):
        doc_id = item["document_id"]
        mandatory = bool(item.get("mandatory"))
        condition = {"fact": "form.disability_allowance_claimed", "equals": True} if doc_id == "PMDOC005" else None
        requirement_type = "mandatory" if mandatory else "conditional"
        description = str(item.get("purpose") or "") or None
        if doc_id == "PMDOC004":
            # Research lists the income certificate as mandatory, but test case PM_ELG_004
            # and rule PM008 exempt an orphan supported by a guardian from the income
            # condition; the certificate is therefore not required for that exception.
            requirement_type = "conditional"
            condition = {"not": {"fact": "derived.is_orphan_under_guardian", "equals": True}}
            description = (
                f"{description} Not required for an orphan student supported by a guardian "
                "(income-condition exception, PM008)."
            ).strip()
        rows.append(
            doc_row(
                "both",
                slot_by_id[doc_id],
                str(item["document_name"]),
                requirement_type,
                sequence,
                description=description,
                condition=condition,
                formats=[fmt.lower() for fmt in item.get("accepted_format", DOC_FORMATS_DEFAULT)],
                expected_document_type=str(item["document_type"]),
                # Valid for Class IX and X (PM009, PMR007), so a renewal reuses the approved one.
                carry_forward=doc_id == "PMDOC004",
                source_reference=f"Pre-Matric required_documents.json {doc_id} ({item.get('requirement_status')})",
            )
        )
    renewal = [
        ("previous_application_reference", "Previous application reference", "mandatory",
         "Link to the previous Class IX application.", "application_reference",
         "Project workflow requirement (Pre-Matric renewal_application_documents).", None),
        ("class_ix_result", "Class IX Result or Promotion Evidence", "mandatory",
         "School or institution academic record establishing promotion to Class X.", "academic_result",
         "Pre-Matric required_documents.json renewal_application_documents.class_IX_result_or_promotion_evidence.", None),
        ("updated_documents", "Updated Documents (if information changed)", "conditional",
         "Updated student/domicile/bank documents only when information changes or the portal requests them.",
         "supporting_document",
         "Pre-Matric required_documents.json renewal_application_documents.updated_documents.",
         {"fact": "form.information_changed", "equals": True}),
    ]
    for offset, (slot, label, req_type, desc, expected, src, condition) in enumerate(renewal, start=1):
        rows.append(
            doc_row(
                "renewal",
                slot,
                label,
                req_type,
                100 + offset,
                description=desc,
                condition=condition,
                expected_document_type=expected,
                source_reference=src,
            )
        )
    return rows


def post_matric_documents() -> list[dict[str, Any]]:
    src = "Post-Matric required_documents.json (§6, pp.12-13; MoTA guideline 15 Mar 2023)"
    items = [
        ("aadhaar_details", "Aadhaar number", "mandatory", "identity_document", None,
         "Aadhaar number/details of the applicant."),
        ("domicile_certificate", "Domicile certificate", "mandatory", "domicile_certificate", None,
         "Domicile certificate for the awarding State/UT."),
        ("previous_qualification_certificates", "Certificates/diploma/degree for examinations passed", "mandatory",
         "qualification_certificate", None, "Certificates/diploma/degree for examinations passed."),
        ("last_qualified_marksheet", "Last qualified marks or equivalent CGPA/OGPA percentage", "mandatory",
         "marksheet", None, "Last qualified marks statement or CGPA/OGPA conversion."),
        ("st_certificate", "ST certificate", "mandatory", "st_caste_certificate", None, "Scheduled Tribe certificate."),
        ("income_certificate", "Family income certificate", "conditional", "income_certificate",
         {"not": {"fact": "derived.is_orphan_under_guardian", "equals": True}},
         "Gross family income certificate obtained at course admission; self-declaration/affidavit not accepted. "
         "Valid for the whole course, so it is not asked for again at renewal (guideline section 3.3 Note 2). "
         "Not required for an orphan supported by a guardian (section 3.3 IV)."),
        ("disability_certificate", "Disability certificate", "conditional", "disability_certificate",
         {"fact": "form.disability_allowance_claimed", "equals": True},
         "Conditional for the additional disability allowance."),
        ("photograph", "Passport-size photograph", "mandatory", "student_photograph", None, "Passport-size photograph."),
        ("bank_details", "Bank details", "informational", "bank_details", None,
         "Required for DBT but not listed as a universal scanned document in section 6; may be collected as structured bank details."),
    ]
    return [
        doc_row(
            "fresh" if slot == "income_certificate" else "both",
            slot,
            label,
            req_type,
            seq,
            description=desc,
            condition=condition,
            expected_document_type=expected,
            source_reference=f"{src}: {label}",
        )
        for seq, (slot, label, req_type, expected, condition, desc) in enumerate(items, start=1)
    ]


def nfst_documents() -> list[dict[str, Any]]:
    source = load(NFST / "04_Document_Requirements" / "required_documents.json")
    slot_by_id = {
        "NFDOC001": "aadhaar_details",
        "NFDOC002": "dob_proof",
        "NFDOC003": "st_certificate",
        "NFDOC004": "pg_marksheet",
        "NFDOC005": "admission_certificate",
        "NFDOC006": "test_certificate",
        "NFDOC007": "photograph",
        "NFDOC008": "disability_certificate",
        "NFDOC009": "pvtg_certificate",
        "NFDOC010": "grade_conversion_certificate",
        "NFDOC011": "nsp_otr",
    }
    conditions = {
        "NFDOC008": {"fact": "form.disability_claimed", "equals": True},
        "NFDOC009": {"fact": "form.pvtg_claimed", "equals": True},
        "NFDOC010": {"fact": "form.pg_marks_reported_as_cgpa", "equals": True},
    }
    rows: list[dict[str, Any]] = []
    for sequence, item in enumerate(source["fresh_application_documents"], start=1):
        doc_id = item["document_id"]
        mandatory = bool(item.get("mandatory"))
        rows.append(
            doc_row(
                "fresh",
                slot_by_id[doc_id],
                str(item["document_name"]),
                "mandatory" if mandatory else "conditional",
                sequence,
                description=str(item.get("purpose") or "") or None,
                condition=conditions.get(doc_id),
                formats=[fmt.lower() for fmt in item.get("accepted_format", ["pdf"])],
                expected_document_type=str(item["document_type"]),
                source_reference=f"NFST required_documents.json {doc_id} (revised guidelines 2026-27; [Pending verification] OQ-07)",
            )
        )
    renewal = [
        ("previous_application_reference", "Previous application / award reference", "mandatory",
         "Link to the award. Project workflow requirement.", "application_reference", None),
        ("joining_report", "Joining Report (Annexure II)", "mandatory",
         "One-time document from University with joining report. Annexure numbering [Pending verification] OQ-07.",
         "joining_report", None),
        ("undertaking", "Undertaking (Annexure III)", "mandatory",
         "One-time declaration of other benefits from Scholar. [Pending verification] OQ-07.", "undertaking", None),
        ("continuation_certificate", "Continuation Certificate (Annexure IV)", "mandatory",
         "Quarterly certificate from University; upload by 10 Jul, 10 Oct, 10 Jan, 10 Apr. [Pending verification] OQ-07.",
         "continuation_certificate", None),
        ("progress_report", "Progress Report (Annexure VII)", "mandatory",
         "Yearly progress report from Scholar and supervisor. [Pending verification] OQ-07.", "progress_report", None),
        ("hra_certificate", "HRA Certificate (Annexure V)", "conditional",
         "Required when HRA is claimed. [Pending verification] OQ-07.", "hra_certificate",
         {"fact": "form.hra_claimed", "equals": True}),
        ("contingency_claim", "Contingency Claim with bills (Annexure VI)", "conditional",
         "Required when contingency is claimed; Scholar and HoD. [Pending verification] OQ-07.", "contingency_claim",
         {"fact": "form.contingency_claimed", "equals": True}),
        ("completion_details", "Completion Details (Annexure VIII/IX + thesis)", "conditional",
         "Required at completion; Scholar and University. Condition here uses thesis submission; verify exact trigger.",
         "completion_details", {"fact": "form.thesis_submitted", "equals": True}),
    ]
    for offset, (slot, label, req_type, desc, expected, condition) in enumerate(renewal, start=1):
        rows.append(
            doc_row(
                "renewal",
                slot,
                label,
                req_type,
                100 + offset,
                description=desc,
                condition=condition,
                formats=["pdf", "jpg", "jpeg"],
                expected_document_type=expected,
                source_reference=f"NFST required_documents.json renewal_application_documents.{slot} ([Pending verification] OQ-07)",
            )
        )
    return rows


# ---------------------------------------------------------------------------------------
# Benefit components
# ---------------------------------------------------------------------------------------


def benefit(
    key: str,
    label: str,
    calc_kind: str,
    sequence: int,
    *,
    applies_to: dict[str, Any] | None = None,
    rate: int | float | None = None,
    months: int | float | None = None,
    params: dict[str, Any] | None = None,
    is_additive: bool = True,
    reference_note: str | None = None,
    source_reference: str | None = None,
) -> dict[str, Any]:
    return {
        "component_key": key,
        "label": label,
        "calc_kind": calc_kind,
        "applies_to": applies_to,
        "rate": rate,
        "months": months,
        "params": params,
        "is_additive": is_additive,
        "reference_note": reference_note,
        "source_reference": source_reference,
        "sequence": sequence,
        "is_active": True,
    }


def pre_matric_benefits() -> list[dict[str, Any]]:
    src = "Pre-Matric Guidelines 17 Oct 2022 §3.4 rates and duration (scholarship_amounts.csv / payment_rules.json)"
    day = {"fact": "form.accommodation_type", "equals": "day_scholar"}
    hostel = {"fact": "form.accommodation_type", "equals": "hosteller"}
    return [
        benefit("pm_day_scholarship", "Scholarship — Day Scholar (₹225 × 10 months)", "per_month_fixed", 1,
                applies_to=day, rate=225, months=10, source_reference=src),
        benefit("pm_hostel_scholarship", "Scholarship — Hosteller (₹525 × 10 months)", "per_month_fixed", 2,
                applies_to=hostel, rate=525, months=10, source_reference=src),
        benefit("pm_day_books", "Books and Ad-hoc Grant — Day Scholar", "per_year_fixed", 3,
                applies_to=day, rate=750, months=1, source_reference=src),
        benefit("pm_hostel_books", "Books and Ad-hoc Grant — Hosteller", "per_year_fixed", 4,
                applies_to=hostel, rate=1000, months=1, source_reference=src),
        benefit("pm_disability_day", "Additional Disability Allowance — Day Scholar (₹600 × 12 months)",
                "per_month_fixed", 5,
                applies_to={"all": [
                    day,
                    {"fact": "form.disability_allowance_claimed", "equals": True},
                    {"fact": "documents.disability_certificate", "equals": "valid"},
                ]},
                rate=600, months=12, source_reference=src),
        benefit("pm_disability_hostel", "Additional Disability Allowance — Hosteller (₹800 × 12 months)",
                "per_month_fixed", 6,
                applies_to={"all": [
                    hostel,
                    {"fact": "form.disability_allowance_claimed", "equals": True},
                    {"fact": "documents.disability_certificate", "equals": "valid"},
                ]},
                rate=800, months=12, source_reference=src),
    ]


def post_matric_benefits() -> list[dict[str, Any]]:
    src = "Post-Matric Guidelines 15 Mar 2023 Table 2 p7 / Note 4 p8 (scholarship_amounts.csv, scheme_profile.json)"
    rates = {
        "I": (1200, 550),
        "II": (820, 530),
        "III": (570, 300),
        "IV": (380, 230),
    }
    rows: list[dict[str, Any]] = []
    sequence = 1
    for group, (hostel_rate, day_rate) in rates.items():
        rows.append(
            benefit(
                f"pmt_group_{group.lower()}_hosteller",
                f"Stipend Group {group} — Hosteller (₹{hostel_rate} × 10 months)",
                "per_month_fixed",
                sequence,
                applies_to={
                    "all": [
                        {"fact": "form.course_group", "equals": group},
                        {"fact": "form.accommodation_type", "equals": "hosteller"},
                    ]
                },
                rate=hostel_rate,
                months=10,
                source_reference=src,
            )
        )
        sequence += 1
        rows.append(
            benefit(
                f"pmt_group_{group.lower()}_day",
                f"Stipend Group {group} — Day Scholar (₹{day_rate} × 10 months)",
                "per_month_fixed",
                sequence,
                applies_to={
                    "all": [
                        {"fact": "form.course_group", "equals": group},
                        {"fact": "form.accommodation_type", "equals": "day_scholar"},
                    ]
                },
                rate=day_rate,
                months=10,
                source_reference=src,
            )
        )
        sequence += 1
    rows.append(
        benefit(
            "pmt_disability_hosteller",
            "Additional Disability Allowance — Hosteller (₹800 × 12 months)",
            "per_month_fixed",
            sequence,
            applies_to={
                "all": [
                    {"fact": "form.accommodation_type", "equals": "hosteller"},
                    {"fact": "form.disability_allowance_claimed", "equals": True},
                    {"fact": "documents.disability_certificate", "equals": "valid"},
                ]
            },
            rate=800,
            months=12,
            source_reference=src + " (Note 4 p8)",
        )
    )
    sequence += 1
    rows.append(
        benefit(
            "pmt_disability_day",
            "Additional Disability Allowance — Day Scholar (₹600 × 12 months)",
            "per_month_fixed",
            sequence,
            applies_to={
                "all": [
                    {"fact": "form.accommodation_type", "equals": "day_scholar"},
                    {"fact": "form.disability_allowance_claimed", "equals": True},
                    {"fact": "documents.disability_certificate", "equals": "valid"},
                ]
            },
            rate=600,
            months=12,
            source_reference=src + " (Note 4 p8)",
        )
    )
    sequence += 1
    caps = {
        "engineering": (250000, "Engineering"),
        "mbbs_ms_md": (600000, "MBBS/MS/MD"),
        "other": (100000, "Other courses"),
    }
    for key, (cap, label) in caps.items():
        rows.append(
            benefit(
                f"pmt_fee_cap_{key}",
                f"Private institution annual fee ceiling — {label} (₹{cap:,})",
                "fee_cap_reference",
                sequence,
                applies_to={"all": [
                    {"fact": "form.institution_management", "equals": "private"},
                    {"fact": "form.private_fee_cap_category", "equals": key},
                ]},
                rate=cap,
                months=None,
                params={"scope": "private_institution", "course_category": key, "simulation_included": False},
                is_additive=False,
                reference_note=(
                    "Reference ceiling only; excluded from simulated stipend totals (ADR-021). "
                    "Compulsory non-refundable fees fixed by State Fee Fixation Committee."
                ),
                source_reference=src + " (private institution fee caps)",
            )
        )
        sequence += 1
    return rows


def nfst_benefits() -> list[dict[str, Any]]:
    src = "Revised NFST Guidelines (selection year 2026-27; rates from 1 Apr 2026) §3.6 p3, p8; scholarship_amounts.csv / payment_rules.json"
    jrf = {"fact": "form.award_stage", "equals": "JRF"}
    srf = {"fact": "form.award_stage", "equals": "SRF"}
    # Section 3.6: M.Phil is Rs 37,000 throughout; the Rs 42,000 rate exists only for Ph.D.
    mphil = {"fact": "form.course_level", "equals": "MPHIL"}
    phd = {"fact": "form.course_level", "equals": "PHD"}
    hss = {"fact": "form.stream", "equals": "hss"}
    sci = {"fact": "form.stream", "equals": "sci"}
    return [
        benefit("nfst_jrf_fellowship", "Fellowship — JRF (₹37,000 × 12 months; Ph.D first 2 years, M.Phil throughout)", "per_month_fixed", 1,
                applies_to={"any": [jrf, mphil]}, rate=37000, months=12,
                params={"stage": "JRF", "tenure_years": 2}, source_reference=src),
        benefit("nfst_srf_fellowship", "Fellowship — SRF (₹42,000 × 12 months; Ph.D remaining tenure)", "per_month_fixed", 2,
                applies_to={"all": [srf, phd]}, rate=42000, months=12,
                params={"stage": "SRF"}, source_reference=src),
        benefit("nfst_contingency_jrf_hss", "Contingency — JRF Humanities/Social Sciences (reference ₹10,000)",
                "reference_only", 3, applies_to={"all": [jrf, hss]},
                params={"stage": "JRF", "stream": "hss", "basis": "As per UGC rates; reference amount"},
                is_additive=False,
                reference_note="UGC reference ceiling; actual bills or ceiling, whichever lower. Excluded from simulated total (ADR-021, OQ-06).",
                source_reference=src),
        benefit("nfst_contingency_srf_hss", "Contingency — SRF Humanities/Social Sciences (reference ₹20,500)",
                "reference_only", 4, applies_to={"all": [srf, hss]},
                params={"stage": "SRF", "stream": "hss", "basis": "As per UGC rates; reference amount"},
                is_additive=False,
                reference_note="UGC reference ceiling; actual bills or ceiling, whichever lower. Excluded from simulated total (ADR-021, OQ-06).",
                source_reference=src),
        benefit("nfst_contingency_jrf_sci", "Contingency — JRF Science/Engineering/Technology (reference ₹12,000)",
                "reference_only", 5, applies_to={"all": [jrf, sci]},
                params={"stage": "JRF", "stream": "sci", "basis": "As per UGC rates; reference amount"},
                is_additive=False,
                reference_note="UGC reference ceiling; actual bills or ceiling, whichever lower. Excluded from simulated total (ADR-021, OQ-06).",
                source_reference=src),
        benefit("nfst_contingency_srf_sci", "Contingency — SRF Science/Engineering/Technology (reference ₹25,000)",
                "reference_only", 6, applies_to={"all": [srf, sci]},
                params={"stage": "SRF", "stream": "sci", "basis": "As per UGC rates; reference amount"},
                is_additive=False,
                reference_note="UGC reference ceiling; actual bills or ceiling, whichever lower. Excluded from simulated total (ADR-021, OQ-06).",
                source_reference=src),
        benefit("nfst_escort_reader", "Escort/Reader Assistance — Divyangjan (₹2,000 × 12 months)", "per_month_fixed", 7,
                applies_to={"all": [
                    {"fact": "form.disability_claimed", "equals": True},
                    {"fact": "documents.disability_certificate", "equals": "valid"},
                ]},
                rate=2000, months=12,
                params={"requires_valid_certificate": True, "conditional": True},
                reference_note="Conditional; requires valid disability certificate and officer verification.",
                source_reference=src),
        benefit("nfst_hra", "House Rent Allowance (HRA) — 10%/20%/30% by city category", "percent_tier", 8,
                params={
                    "rates_percent_by_city": [10, 20, 30],
                    "hostel_resident": "min(hostel_fee, eligible_hra)",
                    "requires_certificate": True,
                    "claim_time_limit_years": 2,
                    "simulation_included": False,
                },
                months=12, is_additive=False,
                reference_note="Percent-of-fellowship reference tiers; requires HRA certificate (Annexure V). Excluded from simulated total (ADR-021, OQ-06).",
                source_reference=src),
    ]


# ---------------------------------------------------------------------------------------
# Workflows (provisional, doc 05 §5)
# ---------------------------------------------------------------------------------------


def transition(from_stage: str, action: str, to_stage: str, roles: list[str], sequence: int, **flags: Any) -> dict[str, Any]:
    return {
        "from_stage_key": from_stage,
        "action_key": action,
        "to_stage_key": to_stage,
        "allowed_role_codes": roles,
        "requires_reason": bool(flags.get("requires_reason", False)),
        "requires_remarks": bool(flags.get("requires_remarks", False)),
        "requires_correction_items": bool(flags.get("requires_correction_items", False)),
        "condition": flags.get("condition"),
        "sequence": sequence,
        "is_active": True,
    }


def standard_state_workflow(notes: str) -> dict[str, Any]:
    stages = [
        {"stage_key": "INSTITUTION_REVIEW", "label": "Institution Review", "sequence": 1, "is_review_stage": True,
         "is_terminal": False, "description": "Institution Nodal Officer verifies the application."},
        {"stage_key": "DISTRICT_REVIEW", "label": "District Review", "sequence": 2, "is_review_stage": True,
         "is_terminal": False, "description": "District Nodal Officer reviews forwarded applications."},
        {"stage_key": "STATE_REVIEW", "label": "State/UT Review", "sequence": 3, "is_review_stage": True,
         "is_terminal": False, "description": "State/UT Nodal Officer approves or rejects."},
        {"stage_key": "APPROVED", "label": "Approved", "sequence": 4, "is_review_stage": False, "is_terminal": True,
         "description": "Approved by State/UT authority; sanction is generated separately."},
        {"stage_key": "REJECTED", "label": "Rejected", "sequence": 5, "is_review_stage": False, "is_terminal": True,
         "description": "Rejected with recorded reason."},
    ]
    inst, dist, state = ["INSTITUTION_OFFICER"], ["DISTRICT_OFFICER"], ["STATE_OFFICER"]
    transitions = [
        transition("INSTITUTION_REVIEW", "verify_forward", "DISTRICT_REVIEW", inst, 1),
        transition("INSTITUTION_REVIEW", "request_correction", "__CORRECTION__", inst, 2,
                   requires_reason=True, requires_correction_items=True),
        transition("INSTITUTION_REVIEW", "remark", "INSTITUTION_REVIEW", inst, 3, requires_remarks=True),
        transition("INSTITUTION_REVIEW", "reject", "REJECTED", inst, 4, requires_reason=True),
        transition("DISTRICT_REVIEW", "verify_forward", "STATE_REVIEW", dist, 5),
        transition("DISTRICT_REVIEW", "request_correction", "__CORRECTION__", dist, 6,
                   requires_reason=True, requires_correction_items=True),
        transition("DISTRICT_REVIEW", "remark", "DISTRICT_REVIEW", dist, 7, requires_remarks=True),
        transition("DISTRICT_REVIEW", "reject", "REJECTED", dist, 8, requires_reason=True),
        transition("STATE_REVIEW", "approve", "APPROVED", state, 9),
        transition("STATE_REVIEW", "reject", "REJECTED", state, 10, requires_reason=True),
        transition("STATE_REVIEW", "request_correction", "__CORRECTION__", state, 11,
                   requires_reason=True, requires_correction_items=True),
        transition("STATE_REVIEW", "remark", "STATE_REVIEW", state, 12, requires_remarks=True),
    ]
    return {"version_label": "v1", "status": "active", "notes": notes, "student_withdrawal": "before_review", "stages": stages, "transitions": transitions}


def nfst_workflow() -> dict[str, Any]:
    notes = (
        "[Provisional configuration derived from repository research summaries; Pending verification OQ-07.] "
        "v1 linear chain: Institution (University Nodal Officer) -> Ministry scrutiny -> Selection Committee "
        "approves/rejects. Ministry recommend_reject forwards to Committee with reason; only Committee reject "
        "sets REJECTED. No separate Ministry post-committee approval stage in v1."
    )
    stages = [
        {"stage_key": "INSTITUTION_REVIEW", "label": "Institution Verification", "sequence": 1, "is_review_stage": True,
         "is_terminal": False, "description": "University Nodal/Verification Officer verifies eligibility and documents."},
        {"stage_key": "MINISTRY_REVIEW", "label": "Ministry Scrutiny", "sequence": 2, "is_review_stage": True,
         "is_terminal": False, "description": "MoTA scrutinises applications forwarded by institutions."},
        {"stage_key": "COMMITTEE_REVIEW", "label": "Selection Committee", "sequence": 3, "is_review_stage": True,
         "is_terminal": False, "description": "Selection Committee recommends/approves selection."},
        {"stage_key": "APPROVED", "label": "Approved", "sequence": 4, "is_review_stage": False, "is_terminal": True,
         "description": "Selected for award; award letter issued operationally."},
        {"stage_key": "REJECTED", "label": "Rejected", "sequence": 5, "is_review_stage": False, "is_terminal": True,
         "description": "Rejected with recorded reason."},
    ]
    inst, central, committee = ["INSTITUTION_OFFICER"], ["CENTRAL_OFFICER"], ["SELECTION_COMMITTEE"]
    transitions = [
        transition("INSTITUTION_REVIEW", "verify_forward", "MINISTRY_REVIEW", inst, 1),
        transition("INSTITUTION_REVIEW", "request_correction", "__CORRECTION__", inst, 2,
                   requires_reason=True, requires_correction_items=True),
        transition("INSTITUTION_REVIEW", "remark", "INSTITUTION_REVIEW", inst, 3, requires_remarks=True),
        transition("INSTITUTION_REVIEW", "reject", "REJECTED", inst, 4, requires_reason=True),
        transition("MINISTRY_REVIEW", "verify_forward", "COMMITTEE_REVIEW", central, 5),
        transition("MINISTRY_REVIEW", "recommend_reject", "COMMITTEE_REVIEW", central, 6, requires_reason=True),
        transition("MINISTRY_REVIEW", "request_correction", "__CORRECTION__", central, 7,
                   requires_reason=True, requires_correction_items=True),
        transition("MINISTRY_REVIEW", "remark", "MINISTRY_REVIEW", central, 8, requires_remarks=True),
        transition("COMMITTEE_REVIEW", "approve", "APPROVED", committee, 9),
        transition("COMMITTEE_REVIEW", "reject", "REJECTED", committee, 10, requires_reason=True),
        transition("COMMITTEE_REVIEW", "request_correction", "__CORRECTION__", committee, 11,
                   requires_reason=True, requires_correction_items=True),
        transition("COMMITTEE_REVIEW", "remark", "COMMITTEE_REVIEW", committee, 12, requires_remarks=True),
    ]
    return {"version_label": "v1", "status": "active", "notes": notes, "student_withdrawal": "before_review", "stages": stages, "transitions": transitions}


# ---------------------------------------------------------------------------------------
# Rule mapping tables
# ---------------------------------------------------------------------------------------

PM_OVERRIDES: dict[str, dict[str, Any]] = {
    "PM001": {"field_key": "profile.category", "operator": "equals", "expected_value": "ST"},
    "PM002": {"field_key": "derived.tribe_listed_for_domicile", "operator": "equals", "expected_value": True,
              "note": "Mapped to derived notified-ST-list fact; MISSING until an official list is seeded (OQ-10)."},
    "PM003": {"field_key": "form.class_level", "operator": "in", "expected_value": ["IX", "X"]},
    "PM004": {"field_key": "institution.recognition_status", "operator": "in",
              "expected_value": ["government_school", "government_recognised_school",
                                 "school_recognised_by_central_or_state_board"]},
    "PM005": {"field_key": "derived.family_income_total", "operator": "less_than_or_equal", "expected_value": 250000,
              "applies_when": {"not": {"fact": "derived.is_orphan_under_guardian", "equals": True}}},
    "PM006": {"field_key": "derived.family_income_total", "operator": "equals_sum_of",
              "expected_value": ["profile.father_annual_income", "profile.mother_annual_income"],
              "applies_when": {"fact": "profile.guardian_status", "equals": "both_parents"}},
    "PM007": {"field_key": "derived.family_income_total", "operator": "is_present", "expected_value": None,
              "applies_when": {"fact": "profile.guardian_status", "equals": "one_parent_alive"},
              "note": "Normalised operator: derived.family_income_total must be unambiguous (single surviving parent's income)."},
    "PM008": {"field_key": "derived.is_orphan_under_guardian", "operator": "equals", "expected_value": True},
    "PM009": {"field_key": "documents.income_certificate", "operator": "valid_for_class_IX_and_X", "expected_value": True,
              "applies_when": {"not": {"fact": "derived.is_orphan_under_guardian", "equals": True}},
              "note": "Orphan students supported by a guardian are exempt from the income condition and therefore from income-certificate validity (PM008 exception)."},
    "PM010": {"field_key": "profile.bank_account_type", "operator": "equals", "expected_value": "scheduled_bank_account"},
    "PM011": {"field_key": "profile.bank_linkage_status", "operator": "equals", "expected_value": "linked"},
    "PM012": {"field_key": "form.other_scholarship", "operator": "equals", "expected_value": False},
    "PM013": {"field_key": "form.previous_award_for_same_class", "operator": "equals", "expected_value": False},
    "PM014": {"field_key": "application.processing_state", "operator": "equals_field",
              "expected_value": "profile.domicile_state",
              "note": "Processing State/UT (application.processing_state) must match the student's domicile State/UT (profile.domicile_state)."},
    "PM015": {"field_key": "form.good_conduct_status", "operator": "equals", "expected_value": True},
    "PM016": {"field_key": "form.regular_attendance_confirmed", "operator": "equals", "expected_value": True},
    "PMR001": {"field_key": "form.previous_class", "operator": "equals", "expected_value": "IX"},
    "PMR002": {"field_key": "form.class_level", "operator": "equals", "expected_value": "X"},
    "PMR003": {"field_key": "form.previous_class_result", "operator": "equals", "expected_value": "pass"},
    "PMR004": {"field_key": "form.good_conduct_status", "operator": "equals", "expected_value": True},
    "PMR005": {"field_key": "form.regular_attendance_confirmed", "operator": "equals", "expected_value": True},
    "PMR006": {"field_key": "form.previous_award_for_class_x", "operator": "equals", "expected_value": False},
    "PMR007": {"field_key": "documents.income_certificate", "operator": "valid_for_class_X", "expected_value": True,
               "applies_when": {"not": {"fact": "derived.is_orphan_under_guardian", "equals": True}},
               "note": "Orphan students supported by a guardian are exempt from the income condition."},
    "PMR008": {"field_key": "application.central_scheme_conditions", "operator": "verified", "expected_value": True},
    "PMR009": {"field_key": "application.institute_nodal_officer_status", "operator": "equals",
               "expected_value": "verified"},
    "PMR010": {"field_key": "application.state_or_district_officer_status",
               "operator": "verified_or_not_yet_processed", "expected_value": True},
}

NF_OVERRIDES: dict[str, dict[str, Any]] = {
    "NF001": {"field_key": "profile.category", "operator": "equals", "expected_value": "ST"},
    "NF002": {"field_key": "derived.tribe_listed_for_domicile", "operator": "equals", "expected_value": True,
              "note": "Mapped to derived notified-ST-list fact; MISSING until an official list is seeded (OQ-10)."},
    "NF003": {"field_key": "form.pg_percentage", "operator": "greater_than_or_equal", "expected_value": 55,
              "fail_message": (
                  "The portal reports a 55% minimum in the final PG examination, but the revised guidelines do not "
                  "state one. This is not a rejection: an officer will check."
              ),
              "note": (
                  "OQ-05: needs official MoTA clarification. Never an automatic rejection. After clarification, change "
                  "expected_value or failure_result in a new version, or deactivate the rule."
              ),
              "policy_sources": [
                  {"source": "UMANG scheme information", "position": "Minimum 55% marks in the final PG examination.",
                   "reference": "Reported by the project owner on 29 December 2026; portal text, not a guideline."},
                  {"source": "Revised NFST Guidelines, sections 3.2 and 4.3",
                   "position": "No minimum PG percentage is stated.",
                   "reference": "01_Scheme_Data/05_NFST official guideline, selection year 2026-27 onwards."},
              ]},
    "NF004": {"field_key": "form.qualifying_exam", "operator": "in",
              "expected_value": ["UGC_NET", "CSIR_UGC_NET", "GATE", "ICAR_ASRB_NET", "GPAT"]},
    "NF005": {"field_key": "derived.student_age_on_1_august", "operator": "less_than_or_equal", "expected_value": 36,
              "note": "Age computed as full years on 1 August of the academic year's starting year; [Pending verification] portal cut-off (OQ-05)."},
    "NF006": {"field_key": "form.course_level", "operator": "in", "expected_value": ["PHD", "MPHIL"]},
    "NF007": {"field_key": "form.study_mode", "operator": "equals", "expected_value": "regular_full_time"},
    "NF008": {"field_key": "institution.recognition_status", "operator": "in",
              "expected_value": ["ugc_2f", "ugc_12b", "deemed_section_3", "government_funded",
                                 "institute_of_national_importance"]},
    "NF009": {"field_key": "form.years_since_admission", "operator": "less_than", "expected_value": 5,
              "applies_when": {"fact": "form.course_level", "equals": "PHD"}},
    "NF010": {"field_key": "documents.test_certificate", "operator": "equals", "expected_value": "valid"},
    "NF011": {"field_key": "form.receiving_other_fellowship", "operator": "equals", "expected_value": False},
    "NF012": {"field_key": "form.aadhaar_consent", "operator": "equals", "expected_value": True},
    "NF013": {"field_key": "profile.bank_aadhaar_linked", "operator": "equals", "expected_value": True},
    "NF014": {"field_key": "form.nsp_otr_done", "operator": "equals", "expected_value": True},
    "NF015": {"field_key": "profile.disability_percent", "operator": "greater_than_or_equal", "expected_value": 40,
              "applies_when": {"fact": "profile.disability_status", "equals": True}},
    "NF016": {"field_key": "profile.annual_income", "operator": "not_evaluated", "expected_value": None},
    "NFR001": {"field_key": "form.award_record_exists", "operator": "equals", "expected_value": True},
    "NFR002": {"field_key": "form.full_time_continuing", "operator": "equals", "expected_value": True},
    "NFR003": {"field_key": "documents.continuation_certificate", "operator": "equals", "expected_value": "verified"},
    "NFR004": {"field_key": "form.years_completed", "operator": "less_than", "expected_value": 5,
               "fail_message": "Maximum tenure completed (5 years for Ph.D).",
               "applies_when": {"fact": "form.course_level", "equals": "PHD"}},
    "NFR005": {"field_key": "documents.progress_report", "operator": "equals", "expected_value": "submitted"},
    "NFR006": {"field_key": "form.srf_upgradation", "operator": "equals", "expected_value": "completed",
               "applies_when": {"all": [{"fact": "form.course_level", "equals": "PHD"},
                                        {"fact": "form.years_completed", "greater_than_or_equal": 2}]},
               "note": "Upgradation is due only after the first 2 years of a Ph.D (guideline section 3.6)."},
    "NFR007": {"field_key": "form.receiving_other_fellowship", "operator": "equals", "expected_value": False},
    "NFR008": {"field_key": "form.thesis_submitted", "operator": "equals", "expected_value": False},
    "NFR009": {"field_key": "form.leave_days_in_year", "operator": "less_than_or_equal", "expected_value": 30},
    "NFR010": {"field_key": "form.claim_age_years", "operator": "less_than_or_equal", "expected_value": 2},
}


def with_mphil_tenure(rules: list[dict[str, Any]], code: str) -> list[dict[str, Any]]:
    """Add the 2-year M.Phil counterpart after the 5-year Ph.D tenure rule ``code``.

    Guideline section 3.1 sets both durations; the research file records the M.Phil limit
    only in prose (source_reference.csv NFST_SRC_002, NFR004 failure message).
    """

    rows: list[dict[str, Any]] = []
    for rule in rules:
        rows.append(rule)
        if rule["rule_code"] == code:
            rows.append(
                {
                    **rule,
                    "rule_code": f"{code}M",
                    "name": f"{rule['name']} (M.Phil)",
                    "expected_value": 2,
                    "applies_when": {"fact": "form.course_level", "equals": "MPHIL"},
                    "fail_message": "No tenure remains: the fellowship covers 2 years for M.Phil.",
                    "source_reference": "Revised NFST Guidelines section 3.1 p.1 (M.Phil 2 years; Ph.D 5 years)",
                    "notes": "M.Phil is covered only as per UGC norms.",
                }
            )
    for sequence, rule in enumerate(rows, start=1):
        rule["sequence"] = sequence
    return rows


def post_matric_rules() -> list[dict[str, Any]]:
    source_ref = "MoTA Post-Matric Scholarship guideline dated 15 March 2023 (normalised from research prose; OQ-12)"
    notes = (
        "[OQ-12] Normalised from prose lists in 03_Eligibility_and_Rules/eligibility_rules.json and exceptions.md; "
        "ambiguous conditions encoded as manual_review; no numeric policy values invented."
    )

    def row(rule_set: str, code: str, sequence: int, name: str, field_key: str, operator: str, expected: Any,
            severity: str, failure_result: str, fail_message: str, *, applies_when: dict[str, Any] | None = None,
            extra_note: str | None = None) -> dict[str, Any]:
        return {
            "rule_set": rule_set,
            "rule_code": code,
            "sequence": sequence,
            "name": name,
            "description": None,
            "field_key": field_key,
            "operator": operator,
            "expected_value": expected,
            "severity": severity,
            "failure_result": failure_result,
            "applies_when": applies_when,
            "pass_message": None,
            "fail_message": fail_message,
            "missing_message": None,
            "source_reference": source_ref,
            "notes": f"{notes} {extra_note}" if extra_note else notes,
            "is_active": True,
        }

    orphan = {"not": {"fact": "derived.is_orphan_under_guardian", "equals": True}}
    private_institution = {"fact": "form.institution_management", "equals": "private"}
    return [
        row("eligibility", "PMT001", 1, "Applicant belongs to a Scheduled Tribe", "profile.category", "equals", "ST",
            "mandatory", "manual_review",
            "ST status must be recognised in relation to the domicile State/UT; verify category certificate."),
        row("eligibility", "PMT002", 2, "ST recognised in relation to domicile State/UT",
            "derived.tribe_listed_for_domicile", "equals", True, "mandatory", "manual_review",
            "ST status must be verified against the notified list for the domicile State/UT.",
            extra_note="Mapped to derived notified-ST-list fact; MISSING until an official list is seeded (OQ-10)."),
        row("eligibility", "PMT003", 3, "Passed Matriculation/Class X or higher recognised examination",
            "form.passed_class_x_or_higher", "equals", True, "mandatory", "fail",
            "Applicant must have passed Class X or a higher recognised examination."),
        row("eligibility", "PMT004", 4, "Recognised post-matric course and institution",
            "institution.eligibility_status", "equals", "verified_eligible", "mandatory", "manual_review",
            "Institution and course recognition must be verified from registry/empanelment records."),
        row("eligibility", "PMT005", 5, "Gross family income within ceiling (₹2,50,000/year)",
            "derived.family_income_total", "less_than_or_equal", 250000, "mandatory", "fail",
            "Gross family income exceeds the annual ceiling (combine parents' gross income as prescribed).",
            applies_when=orphan,
            extra_note="Income criterion does not apply to an orphan supported by a guardian; unknown guardianship yields manual review."),
        row("eligibility", "PMT006", 6, "Active scheduled-bank account linked with Aadhaar and mobile",
            "derived.bank_ready", "is_true", None, "mandatory", "manual_review",
            "Active scheduled-bank account in the student's name linked with Aadhaar and mobile must be verified."),
        row("eligibility", "PMT007", 7, "Only one scholarship/stipend at a time",
            "form.other_scholarship", "equals", False, "mandatory", "manual_review",
            "Student may hold only one scholarship/stipend at a time; verify choice and intimation through Head of Institution."),
        row("eligibility", "PMT008", 8, "Not moving to a different stream after completing a course",
            "form.completed_course_in_other_stream", "equals", False, "mandatory", "manual_review",
            "The guideline does not cover a diploma or degree in a different stream after completing a course (§3.2.1). An officer must check.",
            extra_note=(
                "Guideline section 3.2.1, asked as a yes/no question: no passes, yes routes to manual review (OQ-12)."
            )),
        row("eligibility", "PMT009", 9, "Top Class exclusion/transition check",
            "form.top_class_transition", "equals", False, "mandatory", "manual_review",
            "Check whether the student is transitioning from / covered under Top Class for this academic year."),
        row("eligibility", "PMT010", 10, "Non-government institution domicile-State empanelled",
            "institution.empanelment_compliant", "equals", True, "mandatory", "manual_review",
            "Non-government institution must be empanelled by the domicile State; government institutions are exempt.",
            applies_when=private_institution,
            extra_note="Rule applies only to private institutions; government institutions may be within/outside domicile State."),
        row("renewal", "PMTR001", 1, "Passed previous class and promoted (renewal)", "form.previous_class_result",
            "equals", "pass", "mandatory", "manual_review",
            "Renewal normally requires passing the previous class and promotion."),
        row("renewal", "PMTR002", 2, "Promoted to next class / university promotion documented",
            "form.promoted_to_next_class", "equals", True, "mandatory", "manual_review",
            "Promotion to the next class must be verified; university promotion despite pending junior exam may qualify if otherwise eligible."),
        row("renewal", "PMTR003", 3, "Illness/unforeseen-event exception supported by proof and Head of Institution certification",
            "form.illness_or_unforeseen_exception_certified", "equals", True, "conditional", "manual_review",
            "If previous year failed due to illness/unforeseen event, evidence and Head of Institution certification are required.",
            applies_when={"fact": "form.previous_class_result", "equals": "fail"}),
        row("renewal", "PMTR004", 4, "Continuous course (renewal stipend continuity)",
            "form.continuous_course_verified", "equals", True, "mandatory", "manual_review",
            "Renewal stipend begins the month after the previous paid period for a continuous course."),
        row("renewal", "PMTR005", 5, "Course/institution change approved in advance", 
            "form.course_or_institution_change_approved", "equals", True, "conditional", "manual_review",
            "Course/institution change without prior State approval may lead to cancellation/recovery.",
            applies_when={"fact": "form.course_or_institution_changed", "equals": True}),
        row("renewal", "PMTR006", 6, "Course not discontinued", "form.course_discontinued", "equals", False,
            "mandatory", "manual_review",
            "Course discontinued: renewal not payable; refund may be required at State discretion."),
        row("renewal", "PMTR007", 7, "No false statement", "application.false_statement_detected", "equals", False,
            "mandatory", "manual_review",
            "False statement may lead to cancellation and other consequences."),
        row("renewal", "PMTR008", 8, "No stipend during remunerated internship/practical training",
            "form.remunerated_internship_active", "equals", False, "informational", "manual_review",
            "Stipend is not payable for a period of remunerated internship/practical training."),
        row("renewal", "PMTR009", 9, "Continuing eligibility verified", "application.continuing_eligibility_verified",
            "equals", True, "mandatory", "manual_review",
            "Renewal is allowed subject to continuing eligibility."),
        row("renewal", "PMTR010", 10, "Good conduct", "form.good_conduct_status", "equals", True,
            "mandatory", "manual_review",
            "The award continues subject to good conduct; the institution must confirm it.",
            extra_note="Guideline section 7 (ii) and (viii)."),
        row("renewal", "PMTR011", 11, "Regular attendance", "form.regular_attendance_confirmed", "equals", True,
            "mandatory", "manual_review",
            "The award continues subject to regularity in attendance; the institution must confirm it.",
            extra_note="Guideline section 7 (ii) and (viii)."),
    ]


# ---------------------------------------------------------------------------------------
# Bundle assembly
# ---------------------------------------------------------------------------------------


def build_pre_matric() -> dict[str, Any]:
    elig = load(PRE / "03_Eligibility_and_Rules" / "eligibility_rules.json")["rules"]
    renew = load(PRE / "03_Eligibility_and_Rules" / "renewal_rules.json")["rules"]
    rules = map_rules(elig, "eligibility", PM_OVERRIDES) + map_rules(
        renew, "renewal", PM_OVERRIDES,
        note_suffix="Project rule derived from guideline continuation requirements in the research package (no official source object).",
    )
    fields = pre_matric_form_fields()
    for rows in fields.values():
        for sequence, row in enumerate(rows, start=1):
            row["sequence"] = sequence
    return {
        "scheme_code": "MOTA_PRE_MATRIC_ST",
        "academic_year": "2025-26",
        "version_label": "v3",
        "guideline_title": "Guidelines for Pre-Matric Scholarship for ST Students studying in Classes IX and X (17 October 2022)",
        "guideline_date": "2022-10-17",
        "guideline_url": "https://tribal.nic.in/downloads/guidelines/pre-matric/guidelines-Pre-matric-17-Oct-2022.pdf",
        "source_notes": (
            "[Pending verification] Guideline coverage 2021-22 to 2025-26; continuation/amendment for 2026-27 not yet sourced "
            "(OQ-01). Seeded active version is 2025-26. Rules preserve research failure_result semantics (mostly manual_review); "
            "research-only operators/severities are documented in ADR-023. PM002 is mapped to derived.tribe_listed_for_domicile "
            "which stays MISSING until an official notified-ST list is seeded (OQ-10). The income certificate (PMDOC004) and "
            "rules PM009/PMR007 are not required for an orphan supported by a guardian, applying the documented income-condition "
            "exception (PM008; test case PM_ELG_004)."
        ),
        "effective_from": "2022-10-17",
        "effective_to": None,
        "rules": rules,
        "form_fields": fields,
        "document_requirements": pre_matric_documents(),
        "benefit_components": pre_matric_benefits(),
        "workflow": standard_state_workflow(
            "[Provisional configuration derived from repository research summaries; Pending verification OQ-08.] "
            "Institution review -> District review -> State/UT review -> Approved/Rejected. District-stage applicability "
            "for Pre-Matric is pending verification."
        ),
    }


def build_post_matric() -> dict[str, Any]:
    fields = post_matric_form_fields()
    for rows in fields.values():
        for sequence, row in enumerate(rows, start=1):
            row["sequence"] = sequence
    return {
        "scheme_code": "MOTA_POST_MATRIC_ST",
        "academic_year": "2025-26",
        "version_label": "v3",
        "guideline_title": "Post-Matric Scholarship for ST Students guideline dated 15 March 2023 (applicable from 1 April 2022)",
        "guideline_date": "2023-03-15",
        "guideline_url": None,
        "source_notes": (
            "[Pending verification] Rules normalised from research prose (OQ-12); verify amendments and State/UT "
            "instructions for 2026-27 (OQ-01). Seeded active version is 2025-26. auto_reject=false and human_review=true "
            "in the research package; ambiguous conditions (different-stream restriction) always route to manual review. "
            "Private-institution fee ceilings and compulsory fees are reference-only and excluded from simulated totals."
        ),
        "effective_from": "2022-04-01",
        "effective_to": None,
        "rules": post_matric_rules(),
        "form_fields": fields,
        "document_requirements": post_matric_documents(),
        "benefit_components": post_matric_benefits(),
        "workflow": standard_state_workflow(
            "[Provisional configuration derived from repository research summaries; Pending verification OQ-08.] "
            "Institution review -> District review -> State/UT review -> Approved/Rejected. District-stage applicability "
            "is pending verification; State/UT awards even if the student studies elsewhere."
        ),
    }


def build_nfst() -> dict[str, Any]:
    elig = load(NFST / "03_Eligibility_and_Rules" / "eligibility_rules.json")["rules"]
    renew = load(NFST / "03_Eligibility_and_Rules" / "renewal_rules.json")["rules"]
    rules = with_mphil_tenure(map_rules(elig, "eligibility", NF_OVERRIDES), "NF009") + with_mphil_tenure(
        map_rules(
            renew, "renewal", NF_OVERRIDES,
            note_suffix="Project rule derived from guideline continuation requirements in the research package (no official source object).",
        ),
        "NFR004",
    )
    fields = nfst_form_fields()
    for rows in fields.values():
        for sequence, row in enumerate(rows, start=1):
            row["sequence"] = sequence
    return {
        "scheme_code": "MOTA_NFST_ST",
        "academic_year": "2026-27",
        "version_label": "v3",
        "guideline_title": "Revised Guidelines of National Fellowship Scheme for Higher Education of Scheduled Tribe Students (selection year 2026-27 onwards)",
        "guideline_date": None,
        "guideline_url": None,
        "source_notes": (
            "[Pending verification] Selection year 2026-27 onwards; rates effective from 1 April 2026 (guideline date not "
            "recorded in research package). NF003 (PG >= 55%) and NF005 age cut-off conflict with portal text (OQ-05); "
            "NF016 income criterion is not_evaluated. Renewal rules are project-derived continuation requirements. "
            "Annexure numbering and Ministry/Committee routing are pending verification (OQ-07). Contingency and HRA "
            "components are reference-only and excluded from simulated totals (ADR-021, OQ-06)."
        ),
        "effective_from": "2026-04-01",
        "effective_to": None,
        "rules": rules,
        "form_fields": fields,
        "document_requirements": nfst_documents(),
        "benefit_components": nfst_benefits(),
        "workflow": nfst_workflow(),
    }


def main() -> None:
    bundles = {
        "pre_matric_2025_26.json": build_pre_matric(),
        "post_matric_2025_26.json": build_post_matric(),
        "nfst_2026_27.json": build_nfst(),
    }
    for name, payload in bundles.items():
        write(name, payload)
        print(
            f"wrote {name}: rules={len(payload['rules'])} docs={len(payload['document_requirements'])} "
            f"benefits={len(payload['benefit_components'])} fields={sum(len(v) for v in payload['form_fields'].values())} "
            f"stages={len(payload['workflow']['stages'])} transitions={len(payload['workflow']['transitions'])}"
        )


if __name__ == "__main__":
    main()
