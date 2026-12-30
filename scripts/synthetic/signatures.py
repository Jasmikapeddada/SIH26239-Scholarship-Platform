"""Creates invented signatures for the fictional applicants, imitations of them, and signed declaration pages.

    python scripts/synthetic/signatures.py --out 05_Test_Data/synthetic_documents

Every signature is drawn from pen strokes by a formula. No real person's signature was used or copied.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import shutil
import sys
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "backend")]

import effects  # noqa: E402
import people  # noqa: E402
import templates  # noqa: E402
from page import FONTS, Page, font  # noqa: E402

FOLDERS = ("signatures", "signed_declarations")
TRUTH_FILES = ("signatures.csv", "signature_tests.csv", "signature_pairs.csv", "signed_declarations.csv", "signed_declarations.json",
               "signatures_summary.json")
WIDTH, HEIGHT, STRIP = 600, 240, 40  # the label strip is below the signature, so rows 0 to 239 hold the signature only
LABEL = "SYNTHETIC SIGNATURE — INVENTED, NOT A REAL PERSON"
INKS = ((26, 38, 110), (18, 24, 78), (40, 58, 150), (28, 28, 34), (12, 12, 16))
Strokes = list[np.ndarray]


def generator(*parts: Any) -> np.random.Generator:
    digest = hashlib.sha256(":".join(map(str, parts)).encode()).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "big"))


@lru_cache(maxsize=1)
def _letters() -> dict[str, Any]:
    return json.loads((FONTS / "hershey_strokes.json").read_text(encoding="utf-8"))


def _resample(points: np.ndarray, step: float = 0.5) -> np.ndarray:
    lengths = np.hypot(*np.diff(points, axis=0).T)
    points = points[np.append(True, lengths > 1e-6)]
    if len(points) < 2:
        return points
    along = np.append(0, np.cumsum(np.hypot(*np.diff(points, axis=0).T)))
    wanted = np.linspace(0, along[-1], max(3, round(along[-1] / step)))
    return np.stack([np.interp(wanted, along, points[:, i]) for i in (0, 1)], axis=1)


def _smooth(points: np.ndarray, sigma: float) -> np.ndarray:
    """Rounds the corners of a stroke without moving its two ends."""
    if len(points) < 5:
        return points
    reach = int(sigma * 3)
    kernel = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    padded = np.concatenate([2 * points[0] - points[reach:0:-1], points, 2 * points[-1] - points[-2:-reach - 2:-1]]) \
        if len(points) > reach + 1 else np.pad(points, ((reach, reach), (0, 0)), "edge")
    return np.stack([np.convolve(padded[:, i], kernel / kernel.sum(), "valid") for i in (0, 1)], axis=1)


def _habit(name: str, letter: str) -> np.ndarray:
    """How one person deforms one letter. Always the same for that person and letter."""
    rng = generator("habit", name, letter)
    size, bend = rng.normal(0, (0.13, 0.15, 0.16)), rng.normal(0, 0.95, 4)
    return np.array([*size, *bend, *rng.uniform(0, 6.28, 2)])


def style_of(applicant: dict[str, Any], seed: int) -> dict[str, Any]:
    """The way one fictional person signs."""
    rng = generator(seed, "style", applicant["applicant_id"])
    surname, given = applicant["full_name"].split()[0], applicant["full_name"].split()[-1]
    forms = [given, given, f"{surname[0]}. {given}", f"{surname[0]}.{given}", f"{given} {surname[0]}", surname, f"{given}{surname[:4]}",
             f"{given[0]}{surname}", f"{given[:3]}"]
    return {
        "name": applicant["applicant_id"], "text": forms[rng.integers(len(forms))], "hand": "joined" if rng.random() < 0.72 else "printed",
        "slant": rng.uniform(-0.12, 0.42), "stretch": rng.uniform(0.8, 1.35), "spacing": rng.uniform(0.72, 1.04),
        "capital": rng.uniform(1.0, 1.75), "fade": rng.choice([0, 0.02, 0.06, 0.1]), "slope": rng.uniform(-0.14, 0.05),
        "bow": rng.uniform(-0.0012, 0.0012), "round": rng.uniform(1.2, 2.6), "join": rng.random() < 0.6,
        "flourish": rng.choice(["none", "none", "underline", "underline_back", "tail", "loop", "dots", "strike"]),
        "flourish_shape": rng.uniform(-1, 1, 4), "pen": rng.uniform(2.1, 4.0), "contrast": rng.uniform(0.15, 0.55),
        "steady": rng.uniform(0.8, 1.5), "shaky": rng.choice([0, 0, 0, 0.06, 0.1, 0.15]), "skips": rng.choice([0, 0, 0.5]),
        "width": rng.uniform(330, 500),
    }


def template(style: dict[str, Any], imitator: str | None = None, own: float = 0) -> Strokes:
    """The strokes of a signature. An imitator lets some of their own letter shapes through."""
    letters, strokes, pen = _letters()[style["hand"]], [], 0.0
    count = 0
    for ch in style["text"]:
        if ch == " ":
            pen += 9 * style["spacing"]
            continue
        glyph, h = letters[ch], _habit(style["name"], ch)
        if imitator:
            h = (1 - own) * h + own * _habit(imitator, ch) * 1.25
        big = style["capital"] if ch.isupper() else 1.0
        fade = max(0.32, 1 - style["fade"] * count) if ch.islower() else 1.0
        drawn = []
        for raw in glyph["strokes"]:
            pts = _resample(np.array(raw, float) - [glyph["left"], 9])
            x, y = pts[:, 0], pts[:, 1]
            bend_x = h[3] * np.sin(y / 5 + h[7]) + h[4] * np.sin(y / 9 + h[8])
            bend_y = h[5] * np.sin(x / 5 + h[8]) + h[6] * np.sin(x / 8 + h[7])
            y = (y * (1 + h[1]) + bend_y * 0.7) * big * fade
            x = (x * (1 + h[0]) + bend_x * 0.7) * (1 + (big - 1) * 0.7) - h[2] * y
            drawn.append(np.stack([x + pen, y], axis=1))
        # Joined writing: carry the pen on from the last letter when the gap is short.
        if style["join"] and strokes and ch != "." and np.hypot(*(strokes[-1][-1] - drawn[0][0])) < 9:
            strokes[-1] = np.concatenate([strokes[-1], drawn.pop(0)])
        strokes += drawn
        pen += glyph["width"] * style["spacing"] * (1 + (big - 1) * 0.7) * (1 + h[0])
        count += ch.islower()
    strokes = [_smooth(_resample(s), style["round"]) for s in strokes]
    end, last = pen, strokes[-1][-1]
    f, t = style["flourish_shape"], np.linspace(0, 1, 60)
    if style["flourish"] in ("underline", "underline_back"):
        line = np.stack([end * (0.1 + 0.12 * f[0]) + t * end * (0.95 + 0.2 * f[1]),
                         9 + 3 * f[2] + 3.5 * np.sin(t * 3.1 + f[3]) * f[3] - 4 * t], axis=1)
        if style["flourish"] == "underline_back":
            back = np.stack([line[-1, 0] - t * end * 0.55, line[-1, 1] + 5.5 * np.sin(t * 3.1) + 2 * t], axis=1)
            line = np.concatenate([line, back])
        strokes.append(line)
    elif style["flourish"] == "tail":
        tail = np.stack([last[0] + t * (20 + 9 * f[0]), last[1] - 6 * np.sin(t * 4 + f[1]) * t - 5 * f[2] * t], axis=1)
        strokes[-1] = np.concatenate([strokes[-1], tail])
    elif style["flourish"] == "loop":
        turn = t * 6.6
        loop = np.stack([last[0] - (1 - np.cos(turn)) * end * (0.33 + 0.1 * f[0]) + 6 * t, last[1] + np.sin(turn) * (9 + 2 * f[1]) + 2 * t], axis=1)
        strokes[-1] = np.concatenate([strokes[-1], loop])
    elif style["flourish"] == "dots":
        for i in range(2):
            x = end * (0.45 + 0.2 * f[0]) + i * 5
            strokes.append(np.array([[x, 8.0], [x + 0.9, 8.3], [x + 1.2, 8.1]]))
    elif style["flourish"] == "strike":
        strokes.append(np.stack([end * (0.25 + 0.1 * f[0]) + t * end * 0.9, -4 - 3 * f[1] - 5 * t + 2 * np.sin(t * 5 + f[2])], axis=1))
    strokes = [_smooth(_resample(s), 1.2) for s in strokes]
    return [np.stack([s[:, 0] * style["stretch"] - style["slant"] * s[:, 1],
                      s[:, 1] + style["slope"] * s[:, 0] + style["bow"] * s[:, 0] ** 2], axis=1) for s in strokes]


def _field(strokes: Strokes, amount: float, wave: tuple[float, float], rng: np.random.Generator) -> Strokes:
    """Bends the whole signature smoothly, so neighbouring strokes move together."""
    parts = [(rng.normal(0, amount, 2), rng.uniform(0, 6.28), 6.28 / rng.uniform(*wave), rng.uniform(0, 6.28)) for _ in range(5)]
    return [s + sum(shift * np.sin((s[:, :1] * np.cos(a) + s[:, 1:] * np.sin(a)) * k + p) for shift, a, k, p in parts) / 1.6 for s in strokes]


def _along(strokes: Strokes, amount: float, wave: tuple[float, float], rng: np.random.Generator) -> Strokes:
    """Small sideways wandering of the pen along each stroke."""
    result = []
    for s in strokes:
        distance = np.arange(len(s))[:, None] * 0.5
        shake = sum(rng.normal(0, amount, 2) * np.sin(distance * 6.28 / rng.uniform(*wave) + rng.uniform(0, 6.28, 2)) for _ in range(3))
        result.append(s + shake)
    return result


def _tremor(strokes: Strokes, amount: float, rng: np.random.Generator) -> Strokes:
    """Irregular shaking of a slow or unsteady hand."""
    if not amount:
        return strokes
    result = []
    for s in strokes:
        noise = _smooth(rng.normal(0, 1, (len(s), 2)), 2.2)
        uneven = 0.4 + 0.6 * np.sin(np.arange(len(s))[:, None] / rng.uniform(18, 50) + rng.uniform(0, 6.28)) ** 2
        result.append(s + noise * 2.7 * amount * uneven)  # smoothing leaves about 1/2.7 of the noise
    return result


def _placed(strokes: Strokes, turn: float, shear: float, wide: float, tall: float) -> Strokes:
    m = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]]) @ np.array([[wide, -shear], [0, tall]])
    return [s @ m.T for s in strokes]


def write(style: dict[str, Any], kind: str, rng: np.random.Generator, imitator: str | None = None) -> tuple[Strokes, dict[str, float]]:
    """One act of signing. ``kind`` is genuine or forged; returns strokes in pixels and the pen settings."""
    if kind == "genuine":
        k = style["steady"]
        s = _field(template(style), 0.75 * k, (16, 70), rng)
        s = _tremor(_along(s, 0.13 * k, (9, 26), rng), style["shaky"], rng)
        s = _placed(s, rng.normal(0, 0.02), rng.normal(0, 0.035 * k), rng.normal(1, 0.035 * k), rng.normal(1, 0.035 * k))
        pen = {"contrast": style["contrast"] * rng.uniform(0.85, 1.15), "pen": style["pen"] * rng.uniform(0.88, 1.12),
               "lifts": int(rng.random() < style["skips"]), "taper": rng.uniform(0.6, 1.0)}
    else:
        # Skill 1 is a practised imitation, 0 a rough one. Only some imitators tremble, so shaking alone is no proof.
        skill = rng.uniform(0, 1)
        s = _field(template(style, imitator, 0.55 - 0.33 * skill), 1.5 - 0.6 * skill, (11, 60), rng)
        s = _along(s, 0.2, (8, 24), rng)
        s = _tremor(s, style["shaky"] * 0.5 + (rng.uniform(0.05, 0.22) if rng.random() < 0.45 else 0), rng)
        off = 0.09 - 0.04 * skill
        s = _placed(s, rng.normal(0, 0.03), rng.normal(0, off + 0.03), rng.normal(1, off), rng.normal(1, off))
        pen = {"contrast": style["contrast"] * rng.uniform(0.35, 1.1), "pen": style["pen"] * rng.uniform(0.85, 1.25),
               "lifts": int(rng.choice([0, 0, 1, 2])), "taper": rng.uniform(0.4, 1.0)}
    base = np.concatenate(template(style))
    scale = min(style["width"] / np.ptp(base[:, 0]), 165 / np.ptp(base[:, 1])) * rng.normal(1, 0.04)
    return [p * scale for p in s], pen


def ink_mask(strokes: Strokes, pen: dict[str, float], rng: np.random.Generator, zoom: int = 3) -> Image.Image:
    """The ink as a grey picture, cropped to the signature."""
    everything = np.concatenate(strokes)
    low, margin = everything.min(axis=0), 6
    size = np.ceil((np.ptp(everything, axis=0) + 2 * margin) * zoom).astype(int)
    picture = Image.new("L", tuple(size.tolist()), 0)
    draw = ImageDraw.Draw(picture)
    for stroke in strokes:
        pts = (stroke - low + margin) * zoom
        n = len(pts)
        gaps = {int(rng.integers(n // 5, max(n // 5 + 1, n * 4 // 5))) for _ in range(int(pen["lifts"]))} if n > 60 else set()
        step = np.gradient(pts, axis=0)
        down = step[:, 1] / (np.hypot(*step.T) + 1e-6)  # pressing harder on the way down
        wave = np.sin(np.arange(n) / rng.uniform(16, 40) + rng.uniform(0, 6.28))
        width = pen["pen"] * (1 + pen["contrast"] * (0.7 * down + 0.3 * wave))
        ends = np.minimum(np.arange(n), np.arange(n)[::-1]) / max(1, min(14, n / 4))
        width = _smooth(np.stack([width * (1 - pen["taper"] * 0.5 * np.clip(1 - ends, 0, 1))] * 2, axis=1), 2)[:, 0] * zoom
        for i in range(n - 1):
            if any(abs(i - g) < 2 for g in gaps):
                continue
            (x, y), r = pts[i], max(0.6 * zoom, width[i]) / 2
            draw.line((x, y, *pts[i + 1]), fill=255, width=max(1, round(2 * r)))
            draw.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return picture.resize((max(1, picture.width // zoom), max(1, picture.height // zoom)), Image.Resampling.LANCZOS)


def ink_layer(mask: Image.Image, rng: np.random.Generator) -> Image.Image:
    """Colours the ink. Uses the same choices for genuine and forged, so colour gives nothing away."""
    grain = Image.fromarray(rng.integers(190, 256, (mask.height // 5 + 2, mask.width // 5 + 2), dtype=np.uint8)).resize(mask.size, effects.RESAMPLE)
    alpha = np.asarray(mask, float) * np.asarray(grain, float) / 255 * rng.uniform(0.82, 1)
    layer = Image.new("RGBA", mask.size, (*INKS[rng.integers(len(INKS))], 0))
    layer.putalpha(Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8)))
    return layer


def _fit(layer: Image.Image, width: float, height: float) -> Image.Image:
    scale = min(1.0, width / layer.width, height / layer.height)
    return layer if scale == 1 else layer.resize((round(layer.width * scale), round(layer.height * scale)), Image.Resampling.LANCZOS)


def card(layer: Image.Image, rng: np.random.Generator) -> Image.Image:
    """A signature on white paper as scanned, with the label strip below it."""
    layer = _fit(layer, WIDTH - 24, HEIGHT - 16)
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    shade = rng.uniform(236, 251) + rng.uniform(-6, 6) * x / WIDTH + rng.uniform(-6, 6) * y / HEIGHT
    tint = np.array([0, rng.uniform(-2, 0), rng.uniform(-8, 0)], np.float32)
    paper = Image.fromarray(np.clip(shade[..., None] + tint, 0, 255).astype(np.uint8))
    left = round((WIDTH - layer.width) * rng.uniform(0.2, 0.8))
    top = round((HEIGHT - layer.height) * rng.uniform(0.2, 0.8))
    paper.paste(layer, (left, top), layer)
    paper = paper.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 0.7)))
    noisy = np.asarray(paper, np.float32) + rng.normal(0, 1.6, (HEIGHT, WIDTH, 1))
    result = Image.new("RGB", (WIDTH, HEIGHT + STRIP), "#c62828")
    result.paste(Image.fromarray(np.clip(noisy, 0, 255).astype(np.uint8)), (0, 0))
    ImageDraw.Draw(result).text((WIDTH / 2, HEIGHT + STRIP / 2), LABEL, font=font("sans", 18, True), fill="white", anchor="mm")
    return result


def declaration(a: dict[str, Any], layer: Image.Image | None, layout: int, signed_on: date, rng: np.random.Generator) -> Page:
    """A page the student signs. It is the platform's own form, not a government one."""
    p, address = Page(*templates.A4, "#fffefb"), a["address"]
    p.text(620, 110, "SCHOLARSHIP APPLICATION", 30, bold=True, align="center")
    p.text(620, 160, "Declaration by the student", 40, "serif", bold=True, align="center")
    p.text(620, 224, "Form of an academic project. Not a government form.", 20, align="center", fill="#555")
    p.draw.line((110, 268, 1130, 268), fill="#333", width=2)
    rows = [("Student name", a["full_name"], "student_name"), ("Father's name", a["father_name"], "father_name"),
            ("Application number", a["applicant_id"], "application_number"),
            ("Village and district", f"{address['village']}, {address['district']}", None)]
    for i, (label, value, field) in enumerate(rows):
        p.text(120, 310 + i * 58, label, 25)
        p.text(470, 310 + i * 58, value, 25, bold=True, field=field)
    y = p.paragraph(120, 590, 1000, [
        "I declare that the details in my scholarship application and the documents I uploaded are true and complete to the best of my "
        "knowledge. I understand that an officer will check them, and that I may be asked for the original documents."], 25, "serif", 1.8)
    y = p.paragraph(120, y + 30, 1000, ["I will tell the scholarship office if any of these details change."], 25, "serif", 1.8)
    p.text(120, y + 50, "Date", 25)
    p.text(200, y + 50, signed_on.strftime("%d-%m-%Y"), 25, bold=True, field="signed_on")
    p.watermark(p.height - 56, size=30)
    # The space for the signature is cleared after the marks, so no red mark touches the ink.
    left, top, right, bottom = ((640, 1080, 1130, 1280), (120, 1120, 610, 1320), (375, 1180, 865, 1380))[layout]
    p.draw.rectangle((left, top, right, bottom), fill="#fffefb", outline=None if layout == 2 else "#555", width=2)
    if layout == 2:
        p.draw.line((left, bottom, right, bottom), fill="#555", width=2)
    p.text((left + right) / 2, bottom + 12, "Signature of the student", 22, align="center")
    p.fields["signature_area"] = [{"text": "", "box": (left, top, right, bottom)}]
    if layer is not None:
        layer = _fit(layer, right - left - 40, bottom - top - 24)
        x = left + 12 + round((right - left - 24 - layer.width) * rng.uniform(0.15, 0.85))
        y = top + 8 + round((bottom - top - 16 - layer.height) * rng.uniform(0.2, 0.8))
        p.image.paste(layer, (x, y), layer)
        ink = layer.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        p.fields["signature"] = [{"text": "", "box": (x + ink[0], y + ink[1], x + ink[2], y + ink[3])}]
    return p


