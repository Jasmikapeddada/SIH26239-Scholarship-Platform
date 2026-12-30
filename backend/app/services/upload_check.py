"""Decides whether an uploaded file is safe to keep.

The file's own content decides its type. The browser's content type is never trusted.
"""

from __future__ import annotations

import io
import logging
import unicodedata
import warnings
from dataclasses import dataclass

from PIL import Image
from pypdf import PdfReader

from app.core.errors import AppError
from app.schemas.applications import AADHAAR_LIKE

MAX_PIXELS = 60_000_000
_SIGNATURES = ((b"%PDF-", "pdf"), (b"\xff\xd8\xff", "jpg"), (b"\x89PNG\r\n\x1a\n", "png"))
MIME_TYPES = {"pdf": "application/pdf", "jpg": "image/jpeg", "png": "image/png"}

logging.getLogger("pypdf").setLevel(logging.CRITICAL)


@dataclass(frozen=True)
class CheckedFile:
    data: bytes
    filename: str
    extension: str

    @property
    def mime_type(self) -> str:
        return MIME_TYPES[self.extension]


def _reject(code: str, message: str, status: int) -> AppError:
    return AppError(code, message, status, [{"field": "file", "issue": message}])


def safe_filename(name: str | None) -> str:
    """The name shown back to people. It is never used as a path."""

    base = (name or "").replace("\\", "/").rsplit("/", 1)[-1]
    base = "".join(char for char in base if unicodedata.category(char)[0] != "C")
    # Downloaded Aadhaar files often carry a number in their name.
    base = AADHAAR_LIKE.sub("XXXXXXXXXXXX", base).strip()
    stem, dot, extension = base.rpartition(".")
    return f"{stem[:150]}{dot}{extension[:10]}" if stem else (base[:150] or "document")


def _check_image(data: bytes) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG"]) as image:
            if image.width * image.height > MAX_PIXELS:
                raise _reject("VALIDATION_ERROR", "This picture is too large. Use a smaller picture.", 422)
            image.load()


def _check_pdf(data: bytes) -> None:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise _reject(
            "VALIDATION_ERROR",
            "This PDF is locked with a password. Upload a copy that opens without one.",
            422,
        )
    _ = reader.pages[0].mediabox


def check_upload(data: bytes, filename: str | None, accepted_formats: list[str], max_mb: int) -> CheckedFile:
    accepted = {fmt.lower().replace("jpeg", "jpg") for fmt in accepted_formats} & MIME_TYPES.keys()
    ordered = [fmt.upper() for fmt in ("pdf", "jpg", "png") if fmt in accepted]
    names = " or ".join([", ".join(ordered[:-1]), ordered[-1]]) if len(ordered) > 1 else "".join(ordered)
    if len(data) > max_mb * 1024 * 1024:
        raise _reject("FILE_TOO_LARGE", f"This file is larger than {max_mb} MB.", 413)
    if not data:
        raise _reject("VALIDATION_ERROR", "This file is empty.", 422)
    name = safe_filename(filename)
    claimed = name.rpartition(".")[2].lower().replace("jpeg", "jpg")
    actual = next((kind for prefix, kind in _SIGNATURES if data.startswith(prefix)), None)
    if claimed not in accepted or actual is None:
        raise _reject("UNSUPPORTED_MEDIA_TYPE", f"Upload a {names} file.", 415)
    if actual != claimed:
        raise _reject(
            "UNSUPPORTED_MEDIA_TYPE",
            f"This file is named .{claimed} but contains something else. Upload the original {names} file.",
            415,
        )
    try:
        (_check_pdf if actual == "pdf" else _check_image)(data)
    except AppError:
        raise
    except Exception:  # Any parser failure means the file cannot be opened.
        raise _reject("VALIDATION_ERROR", "This file is damaged and cannot be opened.", 422) from None
    return CheckedFile(data=data, filename=name, extension=actual)


__all__ = ["CheckedFile", "MAX_PIXELS", "check_upload", "safe_filename"]

