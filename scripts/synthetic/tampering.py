"""Creates edited ("tampered") copies of the synthetic documents, each with an untouched twin.

    python scripts/synthetic/tampering.py --out 05_Test_Data/synthetic_documents

A twin has the same page, scan noise, compression and final saving. The edit is the only difference, so a method
cannot tell the two apart by file size, format or quality.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import random
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "backend")]

import effects  # noqa: E402
import people  # noqa: E402
import templates  # noqa: E402
from page import Page, font  # noqa: E402

FOLDER = "tampering"
TRUTH_FILES = ("tampering.csv", "tampering.json", "tampering_summary.json")
MARKS = [f"subject_{i}_marks" for i in range(1, 7)]
CHANGE = {
    "aadhaar": ["date_of_birth", "student_name", "father_name"], "income": ["annual_income", "annual_income", "student_name", "issue_date"],
    "caste": ["student_name", "date_of_birth", "issue_date"], "marksheet": [*MARKS, "percentage", "percentage", "student_name"],
}
DIGITS = {
    "aadhaar": ["date_of_birth", "address"], "income": ["annual_income", "annual_income", "issue_date"], "caste": ["date_of_birth", "issue_date"],
    "marksheet": [*MARKS, "percentage"],
}
HIDE = {
    "aadhaar": ["date_of_birth", "gender", "identity_number", "father_name"], "income": ["issue_date", "certificate_number", "serial_number"],
    "caste": ["issue_date", "certificate_number", "serial_number", "community"], "marksheet": ["result", "percentage", "year", "roll_number", *MARKS],
}
PASTE = {
    "aadhaar": ["student_name", "date_of_birth", "father_name"], "income": ["annual_income", "student_name", "certificate_number"],
    "caste": ["student_name", "date_of_birth", "certificate_number"], "marksheet": ["percentage", "student_name", "roll_number"],
}
Area = tuple[int, int, int, int]


def _jpeg(image: Image.Image, quality: int) -> Image.Image:
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality)
    return Image.open(io.BytesIO(buffer.getvalue())).convert("RGB")


class Scan:
    """One applicant's page as it was first scanned and saved, with and without the synthetic marks."""

    def __init__(self, a: dict[str, Any], doc_type: str, style: str, seed: str) -> None:
        self.page: Page = templates.RENDERERS[doc_type](a, random.Random(seed), style)
        rng = np.random.default_rng(int.from_bytes(hashlib.sha256(f"scan:{seed}".encode()).digest()[:8], "big"))
        noise = rng.normal(0, 1.4, (self.page.height, self.page.width, 1)).astype(np.float32)
        self.soft, self.quality = float(rng.uniform(0.3, 0.6)), int(rng.integers(72, 87))

        def scan(image: Image.Image) -> Image.Image:
            data = np.asarray(image.filter(ImageFilter.GaussianBlur(self.soft)), np.float32) + noise
            return _jpeg(Image.fromarray(np.clip(data, 0, 255).astype(np.uint8)), self.quality)

        assert self.page.unmarked is not None
        assert self.page.marks is not None
        self.marked, self.plain = scan(self.page.image), scan(self.page.unmarked)
        alpha = self.page.marks.getchannel("A").filter(ImageFilter.GaussianBlur(self.soft))
        self.marks = Image.new("RGBA", alpha.size, (200, 20, 20, 0))
        self.marks.putalpha(alpha)

    def with_edit(self, edited: Image.Image, area: Area) -> Image.Image:
        """The saved page with one area replaced. The marks run on over the edit, so they give nothing away."""
        layer = self.marks.crop(area)
        patch = edited.crop(area)
        patch.paste(layer, (0, 0), layer)
        result = self.marked.copy()
        result.paste(patch, area[:2])
        return result


def _area(box: tuple[float, ...], pad: int, page: Page) -> Area:
    return max(0, int(box[0]) - pad), max(0, int(box[1]) - pad), min(page.width, int(box[2]) + pad), min(page.height, int(box[3]) + pad)


def _meets(a: tuple[float, ...], b: tuple[float, ...]) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _text_places(page: Page, fields: list[str], rng: random.Random) -> list[tuple[str, dict[str, Any]]]:
    names = sorted(dict.fromkeys(fields), key=lambda _: rng.random())
    names.sort(key=lambda n: -fields.count(n) * rng.random())
    return [(n, p) for n in names for p in page.fields.get(n, []) if p["text"].isascii() and p["text"].strip()]


