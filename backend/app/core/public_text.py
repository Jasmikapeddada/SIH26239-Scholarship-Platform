"""Remove internal project references from text shown outside the admin portal.

Configuration rows keep full provenance (question/decision ids, research file names) for
administrators. Students, officers and the public see the same text without those ids;
the fact that something still needs verification is kept, in plain words.
"""

from __future__ import annotations

import re

_REF = r"(?:OQ|ADR)-\d+"
_SUBSTITUTIONS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(rf"\s*\[{_REF}[^\]]*\]"), ""),
    (re.compile(rf"(?<=\.)\s*\[Pending verification\](?:\s*{_REF})?"), " To be verified"),
    (re.compile(rf"\[Pending verification\](?:\s*{_REF})?"), "to be verified"),
    (re.compile(rf"\s*[;,]?\s*{_REF}(?:\s*,\s*{_REF})*"), ""),
    (re.compile(r"\s*\([^()]*\.(?:csv|json)[^()]*\)"), ""),
    (re.compile(r"\s*;\s*[\w.]+\.csv\b[^;)]*"), ""),
    (re.compile(r"\brequired_documents\.json(?:\s+renewal_application_documents\.\w+)?"), "document list"),
    (re.compile(r"\s*\(\s*\)"), ""),
    (re.compile(r"[ \t]{2,}"), " "),
)


def public_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = value
    for pattern, replacement in _SUBSTITUTIONS:
        text = pattern.sub(replacement, text)
    return text.strip() or None
