"""Create placeholder files for trying out uploads: python scripts/make_sample_documents.py

One page per configured document, saying only what it stands for. These are not synthetic
documents (Phase 7 makes those): they have no fields, names, numbers, seals or logos.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CONFIGS = Path(__file__).resolve().parents[1] / "app" / "seed" / "configs"
OUT = Path(__file__).resolve().parents[2] / "sample_documents"


def page(label: str, scheme: str) -> Image.Image:
    sheet = Image.new("RGB", (827, 1169), "white")
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((30, 30, 797, 1139), outline="black", width=3)
    for top, size, text in (
        (180, 46, "SAMPLE"),
        (250, 30, "Not a real document"),
        (480, 34, label),
        (560, 24, scheme),
        (1040, 22, "Placeholder for testing uploads. Contains no personal data."),
    ):
        font = ImageFont.load_default(size)
        width = draw.textlength(text, font=font)
        if width > 720:
            font = ImageFont.load_default(size * 720 / width)
        draw.text((413, top), text, fill="black", font=font, anchor="mm")
    return sheet


def main() -> None:
    for path in sorted(CONFIGS.glob("*.json")):
        config = json.loads(path.read_text(encoding="utf-8"))
        name = config["scheme_code"].removeprefix("MOTA_").removesuffix("_ST").lower()
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        for row in config["document_requirements"]:
            kind = "pdf" if "pdf" in row["accepted_formats"] else "jpg"
            label = re.sub(r"\s+", " ", row["label"])
            page(label, name.replace("_", " ").upper()).save(folder / f"{row['slot_key']}.{kind}")
    print(f"Wrote {len(list(OUT.rglob('*.*')))} files to {OUT}")


if __name__ == "__main__":
    main()