def _cover(scan: Scan, image: Image.Image, area: Area, rng: random.Random) -> str:
    """Hides an area: with paper copied from a free place nearby, or with one flat colour."""
    left, top, right, bottom = area
    height = bottom - top
    for shift in sorted(range(-3 * height, 3 * height, 4), key=abs):
        source = (left, top + shift, right, bottom + shift)
        inside = source[1] >= 0 and source[3] <= image.height and not _meets(source, area)
        free = inside and not any(_meets(source, t["box"]) for t in scan.page.texts)
        if free and rng.random() < 0.8 and np.asarray(image.convert("L").crop(source), float).std() < 9:
            image.paste(image.crop(source), (left, top))
            return "background_copied"
    data = np.asarray(image.crop(area))
    edge = np.concatenate([data[0], data[-1], data[:, 0], data[:, -1]])
    image.paste(tuple(int(v) for v in np.median(edge, axis=0)), area)
    return "flat_colour"


def _valid(field: str, old: str, new: str) -> bool:
    """Whether an edited value could still be believed."""
    if old == new:
        return False
    if "date" in field:
        for form in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
            try:
                year = datetime.strptime(new.strip(), form).year  # noqa: DTZ007
                return 2019 <= year <= 2026 if field == "issue_date" else 1990 <= year <= 2021
            except ValueError:
                continue
        return False
    if field in ("annual_income", "percentage", *MARKS):
        numbers = [re.search(r"\d+(\.\d+)?", t.replace(",", "")) for t in (old, new)]
        if not all(numbers):
            return False
        before, after = (float(n.group()) for n in numbers if n)
        if new[re.search(r"\d", new).start()] == "0":
            return False
        return after < before if field == "annual_income" else before < after <= 99
    return True


def _new_text(field: str, old: str, rng: random.Random) -> str | None:
    if field.endswith("_name"):
        parts = old.split()
        if len(parts) < 2 or field == "student_name" and "." in old:
            return None
        options = [n for n, _ in people.MALE + people.FEMALE if n.lower() != parts[-1].lower() and abs(len(n) - len(parts[-1])) <= 1]
        given = rng.choice(options)
        return " ".join([*parts[:-1], given.upper() if old.isupper() else given])
    options = [old[:i] + d + old[i + 1:] for i, c in enumerate(old) if c.isdigit() for d in "0123456789"]
    options = [t for t in options if _valid(field, old, t)]
    return rng.choice(options) if options else None


def _change_text(scan: Scan, doc_type: str, rng: random.Random, _: Any) -> dict[str, Any] | None:
    for field, place in _text_places(scan.page, CHANGE[doc_type], rng):
        new = _new_text(field, place["text"], rng)
        if new is None:
            continue
        face, image, area = place["face"], scan.plain.copy(), _area(place["box"], 2, scan.page)
        hidden = _cover(scan, image, area, rng)
        # The editor often lacks the exact font, or gets the size, darkness or height slightly wrong.
        same_font = rng.random() < 0.5 or face["family"] == "blackletter"
        family = face["family"] if same_font else rng.choice([f for f in ("sans", "serif", "verdana", "calibri") if f != face["family"]])
        size = face["size"] + rng.choice([-1, 0, 0, 1])
        while size > 8 and font(family, size, face["bold"]).getlength(new) > area[2] - area[0] - 2:
            size -= 1
        layer = Image.new("L", image.size, 0)
        draw, x, y = ImageDraw.Draw(layer), face["x"], face["baseline"] + rng.choice([-1, 0, 0, 1])
        draw.text((x, y), new, font=font(family, size, face["bold"]), fill=rng.randint(215, 255), anchor="ls")
        if face["underline"]:
            draw.line((area[0] + 2, face["baseline"] + 3, area[2] - 2, face["baseline"] + 3), fill=255, width=2)
        image.paste(Image.new("RGB", image.size, face["fill"]), (0, 0), layer.filter(ImageFilter.GaussianBlur(rng.uniform(0, 0.5))))
        return {"image": image, "area": area, "method": f"retyped_{'same' if same_font else 'other'}_font", "cover": hidden, "field": field,
                "original_text": place["text"], "shown_text": new, "source_area": None}
    return None


