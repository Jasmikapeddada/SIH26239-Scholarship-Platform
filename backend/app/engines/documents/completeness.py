"""Document completeness evaluator (docs/design/04-rules-engine-design.md §9).

Consumes ``document_requirements`` rows, an application type and the current document
states per slot. It never auto-rejects: it reports which slots are satisfied, missing,
invalid or need review so the submission gate and officer UI can render clear guidance.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from app.engines.rules.conditions import evaluate_condition
from app.engines.rules.facts import FactResolver
from app.engines.rules.hashing import rule_attr

STATE_SATISFIED = "SATISFIED"
STATE_MISSING = "MISSING"
STATE_INVALID = "INVALID"
STATE_UNREADABLE = "UNREADABLE"
STATE_PENDING_AI = "PENDING_AI"
STATE_WRONG_TYPE = "WRONG_TYPE"
STATE_DUPLICATE = "DUPLICATE"
STATE_NOT_REQUIRED = "NOT_REQUIRED"
STATE_MANUAL_REVIEW = "MANUAL_REVIEW"
STATE_OPTIONAL = "OPTIONAL"

_PRESENT_VALUES = frozenset(
    {
        "available",
        "valid",
        "valid_for_class_x",
        "valid_for_class_ix_and_x",
        "verified",
        "previously_verified",
        "present",
        "uploaded",
        "ok",
    }
)
_INVALID_VALUES = frozenset(
    {"invalid", "expired", "expired_or_not_valid_for_application", "expired_or_not_valid"}
)
_PENDING_VALUES = frozenset({"queued", "processing", "pending", "pending_ai"})


@dataclass
class SlotEvaluation:
    slot_key: str
    label: str
    requirement_type: str
    state: str
    blocking: bool
    message: str
    expected_document_type: str | None = None
    accepted_formats: list[str] = field(default_factory=list)
    sequence: int = 0
    needs_attention: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "slot_key": self.slot_key,
            "label": self.label,
            "requirement_type": self.requirement_type,
            "state": self.state,
            "blocking": self.blocking,
            "needs_attention": self.needs_attention,
            "message": self.message,
            "expected_document_type": self.expected_document_type,
            "accepted_formats": list(self.accepted_formats),
            "sequence": self.sequence,
        }


@dataclass
class DocumentCompletenessResult:
    application_type: str
    complete: bool
    slots: list[SlotEvaluation] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "application_type": self.application_type,
            "complete": self.complete,
            "missing_slots": [slot.slot_key for slot in self.slots if slot.blocking],
            "slots": [slot.to_dict() for slot in self.slots],
        }


def _normalise_state(raw: Any) -> tuple[str, bool]:
    """Return (kind, needs_correction).

    ``kind`` is present / invalid / unreadable / pending / wrong_type / duplicate / missing.
    """

    if raw is None:
        return "missing", False
    if isinstance(raw, Mapping):
        status = str(raw.get("status") or "").strip().lower()
        ai_status = str(raw.get("ai_status") or "").strip().lower()
        quality = str(raw.get("quality") or "").strip().lower()
        if raw.get("wrong_type") is True or status == "wrong_type":
            return "wrong_type", True
        if raw.get("duplicate") is True or status == "duplicate":
            return "duplicate", True
        if status in {"missing", ""} and not ai_status:
            return "missing", False
        if ai_status in _PENDING_VALUES or status in _PENDING_VALUES:
            return "pending", False
        if status in {"unreadable", "low_quality"} or quality in {"unreadable", "low_quality"}:
            return "unreadable", True
        if status in _INVALID_VALUES:
            return "invalid", False
        if status in _PRESENT_VALUES:
            if ai_status in {"failed", "error"}:
                return "pending", True
            return "present", False
        return "missing", False
    text = str(raw).strip().lower()
    if not text or text == "missing":
        return "missing", False
    if text in {"unreadable", "low_quality"}:
        return "unreadable", True
    if text in {"wrong_type", "duplicate"}:
        return text, True
    if text in _PENDING_VALUES or text in {"failed", "error"}:
        return "pending", False
    if text in _INVALID_VALUES:
        return "invalid", False
    if text in _PRESENT_VALUES:
        return "present", False
    return "missing", False


def _document_state(documents: Mapping[str, Any], slot_key: str) -> Any:
    if slot_key in documents:
        return documents[slot_key]
    nested = documents.get("slots")
    if isinstance(nested, Mapping):
        return nested.get(slot_key)
    return None


def _make_slot(
    *,
    slot_key: str,
    label: str,
    requirement_type: str,
    state: str,
    blocking: bool,
    message: str,
    expected: str | None,
    formats: list[str],
    sequence: int,
) -> SlotEvaluation:
    return SlotEvaluation(
        slot_key=slot_key,
        label=label,
        requirement_type=requirement_type,
        state=state,
        blocking=blocking,
        message=message,
        expected_document_type=expected,
        accepted_formats=formats,
        sequence=sequence,
        needs_attention=state in {STATE_UNREADABLE, STATE_WRONG_TYPE, STATE_MANUAL_REVIEW},
    )


def evaluate_document_completeness(
    requirements: Iterable[Any],
    application_type: str,
    documents: Mapping[str, Any] | None = None,
    *,
    context: Mapping[str, Any] | None = None,
) -> DocumentCompletenessResult:
    documents = documents or {}
    resolver = FactResolver(context or {})
    rows = [
        row
        for row in requirements
        if rule_attr(row, "is_active", True)
        and rule_attr(row, "application_type") in (application_type, "both")
    ]
    rows.sort(key=lambda row: (rule_attr(row, "sequence", 0) or 0, str(rule_attr(row, "slot_key"))))

    slots: list[SlotEvaluation] = []
    for row in rows:
        slot_key = str(rule_attr(row, "slot_key"))
        label = str(rule_attr(row, "label"))
        requirement_type = str(rule_attr(row, "requirement_type"))
        expected = rule_attr(row, "expected_document_type")
        formats = list(rule_attr(row, "accepted_formats") or [])
        sequence = int(rule_attr(row, "sequence", 0) or 0)
        raw = _document_state(documents, slot_key)
        kind, needs_correction = _normalise_state(raw)

        base = {
            "slot_key": slot_key,
            "label": label,
            "requirement_type": requirement_type,
            "expected": expected,
            "formats": formats,
            "sequence": sequence,
        }

        def slot(state: str, blocking: bool, message: str, _base: dict[str, Any] = base) -> SlotEvaluation:
            return _make_slot(state=state, blocking=blocking, message=message, **_base)

        if requirement_type == "informational":
            if kind == "present":
                slots.append(slot(STATE_SATISFIED, False, "Document provided (optional)."))
            elif needs_correction and kind in {"unreadable", "wrong_type", "duplicate"}:
                slots.append(slot(STATE_OPTIONAL, False, "Optional document needs attention."))
            else:
                slots.append(slot(STATE_OPTIONAL, False, "Optional document; does not block submission."))
            continue

        if requirement_type == "conditional":
            condition_expr = rule_attr(row, "condition")
            if condition_expr is None:
                slots.append(
                    slot(STATE_MANUAL_REVIEW, False, "Conditional slot has no condition; officer must review.")
                )
                continue
            outcome = evaluate_condition(condition_expr, resolver)
            if outcome is False:
                slots.append(slot(STATE_NOT_REQUIRED, False, "Not required for this application."))
                continue
            if outcome is None:
                # Unknown condition: prompt student / officer verifies; never hard-block.
                slots.append(
                    slot(
                        STATE_MANUAL_REVIEW,
                        False,
                        "Condition could not be determined; verify whether this document applies.",
                    )
                )
                continue
        elif requirement_type != "mandatory":
            slots.append(
                slot(STATE_MANUAL_REVIEW, False, f"Unknown requirement type '{requirement_type}'.")
            )
            continue

        # Mandatory (or conditional found true).
        if kind == "missing" or kind == "duplicate":
            message = (
                "Required document is missing."
                if kind == "missing"
                else "Duplicate document detected in another slot."
            )
            slots.append(slot(STATE_MISSING, True, message))
        elif kind == "invalid":
            slots.append(
                slot(STATE_INVALID, True, "Document is expired or not valid for this application.")
            )
        elif kind == "unreadable":
            slots.append(
                slot(STATE_UNREADABLE, False, "Document looks unreadable or low quality; re-upload recommended.")
            )
        elif kind == "wrong_type":
            slots.append(
                slot(STATE_WRONG_TYPE, False, "Document appears to be a different type; officer reviews.")
            )
        elif kind == "pending":
            slots.append(
                slot(
                    STATE_PENDING_AI,
                    False,
                    "Document uploaded; AI checks are pending. Does not block submission.",
                )
            )
        else:
            slots.append(slot(STATE_SATISFIED, False, "Required document is present."))

    return DocumentCompletenessResult(
        application_type=application_type,
        complete=not any(slot.blocking for slot in slots),
        slots=slots,
    )
