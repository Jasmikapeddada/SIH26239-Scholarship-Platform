"""Controlled vocabularies shared across models, services and engines.

These mirror docs/design/02-database-design.md section 2. Database columns store
VARCHAR values validated against these enums / CHECK constraints.
"""

from enum import StrEnum


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


class RoleCode(StrEnum):
    STUDENT = "STUDENT"
    INSTITUTION_OFFICER = "INSTITUTION_OFFICER"
    DISTRICT_OFFICER = "DISTRICT_OFFICER"
    STATE_OFFICER = "STATE_OFFICER"
    CENTRAL_OFFICER = "CENTRAL_OFFICER"
    SELECTION_COMMITTEE = "SELECTION_COMMITTEE"
    ADMIN = "ADMIN"


OFFICER_ROLE_CODES = frozenset(
    {
        RoleCode.INSTITUTION_OFFICER,
        RoleCode.DISTRICT_OFFICER,
        RoleCode.STATE_OFFICER,
        RoleCode.CENTRAL_OFFICER,
        RoleCode.SELECTION_COMMITTEE,
    }
)


class ScopeType(StrEnum):
    INSTITUTION = "institution"
    DISTRICT = "district"
    STATE = "state"
    MINISTRY = "ministry"
    COMMITTEE = "committee"