def _digit_box(place: dict[str, Any], index: int) -> Area:
    f = place["face"]
    face = font(f["family"], f["size"], f["bold"])
    left = f["x"] + face.getlength(place["text"][:index])
    return (round(left), round(f["baseline"] - f["size"] * 0.82), round(left + face.getlength(place["text"][index])), round(f["baseline"] + 2))


def _copy_move(scan: Scan, doc_type: str, rng: random.Random, _: Any) -> dict[str, Any] | None:
    page, image = scan.page, scan.plain.copy()
    if rng.random() < 0.35:
        # A seal or signature copied to a second place on the same page.
        for kind in rng.sample(["seal", "signature"], 2):
            for box in page.regions.get(kind, []):
                source = _area(box, 0, page)
                w, h = source[2] - source[0], source[3] - source[1]
                taken = [t["box"] for t in page.texts] + [b for boxes in page.regions.values() for b in boxes]
                for _try in range(300):
                    x, y = rng.randint(60, page.width - w - 60), rng.randint(round(page.height * 0.4), page.height - h - 90)
                    target = (x, y, x + w, y + h)
                    if not any(_meets(target, b) for b in taken) and np.asarray(image.convert("L").crop(target), float).std() < 9:
                        image.paste(image.crop(source), (x, y))
                        return {"image": image, "area": target, "method": f"{kind}_copied", "cover": None, "field": None,
                                "original_text": None, "shown_text": None, "source_area": source}
    everything = [p for places in page.fields.values() for p in places if p["text"].isascii()]
    for field, place in _text_places(page, DIGITS[doc_type], rng):
        look = tuple(place["face"][k] for k in ("family", "size", "bold", "underline", "fill"))
        found = []
        for other in everything:
            if tuple(other["face"][k] for k in ("family", "size", "bold", "underline", "fill")) != look:
                continue
            for i, digit in enumerate(other["text"]):
                if digit.isdigit():
                    found += [(j, other, i, place["text"][:j] + digit + place["text"][j + 1:]) for j, c in enumerate(place["text"]) if c.isdigit()]
        found = [f for f in found if _valid(field, place["text"], f[3])]
        if found:
            index, other, i, text = rng.choice(found)
            target, source = _digit_box(place, index), _digit_box(other, i)
            piece = image.crop(source).crop((0, 0, target[2] - target[0], target[3] - target[1]))
            image.paste(piece, target[:2])
            return {"image": image, "area": target, "method": "digit_copied", "cover": None, "field": field,
                    "original_text": place["text"], "shown_text": text, "source_area": source}
    return None


def _paste_from_other(scan: Scan, doc_type: str, rng: random.Random, donors: Any) -> dict[str, Any] | None:
    page, image = scan.page, scan.plain.copy()
    kinds = rng.sample(["photo", "signature"], 2) if rng.random() < 0.62 else []
    for who, donor in donors:
        for kind in kinds:
            if page.regions.get(kind) and donor.page.regions.get(kind):
                target = _area(rng.choice(page.regions[kind]), 0, page)
                piece = donor.plain.crop(_area(donor.page.regions[kind][0], 0, donor.page))
                image.paste(piece.resize((target[2] - target[0], target[3] - target[1]), Image.Resampling.LANCZOS), target[:2])
                return {"image": image, "area": target, "method": f"{kind}_pasted", "cover": None, "field": None, "original_text": None,
                        "shown_text": None, "source_area": None, "pasted_from": who}
        for field, place in _text_places(page, PASTE[doc_type], rng):
            options = [p for p in donor.page.fields.get(field, []) if p["text"].isascii() and p["text"] != place["text"]
                       and p["face"]["family"] == place["face"]["family"]]
            if options:
                area, source = _area(place["box"], 2, page), _area(options[0]["box"], 0, donor.page)
                hidden, piece = _cover(scan, image, area, rng), donor.plain.crop(source)
                scale = min(1.0, (area[2] - area[0] - 2) / piece.width, (area[3] - area[1] - 2) / piece.height)
                piece = piece.resize((round(piece.width * scale), round(piece.height * scale)), Image.Resampling.LANCZOS) if scale < 1 else piece
                image.paste(piece, (area[0] + 2, area[1] + 2))
                return {"image": image, "area": area, "method": "text_pasted", "cover": hidden, "field": field, "original_text": place["text"],
                        "shown_text": options[0]["text"], "source_area": None, "pasted_from": who}
    return None