def build_tests(config: dict[str, Any], applicants: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The fixed list of questions: is this signature by the applicant it claims to be from?"""
    counts, tests = config["signatures"]["per_applicant"], []
    for a in applicants:
        who = a["applicant_id"]
        questions = [(kind, who, i) for kind in ("genuine", "forged", "copied") for i in range(1, counts[kind] + 1)]
        others = [b["applicant_id"] for b in applicants if b["split"] == a["split"] and b is not a]
        rng = random.Random(f"{config['seed']}:other:{who}")
        chosen = rng.sample(others, min(len(others), counts["genuine"]))
        questions += [("other_person", other, i) for i, other in enumerate(chosen, start=1)]
        for kind, signer, i in questions:
            name = "genuine" if kind == "other_person" else kind
            tests.append({"split": a["split"], "applicant_id": who, "test_file": f"signatures/{signer}/{name}_{i:02d}.jpg",
                          "test_type": kind, "should_match": {"genuine": "yes", "copied": "flag_as_copy"}.get(kind, "no")})
    return [{"test_id": f"T{i:04d}", **t} for i, t in enumerate(tests, start=1)]


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def generate(out: Path, config: dict[str, Any], limit: int | None = None, log: Any = lambda _: None) -> dict[str, Any]:
    from generate import MIME, _save, _write_json

    applicants, seed, settings = people.build_applicants(config), config["seed"], config["signatures"]
    used, counts, truth = applicants[:limit], settings["per_applicant"], out / "ground_truth"
    reference_date = date.fromisoformat(config["reference_date"])
    truth.mkdir(parents=True, exist_ok=True)
    styles = {a["applicant_id"]: style_of(a, seed) for a in applicants}
    files: list[dict[str, Any]] = []
    masks: dict[tuple[str, int], Image.Image] = {}
    for i, a in enumerate(used, start=1):
        who = a["applicant_id"]
        folder = out / "signatures" / who
        folder.mkdir(parents=True, exist_ok=True)
        for kind in ("reference", "genuine", "forged", "copied"):
            for n in range(1, counts[kind] + 1):
                rng = generator(seed, "signature", who, kind, n)
                if kind == "copied":
                    mask = masks[who, 1 + int(rng.integers(counts["reference"]))]
                else:
                    strokes, pen = write(styles[who], "forged" if kind == "forged" else "genuine", rng, f"{who}:imitator:{n}")
                    mask = ink_mask(strokes, pen, rng)
                    if kind == "reference":
                        masks[who, n] = mask
                path = folder / f"{kind}_{n:02d}.jpg"
                card(ink_layer(mask, rng), rng).save(path, "JPEG", quality=90, dpi=(150, 150))
                files.append({"file": path.relative_to(out).as_posix(), "applicant_id": who, "split": a["split"], "kind": kind,
                              "signed_by": "imitator" if kind == "forged" else who, "bytes": path.stat().st_size,
                              "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        if i % 20 == 0:
            log(f"signatures of {i} applicants done")

    total = len(applicants)
    kinds = people.deck(config["formats"], total, random.Random(f"{seed}:declaration:formats"))
    looks = people.deck(settings["declaration_effects"], total, random.Random(f"{seed}:declaration:effects"))
    outcome = {}
    for name, mix in settings["declarations"].items():
        members = [a["applicant_id"] for a in applicants if a["split"] == name]
        outcome.update(zip(members, people.deck(mix, len(members), random.Random(f"{seed}:declaration:{name}")), strict=True))
    pages: list[dict[str, Any]] = []
    (out / "signed_declarations").mkdir(parents=True, exist_ok=True)
    for i, a in enumerate(used):
        who, rng = a["applicant_id"], generator(seed, "declaration", a["applicant_id"])
        result, signer, layer = outcome[who], who, None
        if result == "other_person":
            same = [b["applicant_id"] for b in applicants if b["split"] == a["split"] and b is not a]
            signer = same[rng.integers(len(same))]
        if result == "copied":
            layer = ink_layer(masks[who, 1 + int(rng.integers(counts["reference"]))], rng)
        elif result != "unsigned":
            strokes, pen = write(styles[signer], "forged" if result == "forged" else "genuine", rng, f"{who}:imitator:page")
            layer = ink_layer(ink_mask(strokes, pen, rng), rng)
        signed_on = reference_date - timedelta(days=int(rng.integers(1, 40)))
        page = declaration(a, layer, int(rng.integers(3)), signed_on, rng)
        image, transform, steps = effects.apply(page.image, looks[i], rng)
        path = out / "signed_declarations" / f"declaration_{i + 1:03d}.{kinds[i]}"
        _save(image, path, reference_date)
        places = {name: effects.move(transform, items[0]["box"]) for name, items in page.fields.items()}
        pages.append({
            "file": path.relative_to(out).as_posix(), "applicant_id": who, "split": a["split"], "signature": result,
            "should_match": {"genuine": "yes", "copied": "flag_as_copy", "unsigned": "no_signature"}.get(result, "no"),
            "signed_by": {"forged": "imitator", "unsigned": None}.get(result, signer), "format": kinds[i], "mime_type": MIME[kinds[i]],
            "effect": looks[i], "effect_steps": steps, "width": image.width, "height": image.height, "corners": places,
            "values": {"student_name": a["full_name"], "father_name": a["father_name"], "application_number": who,
                       "signed_on": signed_on.isoformat()},
            "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "synthetic": True,
        })

    tests = build_tests(config, applicants)
    pairs = [{"split": t["split"], "file_1": f"signatures/{t['applicant_id']}/reference_{n:02d}.jpg", "file_2": t["test_file"],
              "test_type": t["test_type"], "same_person": int(t["should_match"] == "yes")}
             for t in tests if t["test_type"] != "copied" for n in range(1, counts["reference"] + 1)]
    _write_csv(truth / "signatures.csv", files)
    _write_csv(truth / "signature_tests.csv", tests)
    _write_csv(truth / "signature_pairs.csv", [{"pair_id": f"P{i:05d}", **p} for i, p in enumerate(pairs, start=1)])
    _write_json(truth / "signed_declarations.json", pages)

    def box(page: dict[str, Any], name: str) -> str:
        corners = np.array(page["corners"][name]) if name in page["corners"] else None
        return "" if corners is None else " ".join(str(round(v)) for v in (*corners.min(axis=0), *corners.max(axis=0)))

    _write_csv(truth / "signed_declarations.csv", [
        {**{key: p[key] for key in ("file", "applicant_id", "split", "signature", "should_match", "effect", "format")},
         "signature_box": box(p, "signature"), "signature_area_box": box(p, "signature_area")} for p in pages])

    def tally(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
        return dict(sorted({v: sum(r[key] == v for r in rows) for v in {r[key] for r in rows}}.items()))

    summary = {
        "version": settings["version"], "seed": seed, "notice": "Every signature is invented and drawn by a program. None belongs to a real person.",
        "signature_images": len(files), "images_by_kind": tally(files, "kind"), "signed_declarations": len(pages),
        "declarations_by_signature": tally(pages, "signature"), "declarations_by_effect": tally(pages, "effect"),
        "tests": len(tests), "tests_by_type": tally(tests, "test_type"), "tests_by_split": tally(tests, "split"),
        "pairs": len(pairs), "pairs_by_split": tally(pairs, "split"), "signature_rows": HEIGHT, "label_rows": STRIP,
    }
    _write_json(truth / "signatures_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=people.DEFAULT_OUTPUT)
    parser.add_argument("--replace", action="store_true", help="delete the signature folders of an earlier run first")
    args = parser.parse_args()
    existing = [args.out / name for name in FOLDERS if (args.out / name).exists()]
    if existing and not args.replace:
        parser.error(f"{args.out} already holds signatures. Choose another folder or add --replace.")
    for folder in existing:
        shutil.rmtree(folder)
    config = people.load_config()
    generate(args.out, config, log=print)
    import validate

    problems = validate.check_signatures(args.out, config)
    print("\n".join(f"PROBLEM {p}" for p in problems) or "All signature checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