class AssignmentStatus(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"


class SchemeStatus(StrEnum):
    ACTIVE = "active"
    RESEARCH_PENDING = "research_pending"
    INACTIVE = "inactive"


class VersionStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    RETIRED = "retired"


class IntegrationMode(StrEnum):
    MANUAL = "manual"
    MOCK = "mock"
    LIVE = "live"


class RuleSet(StrEnum):
    ELIGIBILITY = "eligibility"
    RENEWAL = "renewal"


class RuleSeverity(StrEnum):
    MANDATORY = "mandatory"
    CONDITIONAL = "conditional"
    INFORMATIONAL = "informational"
    NOT_EVALUATED = "not_evaluated"
    EXCEPTION = "exception"


class RuleOutcome(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    MISSING_INFORMATION = "MISSING_INFORMATION"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class RuleFailureResult(StrEnum):
    FAIL = "fail"
    MANUAL_REVIEW = "manual_review"
    MISSING_INFORMATION = "missing_information"
    NOT_APPLICABLE = "not_applicable"


class EligibilityOverall(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    INCOMPLETE_INFORMATION = "INCOMPLETE_INFORMATION"
    MANUAL_REVIEW_REQUIRED = "MANUAL_REVIEW_REQUIRED"


class RequirementType(StrEnum):
    MANDATORY = "mandatory"
    CONDITIONAL = "conditional"
    INFORMATIONAL = "informational"


class FormFieldInputType(StrEnum):
    TEXT = "text"
    TEXTAREA = "textarea"
    NUMBER = "number"
    DATE = "date"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    MULTISELECT = "multiselect"
    INSTITUTION_SELECT = "institution_select"
    PROGRAM_SELECT = "program_select"


class BenefitCalcKind(StrEnum):
    PER_MONTH_FIXED = "per_month_fixed"
    PER_YEAR_FIXED = "per_year_fixed"
    REFERENCE_ONLY = "reference_only"
    PERCENT_TIER = "percent_tier"
    FEE_CAP_REFERENCE = "fee_cap_reference"


class AppType(StrEnum):
    FRESH = "fresh"
    RENEWAL = "renewal"


class ApplicationStatus(StrEnum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    AI_PROCESSING = "AI_PROCESSING"
    CORRECTION_REQUIRED = "CORRECTION_REQUIRED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


ACTIVE_APPLICATION_STATUSES = frozenset(
    {
        ApplicationStatus.DRAFT,
        ApplicationStatus.SUBMITTED,
        ApplicationStatus.AI_PROCESSING,
        ApplicationStatus.CORRECTION_REQUIRED,
        ApplicationStatus.UNDER_REVIEW,
        ApplicationStatus.APPROVED,
    }
)


class AIStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    NEEDS_REUPLOAD = "NEEDS_REUPLOAD"


class StageKey(StrEnum):
    INSTITUTION_REVIEW = "INSTITUTION_REVIEW"
    DISTRICT_REVIEW = "DISTRICT_REVIEW"
    STATE_REVIEW = "STATE_REVIEW"
    MINISTRY_REVIEW = "MINISTRY_REVIEW"
    COMMITTEE_REVIEW = "COMMITTEE_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ReviewAction(StrEnum):
    VERIFY_FORWARD = "verify_forward"
    REQUEST_CORRECTION = "request_correction"
    REMARK = "remark"
    RECOMMEND_APPROVE = "recommend_approve"
    RECOMMEND_REJECT = "recommend_reject"
    REJECT = "reject"
    APPROVE = "approve"


class WithdrawalPolicy(StrEnum):
    """When a student may withdraw a submitted application."""

    NOT_ALLOWED = "not_allowed"
    BEFORE_REVIEW = "before_review"


class BankAccountType(StrEnum):
    SCHEDULED_BANK_ACCOUNT = "scheduled_bank_account"
    OTHER = "other"


class CorrectionSource(StrEnum):
    OFFICER = "officer"
    AI_SYSTEM = "ai_system"


class CorrectionStatus(StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"
    CANCELLED = "cancelled"


class CorrectionItemType(StrEnum):
    FIELD = "field"
    DOCUMENT = "document"
    OTHER = "other"


class JobStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    NEEDS_REUPLOAD = "NEEDS_REUPLOAD"


class JobType(StrEnum):
    INITIAL_PROCESSING = "initial_processing"
    DOCUMENT_RERUN = "document_rerun"
    FULL_RERUN = "full_rerun"


class FindingType(StrEnum):
    MISSING_DOCUMENT = "missing_document"
    WRONG_DOCUMENT_TYPE = "wrong_document_type"
    UNREADABLE_DOCUMENT = "unreadable_document"
    LOW_QUALITY_IMAGE = "low_quality_image"
    CLASSIFICATION_MISMATCH = "classification_mismatch"
    LOW_CONFIDENCE_EXTRACTION = "low_confidence_extraction"
    MISSING_FIELD = "missing_field"
    VALUE_MISMATCH = "value_mismatch"
    POSSIBLE_MATCH = "possible_match"
    DUPLICATE_DOCUMENT = "duplicate_document"
    EXCEPTION_CLAIM = "exception_claim"
    AI_JOB_FAILED = "ai_job_failed"
    OTHER = "other"


class FindingSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    REVIEW_REQUIRED = "review_required"
    BLOCKING = "blocking"


class FindingStatus(StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    OVERRIDDEN = "overridden"
    RESOLVED = "resolved"


class ComponentType(StrEnum):
    CLASSIFIER = "classifier"
    OCR_ENGINE = "ocr_engine"
    EXTRACTOR = "extractor"
    MATCHER = "matcher"
    PREPROCESSOR = "preprocessor"
    PIPELINE = "pipeline"


class PaymentStatus(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    RETURNED = "RETURNED"


class NotificationType(StrEnum):
    APPLICATION_SUBMITTED = "application_submitted"
    APPLICATION_WITHDRAWN = "application_withdrawn"
    AI_COMPLETED = "ai_completed"
    AI_FAILED = "ai_failed"
    CORRECTION_REQUESTED = "correction_requested"
    CORRECTION_RESOLVED = "correction_resolved"
    STAGE_CHANGED = "stage_changed"
    APPLICATION_APPROVED = "application_approved"
    APPLICATION_REJECTED = "application_rejected"
    PAYMENT_UPDATED = "payment_updated"
    SYSTEM = "system"


class DocumentValidationCode(StrEnum):
    VALID = "VALID"
    WRONG_TYPE = "WRONG_TYPE"
    UNREADABLE = "UNREADABLE"
    LOW_QUALITY = "LOW_QUALITY"
    MISSING = "MISSING"
    DUPLICATE = "DUPLICATE"
    SUPERSEDED = "SUPERSEDED"
    PENDING_AI = "PENDING_AI"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class SchemeEligibilityStatus(StrEnum):
    VERIFIED_ELIGIBLE = "verified_eligible"
    PENDING_VERIFICATION = "pending_verification"
    NOT_ELIGIBLE = "not_eligible"
    NOT_ENOUGH_EVIDENCE = "not_enough_evidence"


class InstitutionStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class InstitutionCodeType(StrEnum):
    UDISE = "UDISE"
    AISHE = "AISHE"
    APSCHE = "APSCHE"
    SYNTHETIC = "SYNTHETIC"
    OTHER = "OTHER"


class ManagementType(StrEnum):
    GOVERNMENT = "government"
    GOVERNMENT_AIDED = "government_aided"
    PRIVATE = "private"
    OTHER = "other"


class InstitutionType(StrEnum):
    SCHOOL = "school"
    COLLEGE = "college"
    UNIVERSITY = "university"
    INSTITUTE = "institute"
    OTHER = "other"


class GuardianStatus(StrEnum):
    BOTH_PARENTS = "both_parents"
    ONE_PARENT_ALIVE = "one_parent_alive"
    ORPHAN_SUPPORTED_BY_GUARDIAN = "orphan_supported_by_guardian"


class IntegrationProviderKey(StrEnum):
    DOCUMENT_PROVIDER = "document_provider"
    PAYMENT_PROVIDER = "payment_provider"
    IDENTITY_PROVIDER = "identity_provider"
    INSTITUTION_REGISTRY_PROVIDER = "institution_registry_provider"


PROTOTYPE_DISCLAIMER = (
    "Academic prototype (SIH26239). Not a Government portal. Synthetic data only. "
    "AI findings are advisory; authorised officers decide. Payments are simulated."
)