def _erase(scan: Scan, doc_type: str, rng: random.Random, _: Any) -> dict[str, Any] | None:
    for field, place in _text_places(scan.page, HIDE[doc_type], rng):
        image, area = scan.plain.copy(), _area(place["box"], 3, scan.page)
        if rng.random() < 0.35:
            image.paste(image.crop(area).filter(ImageFilter.GaussianBlur(rng.uniform(5, 9))), area[:2])
            method, hidden = "blurred", None
        else:
            method, hidden = "covered", _cover(scan, image, area, rng)
        return {"image": image, "area": area, "method": method, "cover": hidden, "field": field, "original_text": place["text"],
                "shown_text": "", "source_area": None}
    return None


EDITS = {"changed_text": _change_text, "copy_move": _copy_move, "pasted_from_other": _paste_from_other, "erased": _erase}


def finish(image: Image.Image, kind: str, seed: str, first_quality: int) -> tuple[bytes, np.ndarray, Image.Image, int]:
    """The last saving before upload. The same seed gives a file and its twin the same treatment."""
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(f"finish:{seed}".encode()).digest()[:8], "big"))
    transform, quality = np.eye(3), int(rng.integers(90, 96))
    if kind == "lower_quality":
        quality = first_quality - int(rng.integers(3, 13))
    elif kind == "messaging_app":
        scale = float(rng.uniform(0.6, 0.78))
        size = round(image.width * scale), round(image.height * scale)
        transform = np.diag([size[0] / image.width, size[1] / image.height, 1])
        image, quality = image.resize(size, Image.Resampling.LANCZOS), int(rng.integers(68, 81))
    elif kind == "zerox":
        image, transform, _ = effects.apply(image, "zerox", rng)
        quality = int(rng.integers(78, 90))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality, dpi=(150, 150))
    return buffer.getvalue(), transform, image, quality


