"""A drawing surface that remembers every text it prints and where each data field landed."""

from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).with_name("fonts")
WATERMARK = "SYNTHETIC — NOT VALID"
NOTICE = "Fictional data for software testing only. Not an official document."
FAMILIES = {
    "sans": ("LiberationSans-Regular", "LiberationSans-Bold"),
    "serif": ("LiberationSerif-Regular", "LiberationSerif-Bold"),
    "serif-italic": ("LiberationSerif-BoldItalic", "LiberationSerif-BoldItalic"),
    "verdana": ("DejaVuSans", "DejaVuSans-Bold"),
    "calibri": ("Carlito-Regular", "Carlito-Bold"),
    "blackletter": ("UnifrakturCook-Bold", "UnifrakturCook-Bold"),
    "telugu": ("NotoSansTelugu-Regular", "NotoSansTelugu-Bold"),
}
Box = tuple[float, float, float, float]


@lru_cache(maxsize=512)
def font(family: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"{FAMILIES[family][bold]}.ttf"), size, layout_engine=ImageFont.Layout.RAQM)


def is_telugu(ch: str) -> bool:
    return "\u0c00" <= ch <= "\u0c7f" or ch in "\u200c\u200d"


def runs(text: str) -> list[tuple[str, bool]]:
    """Split a mixed line into Telugu and Latin pieces, because no single bundled font has both."""
    result: list[tuple[str, bool]] = []
    for ch in text:
        telugu = is_telugu(ch) or (ch == " " and bool(result) and result[-1][1])
        if result and result[-1][1] == telugu:
            result[-1] = (result[-1][0] + ch, telugu)
        else:
            result.append((ch, telugu))
    return result


