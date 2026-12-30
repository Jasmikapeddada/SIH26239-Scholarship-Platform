"""Small valid files for upload tests. Nothing here resembles a real document."""

from __future__ import annotations

import io

from PIL import Image
from pypdf import PdfWriter


def image(kind: str = "PNG", colour: tuple[int, int, int] = (10, 120, 90), size=(40, 40)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, kind)
    return out.getvalue()


def pdf(title: str = "test", password: str | None = None, pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(100, 100)
    writer.add_metadata({"/Title": title})
    if password:
        writer.encrypt(password, algorithm="RC4-128")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def sample_for(slot: dict) -> tuple[str, bytes]:
    if "pdf" in slot["accepted_formats"]:
        return f"{slot['slot_key']}.pdf", pdf(slot["slot_key"])
    return f"{slot['slot_key']}.jpg", image("JPEG")


def upload(client, headers, app_id: str, slot_key: str, name: str, data: bytes):
    return client.post(
        f"/api/v1/applications/{app_id}/documents",
        data={"slot_key": slot_key},
        files={"file": (name, data, "application/octet-stream")},
        headers=headers,
    )


def upload_needed(client, headers, app: dict) -> dict:
    for slot in app["documents"]:
        if slot["needed"] == "yes" and slot["file"] is None:
            response = upload(client, headers, app["id"], slot["slot_key"], *sample_for(slot))
            assert response.status_code == 201, response.text
            app = response.json()
    return app