def plan(config: dict[str, Any], applicants: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Two documents of every applicant, with the kind of edit and of final saving."""
    seed, jobs = config["seed"], []
    for split, types in config["tampering"]["types"].items():
        members, rng = [a for a in applicants if a["split"] == split], random.Random(f"{seed}:tampering:{split}")
        rng.shuffle(members)
        total = 2 * len(members)
        edits = people.deck(types, total, rng)
        shares = config["tampering"]["finishes"]
        looks = {k: round(v * total) for k, v in shares.items()}
        looks[next(iter(looks))] += total - sum(looks.values())
        finishes = people.deck(looks, total, rng)
        for i, a in enumerate(members):
            for j, doc_type in enumerate((("aadhaar", "income"), ("caste", "marksheet"))[i % 2]):
                jobs.append({"applicant": a, "document_type": doc_type, "type": edits[2 * i + j], "finish": finishes[2 * i + j], "split": split})
    return jobs


def generate(out: Path, config: dict[str, Any], limit: int | None = None, log: Any = lambda _: None) -> dict[str, Any]:
    from generate import _aadhaar_layouts, _write_json
    from signatures import _write_csv

    applicants, seed = people.build_applicants(config), config["seed"]
    cards = _aadhaar_layouts(config, applicants, random.Random(f"{seed}:layouts"))
    layouts = {a["applicant_id"]: card for a, card in zip(applicants, cards, strict=True)}
    numbers = {a["applicant_id"]: i for i, a in enumerate(applicants, start=1)}
    jobs = plan(config, applicants)
    # File numbers are shuffled, so neither the name nor the order says which file was edited.
    names = random.Random(f"{seed}:tampering:names").sample(range(1, 2 * len(jobs) + 1), 2 * len(jobs))
    (out / FOLDER).mkdir(parents=True, exist_ok=True)
    (out / "ground_truth").mkdir(exist_ok=True)

    def style(a: dict[str, Any], doc_type: str) -> str:
        if doc_type == "aadhaar":
            return layouts[a["applicant_id"]]
        return a["marksheet" if doc_type == "marksheet" else f"{doc_type}_certificate"]["style"]

    def scan(a: dict[str, Any], doc_type: str) -> Scan:
        return Scan(a, doc_type, style(a, doc_type), f"{seed}:{doc_type}_{numbers[a['applicant_id']]:03d}")

    def donors(job: dict[str, Any], rng: random.Random) -> Any:
        a, doc_type = job["applicant"], job["document_type"]
        others = [b for b in applicants if b["split"] == a["split"] and b is not a]
        rng.shuffle(others)
        others.sort(key=lambda b: style(b, doc_type) != style(a, doc_type))
        return ((b["applicant_id"], scan(b, doc_type)) for b in others)

    rows: list[dict[str, Any]] = []
    for n, job in enumerate(jobs[:limit]):
        a, doc_type = job["applicant"], job["document_type"]
        key = f"{seed}:tampering:{doc_type}:{a['applicant_id']}"
        base, rng = scan(a, doc_type), random.Random(key)
        edit = EDITS[job["type"]](base, doc_type, rng, donors(job, rng))
        if edit is None:
            raise ValueError(f"No {job['type']} is possible on the {doc_type} of {a['applicant_id']}")
        original = f"{doc_type}_{numbers[a['applicant_id']]:03d}"
        for tampered in (True, False):
            image = base.with_edit(edit["image"], edit["area"]) if tampered else base.marked
            data, transform, final, quality = finish(image, job["finish"], key, base.quality)
            path = out / FOLDER / f"tamper_{names[2 * n + (not tampered)]:03d}.jpg"
            path.write_bytes(data)
            rows.append({
                "file": f"{FOLDER}/{path.name}", "twin": f"{FOLDER}/tamper_{names[2 * n + tampered]:03d}.jpg", "split": job["split"],
                "applicant_id": a["applicant_id"], "document_type": doc_type, "same_page_as": original, "tampered": tampered,
                "type": job["type"] if tampered else "none", "method": edit["method"] if tampered else None,
                "cover": edit["cover"] if tampered else None, "field": edit["field"] if tampered else None,
                "original_text": edit["original_text"] if tampered else None, "shown_text": edit["shown_text"] if tampered else None,
                "pasted_from": edit.get("pasted_from") if tampered else None,
                "corners": effects.move(transform, edit["area"]) if tampered else None,
                "copied_from_corners": effects.move(transform, edit["source_area"]) if tampered and edit["source_area"] else None,
                "finish": job["finish"], "first_jpeg_quality": base.quality, "last_jpeg_quality": quality,
                "width": final.width, "height": final.height, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "synthetic": True,
            })
        if (n + 1) % 40 == 0:
            log(f"{n + 1} of {len(jobs)} documents tampered")
    rows.sort(key=lambda r: r["file"])

    def box(corners: list[list[float]] | None) -> str:
        return "" if corners is None else " ".join(str(round(v)) for v in (*np.min(corners, axis=0), *np.max(corners, axis=0)))

    shown = ("file", "split", "tampered", "type", "method", "field", "original_text", "shown_text")
    _write_csv(out / "ground_truth/tampering.csv", [
        {**{k: r[k] for k in shown}, "tampered": "yes" if r["tampered"] else "no", "area": box(r["corners"]),
         "copied_from_area": box(r["copied_from_corners"]), "document_type": r["document_type"], "applicant_id": r["applicant_id"],
         "finish": r["finish"], "untouched_or_edited_twin": r["twin"]} for r in rows])
    _write_json(out / "ground_truth/tampering.json", rows)
    edited = [r for r in rows if r["tampered"]]

    def tally(key: str) -> dict[str, int]:
        return dict(sorted({v: sum(r[key] == v for r in edited) for v in {r[key] for r in edited}}.items()))

    summary = {
        "version": config["tampering"]["version"], "seed": seed, "files": len(rows), "tampered": len(edited), "untouched": len(rows) - len(edited),
        "tampered_by_type": tally("type"), "tampered_by_method": tally("method"), "tampered_by_document": tally("document_type"),
        "tampered_by_finish": tally("finish"), "tampered_by_split": tally("split"), "total_bytes": sum(r["bytes"] for r in rows),
    }
    _write_json(out / "ground_truth/tampering_summary.json", summary)
    return summary


def main() -> int:
    import name_pairs
    import validate

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=people.DEFAULT_OUTPUT)
    parser.add_argument("--replace", action="store_true", help="delete the tampering folder of an earlier run first")
    args = parser.parse_args()
    if (args.out / FOLDER).exists():
        if not args.replace:
            parser.error(f"{args.out} already holds tampered documents. Choose another folder or add --replace.")
        shutil.rmtree(args.out / FOLDER)
    config = people.load_config()
    generate(args.out, config, log=print)
    name_pairs.generate(args.out, config)
    problems = validate.check_tampering(args.out, config) + validate.check_name_pairs(args.out, config)
    print("\n".join(f"PROBLEM {p}" for p in problems) or "All tampering and name pair checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