class Page:
    def __init__(self, width: int, height: int, background: str = "white") -> None:
        self.image = Image.new("RGB", (width, height), background)
        self.draw = ImageDraw.Draw(self.image)
        self.texts: list[dict[str, Any]] = []
        self.fields: dict[str, list[dict[str, Any]]] = {}
        self.regions: dict[str, list[Box]] = {}  # where photos, signatures and seals are
        # The page before its synthetic marks, and the marks alone, so tampering.py can edit under the marks.
        self.unmarked: Image.Image | None = None
        self.marks: Image.Image | None = None

    @property
    def width(self) -> int:
        return self.image.width

    @property
    def height(self) -> int:
        return self.image.height

    def length(self, text: str, size: int, family: str = "sans", bold: bool = False) -> float:
        return sum(font("telugu" if te else family, size, bold).getlength(part) for part, te in runs(text))

    def text(self, x: float, y: float, text: str, size: int = 22, family: str = "sans", *, bold: bool = False,
             fill: Any = "black", align: str = "left", field: str | None = None, underline: bool = False,
             max_width: float | None = None) -> float:
        """Draw one line with its top at y. Returns the x after the text."""
        while max_width and size > 9 and self.length(text, size, family, bold) > max_width:
            size -= 1
        length = self.length(text, size, family, bold)
        x -= {"left": 0, "center": length / 2, "right": length}[align]
        start, baseline = x, y + size
        for part, telugu in runs(text):
            face = font("telugu" if telugu else family, size, bold)
            self.draw.text((x, baseline), part, font=face, fill=fill, anchor="ls")
            x += face.getlength(part)
        if underline:
            self.draw.line((start, baseline + 3, x, baseline + 3), fill=fill, width=2)
        box = (round(start, 1), round(baseline - size * 0.95, 1), round(x, 1), round(baseline + size * 0.3, 1))
        if text.strip():
            self.texts.append({"text": text, "box": box})
        if field:
            face = {"x": start, "baseline": baseline, "size": size, "family": family, "bold": bold, "underline": underline, "fill": fill}
            self.fields.setdefault(field, []).append({"text": text, "box": box, "face": face})
        return x

    def paragraph(self, x: float, y: float, width: float, parts: list[Any], size: int = 20, family: str = "verdana",
                  leading: float = 1.75, indent: float = 0, fill: Any = "black") -> float:
        """Wrapped text. A part is a string, or (value, field) for a filled-in value. Returns the next y."""
        words: list[tuple[str, str | None, bool]] = []
        for part in parts:
            value, field = part if isinstance(part, tuple) else (part, None)
            words += [(word, field, isinstance(part, tuple)) for word in value.split()]
        lines: list[list[tuple[str, str | None, bool]]] = [[]]
        used, space = indent, self.length(" ", size, family)
        for word in words:
            length = self.length(word[0], size, family, word[2]) + space
            if used + length > width and lines[-1]:
                lines.append([])
                used = 0
            lines[-1].append(word)
            used += length
        cursor = x + indent
        for line in lines:
            groups: list[tuple[str, str | None, bool]] = []
            for word, field, value in line:
                if groups and groups[-1][1:] == (field, value):
                    groups[-1] = (f"{groups[-1][0]} {word}", field, value)
                else:
                    groups.append((word, field, value))
            first = len(self.texts)
            for text, field, value in groups:
                cursor = self.text(cursor, y, text, size, family, bold=value, underline=value, field=field, fill=fill)
                cursor += space
            # Record the line once, as a reader sees it, not once per piece.
            pieces = self.texts[first:]
            del self.texts[first:]
            boxes = [p["box"] for p in pieces]
            self.texts.append({"text": " ".join(p["text"] for p in pieces),
                               "box": (boxes[0][0], boxes[0][1], boxes[-1][2], boxes[0][3])})
            y += size * leading
            cursor = x
        return y

    def arc_text(self, cx: float, cy: float, radius: float, text: str, size: int, family: str, fill: Any) -> None:
        face = font(family, size, True)
        widths = [face.getlength(ch) for ch in text]
        angle = -sum(widths) / radius / 2
        for ch, width in zip(text, widths, strict=True):
            middle = angle + width / radius / 2
            glyph = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
            ImageDraw.Draw(glyph).text((size * 1.5, size * 1.5), ch, font=face, fill=fill, anchor="ms")
            glyph = glyph.rotate(-math.degrees(middle), resample=Image.Resampling.BICUBIC)
            px, py = cx + radius * math.sin(middle), cy - radius * math.cos(middle)
            self.image.paste(glyph, (round(px - size * 1.5), round(py - size * 1.5)), glyph)
            angle += width / radius
        half = sum(widths) / 2
        self.texts.append({"text": text, "box": (cx - half, cy - radius - size, cx + half, cy - radius + size * 2)})

    def paste(self, other: Page, x: int, y: int) -> None:
        self.image.paste(other.image, (x, y))
        if self.unmarked and self.marks and other.unmarked and other.marks:
            self.unmarked.paste(other.unmarked, (x, y))
            self.marks.paste(other.marks, (x, y))
        for name, boxes in other.regions.items():
            self.regions.setdefault(name, []).extend((x0 + x, y0 + y, x1 + x, y1 + y) for x0, y0, x1, y1 in boxes)

        def moved(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
            return [{"text": i["text"], "box": tuple(v + d for v, d in zip(i["box"], (x, y, x, y), strict=True))} for i in items]

        self.texts += moved(other.texts)
        for name, items in other.fields.items():
            faces = [{**i["face"], "x": i["face"]["x"] + x, "baseline": i["face"]["baseline"] + y} for i in items]
            self.fields.setdefault(name, []).extend({**m, "face": f} for m, f in zip(moved(items), faces, strict=True))

    # Decoration. Every emblem, stamp, photo and code below is a made-up placeholder.

    def emblem(self, cx: int, cy: int, r: int, colour: str) -> None:
        d = self.draw
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=colour, width=max(2, r // 14))
        d.ellipse((cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8), outline=colour, width=2)
        d.polygon([(cx - r * 0.5, cy - r * 0.2), (cx, cy), (cx, cy + r * 0.45), (cx - r * 0.5, cy + r * 0.25)], outline=colour, width=3)
        d.polygon([(cx + r * 0.5, cy - r * 0.2), (cx, cy), (cx, cy + r * 0.45), (cx + r * 0.5, cy + r * 0.25)], outline=colour, width=3)
        d.ellipse((cx - r * 0.12, cy - r * 0.5, cx + r * 0.12, cy - r * 0.26), fill=colour)

    def avatar(self, x: int, y: int, w: int, h: int, person: str, gender: str) -> None:
        """A cartoon face. The same applicant gets the same face on every document."""
        rng = random.Random(person)
        tile = Image.new("RGB", (w, h), rng.choice(["#cfe0ea", "#e6e0d2", "#d7dfd2", "#dcd6e6"]))
        d = ImageDraw.Draw(tile)
        skin, hair = rng.choice(["#a9745a", "#8d5b43", "#c08a68"]), rng.choice(["#1d1816", "#2b2019"])
        shirt = rng.choice(["#35506b", "#6b3f46", "#4a5d3a", "#8b8f98"])
        d.ellipse((w * 0.08, h * 0.72, w * 0.92, h * 1.4), fill=shirt)
        d.rectangle((w * 0.42, h * 0.55, w * 0.58, h * 0.78), fill=skin)
        long_hair = gender == "FEMALE"
        d.ellipse((w * 0.24, h * 0.1, w * 0.76, h * (0.76 if long_hair else 0.5)), fill=hair)
        d.ellipse((w * 0.29, h * 0.2, w * 0.71, h * 0.66), fill=skin)
        for ex in (0.41, 0.59):
            d.ellipse((w * ex - 3, h * 0.41 - 3, w * ex + 3, h * 0.41 + 3), fill="#1d1816")
        d.arc((w * 0.42, h * 0.47, w * 0.58, h * 0.57), 20, 160, fill="#5b3024", width=2)
        d.text((w / 2, h * 0.93), "NO REAL PERSON", font=font("sans", max(9, w // 10), True), fill="white", anchor="mm")
        self.image.paste(tile, (x, y))
        self.draw.rectangle((x, y, x + w, y + h), outline="#444", width=2)
        self.regions.setdefault("photo", []).append((x, y, x + w, y + h))

    def fake_qr(self, x: int, y: int, size: int, rng: random.Random, modules: int = 33) -> None:
        """Random squares in the shape of a QR code. It holds no data and does not scan."""
        d, step = self.draw, size / modules
        d.rectangle((x - 6, y - 6, x + size + 6, y + size + 6), fill="white")
        for r in range(modules):
            for c in range(modules):
                if rng.random() < 0.5:
                    d.rectangle((x + c * step, y + r * step, x + (c + 1) * step - 0.5, y + (r + 1) * step - 0.5), fill="black")
        for r, c in ((0, 0), (0, modules - 7), (modules - 7, 0)):
            d.rectangle((x + c * step, y + r * step, x + (c + 7) * step, y + (r + 7) * step), fill="black")
            d.rectangle((x + (c + 1) * step, y + (r + 1) * step, x + (c + 6) * step, y + (r + 6) * step), fill="white")
            d.rectangle((x + (c + 2) * step, y + (r + 2) * step, x + (c + 5) * step, y + (r + 5) * step), fill="black")

    def fake_barcode(self, x: int, y: int, w: int, h: int, rng: random.Random) -> None:
        cursor = float(x)
        while cursor < x + w:
            bar = rng.choice([2, 2, 3, 5])
            self.draw.rectangle((cursor, y, cursor + bar - 1, y + h), fill="black")
            cursor += bar + rng.choice([2, 2, 3, 4])

    def scribble(self, x: int, y: int, w: int, h: int, rng: random.Random, colour: str = "#1b2a6b") -> None:
        """A random squiggle where a signature would be. It copies nobody's signature."""
        points, phase, freq = [], rng.uniform(0, 6), rng.uniform(3, 8)
        loop, turns = rng.uniform(0.02, 0.09), rng.uniform(14, 34)
        for i in range(90):
            t = i / 89
            points.append((x + w * (t + loop * math.sin(t * turns + phase)),
                           y + h / 2 + h * 0.45 * math.sin(freq * t * 6.28 + phase) * (1 - 0.6 * t) * math.cos(t * 3)))
        self.draw.line(points, fill=colour, width=3, joint="curve")
        self.regions.setdefault("signature", []).append((x - 22, y - 6, x + w + 24, y + h + 10))
        self.text(x + w / 2, y + h - 8, "SPECIMEN", 13, bold=True, fill="#a33", align="center")

    def stamp(self, cx: int, cy: int, r: int, colour: str = "#3b3f8f") -> None:
        layer = Image.new("RGBA", (r * 2 + 4, r * 2 + 4), (0, 0, 0, 0))
        d, c = ImageDraw.Draw(layer), r + 2
        d.ellipse((2, 2, r * 2, r * 2), outline=colour, width=3)
        d.ellipse((r * 0.35, r * 0.35, r * 1.67, r * 1.67), outline=colour, width=2)
        for line, dy in (("SAMPLE", -0.2), ("OFFICE", 0.18)):
            d.text((c, c + r * dy), line, font=font("sans", max(10, r // 4), True), fill=colour, anchor="mm")
        layer = layer.rotate(12, resample=Image.Resampling.BICUBIC)
        self.image.paste(layer, (cx - r, cy - r), layer)
        self.regions.setdefault("seal", []).append((cx - r, cy - r, cx + r + 4, cy + r + 4))

    def guilloche(self, cx: float, cy: float, rx: float, ry: float, colour: str, petals: int = 9, rings: int = 14) -> None:
        for ring in range(rings):
            scale = 1 - ring * 0.045
            pts = []
            for step in range(361):
                a = math.radians(step)
                k = scale * (1 + 0.09 * math.sin(petals * a + ring * 0.25))
                pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
            self.draw.line(pts, fill=colour, width=1)

    def tiled_words(self, words: str, colour: str, size: int = 15, gap: int = 30, top: int = 0, bottom: int | None = None) -> None:
        face = font("sans", size)
        line = f"{words} " * 14
        for i, y in enumerate(range(top, bottom or self.height, gap)):
            self.draw.text((-(i % 3) * 60, y), line, font=face, fill=colour)

    def wavy_border(self, colour: str, light: str, width: int = 34) -> None:
        d, w, h = self.draw, self.width, self.height
        for inset, tone in ((8, colour), (width, "white")):
            d.rectangle((inset, inset, w - inset, h - inset), fill=None, outline=tone, width=width if tone == colour else 1)
        for x in range(8, w - 8, 14):
            for y in (8, h - 8 - width):
                d.arc((x, y, x + 22, y + width), 0, 360, fill=light, width=1)
        for y in range(8, h - 8, 14):
            for x in (8, w - 8 - width):
                d.arc((x, y, x + width, y + 22), 0, 360, fill=light, width=1)

    def watermark(self, banner_y: int, *, size: int = 26, banner: bool = True) -> None:
        """Always the last drawing step. The diagonal marks cross the photo and the data, so cropping can't remove them."""
        layer = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        face = font("sans", round(self.width / 17), True)
        tile = Image.new("RGBA", (round(face.getlength("SYNTHETIC SAMPLE")) + 20, face.size + 20), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((10, 5), "SYNTHETIC SAMPLE", font=face, fill=(200, 20, 20, 62))
        tile = tile.rotate(28, expand=True, resample=Image.Resampling.BICUBIC)
        rows = max(2, round(self.height / (tile.height * 1.15)))
        for r in range(rows):
            for c in range(2):
                x = round(self.width * (0.27 + 0.48 * c) - tile.width / 2 + (r % 2) * 30)
                layer.alpha_composite(tile, (max(0, x), min(max(0, round((r + 0.5) * self.height / rows - tile.height / 2)),
                                                            self.height - tile.height)))
        self.unmarked, self.marks = self.image.copy(), layer
        self.image.paste(layer, (0, 0), layer)
        if banner:
            d = self.draw
            height = round(size * 1.5)
            d.rectangle((0, banner_y, self.width, banner_y + height), fill="#c62828")
            wide = f"{WATERMARK}   |   {NOTICE}"
            text = wide if self.length(wide, round(size * 0.7), "sans", True) < self.width - 30 else WATERMARK
            self.text(self.width / 2, banner_y + size * 0.25, text, round(size * (0.7 if text == wide else 0.9)), bold=True,
                      fill="white", align="center")
