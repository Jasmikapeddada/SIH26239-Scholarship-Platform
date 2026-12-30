"""Checks a generated document set. Exits with 1 if anything is wrong.

    python scripts/synthetic/validate.py 05_Test_Data/synthetic_documents
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "backend")]

from people import DEFAULT_OUTPUT, load_config, verhoeff_valid  # noqa: E402

LONG_NUMBER = re.compile(r"(?<![\w])\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")
MOBILE = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")
PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
MAX_BYTES = 5 * 1024 * 1024


def read_image(path: Path) -> Image.Image:
    data = path.read_bytes()
    if path.suffix == ".pdf":
        from pypdf import PdfReader

        pages = PdfReader(io.BytesIO(data)).pages
        if len(pages) != 1 or len(pages[0].images) != 1:
            raise ValueError("expected one page with one image")
        return pages[0].images[0].image.convert("RGB")
    return Image.open(io.BytesIO(data)).convert("RGB")


def _red_share(image: Image.Image) -> float:
    small = np.asarray(image.resize((300, 300)), dtype=int)
    r, g, b = small[..., 0], small[..., 1], small[..., 2]
    return float(((r > g * 1.35) & (r > b * 1.35)).mean())


def check(out: Path, config: dict[str, Any], *, same_bytes: bool = True) -> list[str]:
    """``same_bytes=False`` skips the checksums, for a copy made by a tool that rewrites images."""
    truth, problems = out / "ground_truth", []
    applicants = {a["applicant_id"]: a for a in json.loads((truth / "applicants.json").read_text(encoding="utf-8"))}
    documents = json.loads((truth / "documents.json").read_text(encoding="utf-8"))
    outcomes = {o["applicant_id"]: o for o in json.loads((truth / "expected_outcomes.json").read_text(encoding="utf-8"))}
    lines = (truth / "annotations.jsonl").read_text(encoding="utf-8").splitlines()
    notes = {n["document_id"]: n for n in map(json.loads, lines)}

    def need(ok: bool, message: str) -> None:
        if not ok:
            problems.append(message)

    total = config["applicants"]
    need(len(applicants) == total and len(outcomes) == total, "wrong number of applicants")
    for doc_type in ("aadhaar", "income", "caste", "marksheet"):
        everything = [d for d in documents if d["document_type"] == doc_type]
        group = [d for d in everything if d["zerox_copy_of"] is None]
        zerox = [d for d in everything if d["zerox_copy_of"] is not None]
        owner = {d["document_id"]: d["applicant_id"] for d in group}
        for kind, wanted in config["zerox_copies"].items():
            need(sum(d["format"] == kind for d in zerox) == wanted, f"{doc_type}: wrong number of {kind} zerox copies")
        need(all(owner.get(d["zerox_copy_of"]) == d["applicant_id"] for d in zerox), f"{doc_type}: a zerox copy has no matching original")
        need(len(group) == total, f"{doc_type}: {len(group)} files instead of {total}")
        need(len({d["applicant_id"] for d in group}) == len(group), f"{doc_type}: an applicant has two files")
        for kind, wanted in config["formats"].items():
            need(sum(d["format"] == kind for d in group) == wanted, f"{doc_type}: wrong number of {kind} files")
        on_disk = {f"{doc_type}/{p.name}" for p in (out / doc_type).iterdir() if p.is_file()}
        need(on_disk == {d["file"] for d in everything}, f"{doc_type}: the folder and the list of files differ")

    members: dict[str, set[str]] = {}
    for name, size in config["splits"].items():
        members[name] = set((out / "splits" / f"{name}_applicants.txt").read_text(encoding="utf-8").split())
        need(len(members[name]) == size, f"split {name} has {len(members[name])} applicants instead of {size}")
    need(sum(map(len, members.values())) == len(set().union(*members.values())) == total, "an applicant is in two splits or in none")

    for a in applicants.values():
        who, o, s = a["applicant_id"], outcomes[a["applicant_id"]], a["scenario"]
        number, income = a["identity_number"], a["income_certificate"]["annual_income"]
        need(number.startswith("0000") and not verhoeff_valid(number), f"{who}: identity number could be real")
        # Every planned problem must be in the data itself, and nobody else may have it.
        need((income > 250000) == (s == "income_above_limit"), f"{who}: income does not fit '{s}'")
        need(o["income_certificate_older_than_one_year"] == (s == "income_expired"), f"{who}: certificate date does not fit '{s}'")
        need((a["marksheet"]["student_name"] != a["full_name"]) == (s in ("name_mismatch", "name_variation")), f"{who}: name does not fit '{s}'")
        need((a["caste_certificate"]["date_of_birth"] != a["date_of_birth"]) == (s == "dob_mismatch"), f"{who}: birth date does not fit '{s}'")
        need((a["caste_certificate"]["category"] != "ST") == (s == "not_scheduled_tribe"), f"{who}: community does not fit '{s}'")
        need(o["marks_add_up"] == (s != "marks_total_mismatch"), f"{who}: marks do not fit '{s}'")
        need((a["scheme_code"] == "MOTA_NFST_ST" and a["marksheet"]["percentage"] < 55) == (s == "pg_below_55"), f"{who}: PG marks do not fit '{s}'")
        expected = {"income_above_limit": "FAIL", "not_scheduled_tribe": "MANUAL_REVIEW", "pg_below_55": "MANUAL_REVIEW"}.get(s)
        results = set(o["rule_outcomes"].values())
        need(results == {"PASS"} if expected is None else expected in results, f"{who}: rule results {o['rule_outcomes']} do not fit '{s}'")

    for d in documents:
        name, path = d["file"], out / d["file"]
        if not path.is_file():
            continue
        a, note = applicants[d["applicant_id"]], notes[d["document_id"]]
        need(d["split"] == a["split"] and d["applicant_id"] in members[d["split"]], f"{name}: wrong split")
        need(path.stat().st_size < MAX_BYTES, f"{name}: too large to upload")
        if same_bytes:
            need(hashlib.sha256(path.read_bytes()).hexdigest() == d["sha256"], f"{name}: file changed since it was created")
        try:
            image = read_image(path)
        except Exception as exc:  # any decoding error is a finding
            problems.append(f"{name}: cannot be opened ({exc})")
            continue
        need(image.size == (d["width"], d["height"]), f"{name}: size differs from the list")
        if d["effect"] == "zerox":
            small = np.asarray(image.resize((300, 300)), dtype=int)
            need(int(np.ptp(small, axis=2).max()) <= 12, f"{name}: a zerox copy must not have colour")
        elif d["effect"] != "photocopy":
            need(_red_share(image) > 0.01, f"{name}: the red synthetic marking is not visible")
        need(any("SYNTHETIC — NOT VALID" in line["text"] for line in note["lines"]), f"{name}: no synthetic banner")
        for field, item in note["fields"].items():
            for place in item["places"]:
                inside = all(-2 <= x <= image.width + 2 and -2 <= y <= image.height + 2 for x, y in place["corners"])
                need(inside, f"{name}: {field} is outside the picture")
        text = "\n".join(line["text"] for line in note["lines"])
        need(all(m.group().startswith("0000") for m in LONG_NUMBER.finditer(text)), f"{name}: 12-digit number that could be real")
        need(not MOBILE.search(text) and not PAN.search(text), f"{name}: looks like a mobile or PAN number")
    return problems


def check_signatures(out: Path, config: dict[str, Any], *, same_bytes: bool = True) -> list[str]:
    truth, problems, settings = out / "ground_truth", [], config["signatures"]
    applicants = {a["applicant_id"]: a["split"] for a in json.loads((truth / "applicants.json").read_text(encoding="utf-8"))}

    def need(ok: bool, message: str) -> None:
        if not ok:
            problems.append(message)

    def rows(name: str) -> list[dict[str, str]]:
        with (truth / name).open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    files = {r["file"]: r for r in rows("signatures.csv")}
    tests, pairs = rows("signature_tests.csv"), rows("signature_pairs.csv")
    pages = json.loads((truth / "signed_declarations.json").read_text(encoding="utf-8"))
    on_disk = {p.relative_to(out).as_posix() for p in (out / "signatures").rglob("*") if p.is_file()}
    need(on_disk == set(files), "signatures: the folder and the list of files differ")
    on_disk = {p.relative_to(out).as_posix() for p in (out / "signed_declarations").iterdir() if p.is_file()}
    need(on_disk == {p["file"] for p in pages}, "signed_declarations: the folder and the list of files differ")
    for who, split in applicants.items():
        mine = [f for f in files.values() if f["applicant_id"] == who]
        need(all(f["split"] == split for f in mine), f"{who}: a signature is in the wrong split")
        for kind, wanted in settings["per_applicant"].items():
            need(sum(f["kind"] == kind for f in mine) == wanted, f"{who}: wrong number of {kind} signatures")
    for f in files.values():
        path = out / f["file"]
        if not path.is_file():
            continue
        need(not same_bytes or hashlib.sha256(path.read_bytes()).hexdigest() == f["sha256"], f"{f['file']}: file changed since it was created")
        data = np.asarray(read_image(path), dtype=int)
        need(data.shape == (280, 600, 3), f"{f['file']}: wrong picture size")
        # The label must be there, and nothing red may be near the ink, or a model could learn the label.
        red = (data[..., 0] > data[..., 1] + 60) & (data[..., 0] > data[..., 2] + 60)
        need(bool(red[244:].mean() > 0.5) and not red[:236].any(), f"{f['file']}: the synthetic label is missing or touches the signature")
        need(bool((data[:236].min(axis=2) < 150).sum() > 150), f"{f['file']}: no signature visible")

    for t in tests:
        f = files.get(t["test_file"])
        if f is None:
            problems.append(f"{t['test_id']}: file is not in the set")
            continue
        own, kind = f["applicant_id"] == t["applicant_id"], t["test_type"]
        need(t["split"] == f["split"] == applicants[t["applicant_id"]], f"{t['test_id']}: mixes two splits")
        need(own == (kind != "other_person") and f["kind"] == ("genuine" if kind == "other_person" else kind), f"{t['test_id']}: wrong signer")
        answer = {"genuine": "yes", "copied": "flag_as_copy"}.get(kind, "no")
        need(t["should_match"] == answer, f"{t['test_id']}: wrong answer recorded")
    answers = {(t["applicant_id"], t["test_file"]): t["should_match"] for t in tests}
    for p in pairs:
        first, second = files.get(p["file_1"]), files.get(p["file_2"])
        ok = first is not None and second is not None and first["kind"] == "reference" and first["split"] == second["split"] == p["split"]
        need(ok and (p["same_person"] == "1") == (answers.get((first["applicant_id"], p["file_2"])) == "yes"), f"{p['pair_id']}: wrong pair")
    asked = sum(t["test_type"] != "copied" for t in tests)
    need(len(pairs) == asked * settings["per_applicant"]["reference"], "wrong number of pairs")

    for split, mix in settings["declarations"].items():
        for kind, wanted in mix.items():
            need(sum(p["split"] == split and p["signature"] == kind for p in pages) == wanted, f"declarations: wrong number of {kind} in {split}")
    for p in pages:
        path = out / p["file"]
        need(p["split"] == applicants[p["applicant_id"]], f"{p['file']}: wrong split")
        need(("signature" in p["corners"]) == (p["signature"] != "unsigned"), f"{p['file']}: signature position does not fit '{p['signature']}'")
        if not path.is_file():
            continue
        need(path.stat().st_size < MAX_BYTES, f"{p['file']}: too large to upload")
        need(not same_bytes or hashlib.sha256(path.read_bytes()).hexdigest() == p["sha256"], f"{p['file']}: file changed since it was created")
        image = read_image(path)
        need(image.size == (p["width"], p["height"]), f"{p['file']}: size differs from the list")
        for name, corners in p["corners"].items():
            inside = all(-2 <= x <= image.width + 2 and -2 <= y <= image.height + 2 for x, y in corners)
            need(inside, f"{p['file']}: {name} is outside the picture")
        need(p["effect"] == "zerox" or _red_share(image) > 0.01, f"{p['file']}: the red synthetic marking is not visible")
        if "signature" in p["corners"]:
            xs, ys = zip(*p["corners"]["signature"], strict=True)
            crop = np.asarray(image.convert("L").crop((round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys)))), float)
            need(np.percentile(crop, 90) - np.percentile(crop, 1) > 35, f"{p['file']}: no ink where the signature should be")
    return problems


def check_tampering(out: Path, config: dict[str, Any], *, same_bytes: bool = True) -> list[str]:
    truth, problems = out / "ground_truth", []
    splits = {a["applicant_id"]: a["split"] for a in json.loads((truth / "applicants.json").read_text(encoding="utf-8"))}
    rows = json.loads((truth / "tampering.json").read_text(encoding="utf-8"))
    files = {r["file"]: r for r in rows}

    def need(ok: bool, message: str) -> None:
        if not ok:
            problems.append(message)

    need({f"tampering/{p.name}" for p in (out / "tampering").iterdir()} == set(files), "tampering: the folder and the list of files differ")
    for split, types in config["tampering"]["types"].items():
        for kind, wanted in types.items():
            need(sum(r["split"] == split and r["type"] == kind for r in rows) == wanted, f"tampering: wrong number of {kind} in {split}")
    for r in rows:
        name, twin = r["file"], files.get(r["twin"])
        need(r["split"] == splits[r["applicant_id"]], f"{name}: wrong split")
        need((r["type"] != "none") == r["tampered"] == (r["corners"] is not None), f"{name}: the answers disagree with each other")
        need("pasted_from" not in r or r["pasted_from"] is None or splits[r["pasted_from"]] == r["split"], f"{name}: pasted from another split")
        same = ("twin", "applicant_id", "document_type", "finish", "first_jpeg_quality", "last_jpeg_quality", "width", "height")
        if twin is None or twin["twin"] != name or twin["tampered"] == r["tampered"] or any(r[k] != twin[k] for k in same[1:]):
            problems.append(f"{name}: its twin does not fit")
            continue
        path = out / name
        if not path.is_file():
            continue
        need(not same_bytes or hashlib.sha256(path.read_bytes()).hexdigest() == r["sha256"], f"{name}: file changed since it was created")
        need(path.stat().st_size < MAX_BYTES, f"{name}: too large to upload")
        if r["tampered"] and (out / r["twin"]).is_file():
            edited, clean = (np.asarray(read_image(out / f).convert("L"), dtype=int) for f in (name, r["twin"]))
            need(edited.shape == (r["height"], r["width"]), f"{name}: size differs from the list")
            (left, top), (right, bottom) = np.min(r["corners"], axis=0), np.max(r["corners"], axis=0)
            changed = np.abs(edited - clean)
            inside = changed[max(0, int(top)): int(bottom) + 1, max(0, int(left)): int(right) + 1]
            need(inside.size > 0 and inside.max() > 40, f"{name}: nothing was changed in the marked area")
            changed[max(0, int(top) - 18): int(bottom) + 19, max(0, int(left) - 18): int(right) + 19] = 0
            need(changed.max() <= 2, f"{name}: something outside the marked area was changed")
    return problems


def check_name_pairs(out: Path, config: dict[str, Any]) -> list[str]:
    from name_pairs import EXPECTED

    with (out / "ground_truth/name_pairs.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    applicants = {a["applicant_id"]: a for a in json.loads((out / "ground_truth/applicants.json").read_text(encoding="utf-8"))}
    problems = [f"name pairs: wrong number of {kind}" for kind, wanted in config["name_pairs"]["counts"].items()
                if sum(r["difference"] == kind for r in rows) != wanted]
    if len({(r["name_1"], r["name_2"]) for r in rows}) != len(rows):
        problems.append("name pairs: a pair is there twice")
    for r in rows:
        a = applicants[r["applicant_id"]]
        if r["split"] != a["split"] or r["name_1"] != a["full_name"] or r["expected"] != EXPECTED[r["difference"]] or r["name_1"] == r["name_2"]:
            problems.append(f"name pair {r['pair_id']} is wrong")
    return problems


def report(out: Path, *, same_bytes: bool = True) -> int:
    problems = check(out, load_config(), same_bytes=same_bytes)
    if (out / "signatures").is_dir():
        problems += check_signatures(out, load_config(), same_bytes=same_bytes)
    else:
        print("There is no signatures folder, so the signatures were not checked.")
    if (out / "tampering").is_dir():
        problems += check_tampering(out, load_config(), same_bytes=same_bytes)
    else:
        print("There is no tampering folder, so the tampered documents were not checked.")
    if (out / "ground_truth/name_pairs.csv").is_file():
        problems += check_name_pairs(out, load_config())
    for problem in problems:
        print("PROBLEM", problem)
    print(f"{len(problems)} problems found" if problems else "All checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    folder = next((Path(arg) for arg in sys.argv[1:] if not arg.startswith("--")), DEFAULT_OUTPUT)
    raise SystemExit(report(folder, same_bytes="--ignore-checksums" not in sys.argv))
