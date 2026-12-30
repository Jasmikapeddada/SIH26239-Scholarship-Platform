"""Creates the synthetic document set.

    python scripts/synthetic/generate.py --out 05_Test_Data/synthetic_documents

The same config and seed always give the same applicants, documents and answers.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import shutil
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "backend")]

import effects  # noqa: E402
import people  # noqa: E402
import templates  # noqa: E402
from page import Page  # noqa: E402

DOC_TYPES = ("aadhaar", "income", "caste", "marksheet")
MIME = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "pdf": "application/pdf"}
CONFIGS = {"MOTA_PRE_MATRIC_ST": "pre_matric_2025_26.json", "MOTA_POST_MATRIC_ST": "post_matric_2025_26.json", "MOTA_NFST_ST": "nfst_2026_27.json"}
# Checks whose answer is visible on these four documents. The rest of the rules need the application form.
RULES = {"MOTA_PRE_MATRIC_ST": ("PM001", "PM005"), "MOTA_POST_MATRIC_ST": ("PMT001", "PMT005"), "MOTA_NFST_ST": ("NF001", "NF003")}
FINDINGS = {
    "clean": [], "income_above_limit": ["income_above_limit"], "income_at_limit": [], "income_expired": ["income_certificate_expired"],
    "name_mismatch": ["name_mismatch"], "name_variation": ["name_needs_review"], "dob_mismatch": ["date_of_birth_mismatch"],
    "not_scheduled_tribe": ["community_not_scheduled_tribe"], "marks_total_mismatch": ["marks_total_mismatch"],
    "pg_below_55": ["pg_marks_need_officer_review"], "unreadable": ["unreadable_document"],
}


def true_fields(a: dict[str, Any], doc_type: str) -> dict[str, Any]:
    """The correct value of every field that can be printed on this document, dates as YYYY-MM-DD."""
    common = {"student_name": a["full_name"], "father_name": a["father_name"], "identity_number": templates.masked(a["identity_number"])}
    if doc_type == "aadhaar":
        ad = a["address"]
        address = f"{ad['house']}, {ad['village']}, {ad['mandal']} Mandal, {ad['district']}, {a['state']} - {ad['pin']}"
        return {**common, "date_of_birth": a["date_of_birth"], "gender": a["gender"], "address": address}
    if doc_type == "income":
        c = a["income_certificate"]
        return {**common, "parent_name": a["father_name"], "annual_income": c["annual_income"],
                "annual_income_words": templates.words(c["annual_income"]), "certificate_number": c["application_number"],
                "serial_number": c["serial"], "issue_date": c["issue_date"], "issuer": "Revenue Department, Tahsildar office"}
    if doc_type == "caste":
        c = a["caste_certificate"]
        return {**common, "community": c["community"], "category": c["category"], "state": a["state"],
                "date_of_birth": c["date_of_birth"], "date_of_birth_words": c["date_of_birth"],
                "certificate_number": c["application_number"], "serial_number": c["serial"], "issue_date": c["issue_date"],
                "issuer": "Revenue Department, Tahsildar office"}
    m = a["marksheet"]
    return {**common, "student_name": m["student_name"], "mother_name": a["mother_name"], "date_of_birth": a["date_of_birth"],
            "institution": m["institution"], "qualification": m["qualification"], "year": m["year"], "roll_number": m["roll_number"],
            "certificate_number": f"SIM/{m['registration_number'][-5:]}", "result": "PROMOTED" if m["style"] == "school_report_card" else "PASS",
            "maximum_marks": m["maximum_marks"], "marks_obtained": m["marks_obtained"], "percentage": m["percentage"],
            **{f"subject_{i}_marks": s["obtained"] for i, s in enumerate(m["subjects"], start=1)}}


def expected_outcome(a: dict[str, Any], reference: date) -> dict[str, Any]:
    """What a correct system should conclude, with the scheme results taken from the project's own rules engine."""
    from app.engines.rules.engine import evaluate_rule_set

    scheme = a["scheme_code"]
    config = json.loads((HERE.parents[1] / "backend/app/seed/configs" / CONFIGS[scheme]).read_text(encoding="utf-8"))
    rules = [r for r in config["rules"] if r["rule_code"] in RULES[scheme]]
    income, marks = a["income_certificate"], a["marksheet"]
    # The certificate states the income of the whole family, so it is entered under one parent.
    facts = {"profile": {"category": "ST" if a["caste_certificate"]["category"] == "ST" else "OBC", "guardian_status": "both_parents",
                         "father_annual_income": income["annual_income"], "mother_annual_income": 0},
                          "form": {"pg_percentage": marks["percentage"]}}
    result = evaluate_rule_set("eligibility", rules, facts, evaluated_at=reference.isoformat())
    expired = date.fromisoformat(income["issue_date"]) + timedelta(days=365) < reference
    return {
        "applicant_id": a["applicant_id"], "scheme_code": scheme, "scenario": a["scenario"],
        "rule_outcomes": {r["rule_code"]: r["outcome"] for r in result.results},
        "income_certificate_older_than_one_year": expired,
        "name_on_marksheet": {"name_mismatch": "different", "name_variation": "initials"}.get(a["scenario"], "same"),
        "date_of_birth_on_caste_certificate": "different" if a["scenario"] == "dob_mismatch" else "same",
        "marks_add_up": sum(s["obtained"] for s in marks["subjects"]) == marks["marks_obtained"],
        "expected_findings": FINDINGS[a["scenario"]],
        "final_decision_by": "officer",
    }


def _aadhaar_layouts(config: dict[str, Any], applicants: list[dict[str, Any]], rng: random.Random) -> list[str]:
    deck = people.deck(config["aadhaar_layouts"], len(applicants), rng)
    # The back has no name or date of birth, so an applicant whose problem is there needs the front.
    needs_front = {"name_mismatch", "name_variation", "dob_mismatch"}
    for i, a in enumerate(applicants):
        if deck[i] == "card_back" and a["scenario"] in needs_front:
            swap = next(j for j, b in enumerate(applicants) if deck[j] != "card_back" and b["scenario"] == "clean")
            deck[i], deck[swap] = deck[swap], deck[i]
    return deck


def zerox_plan(config: dict[str, Any], applicants: list[dict[str, Any]], doc_type: str) -> dict[int, str]:
    """Which applicants also get a black-and-white copy of this document, and its file format.

    The copies are spread over the splits like the originals. A ruined original is not copied.
    """
    formats, rng = config.get("zerox_copies", {}), random.Random(f"{config['seed']}:zerox:{doc_type}")
    total = sum(formats.values())
    kinds = people.deck(formats, total, rng)
    chosen: list[int] = []
    for name in ("validation", "test", "train"):
        share = total - len(chosen) if name == "train" else round(total * config["splits"][name] / len(applicants))
        chosen += rng.sample([i for i, a in enumerate(applicants) if a["split"] == name and a["scenario"] != "unreadable"], share)
    return dict(zip(sorted(chosen), kinds, strict=True))


def _save(image: Image.Image, path: Path, reference: date) -> None:
    kind = path.suffix[1:]
    if kind == "png":
        image.quantize(128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
    elif kind == "pdf":
        stamp = time.struct_time((*reference.timetuple()[:3], 0, 0, 0, 0, 1, 0))
        image.save(path, "PDF", resolution=150, quality=80, creationDate=stamp, modDate=stamp, producer="SIH26239 synthetic",
                   title="SYNTHETIC - NOT VALID")
    else:
        image.save(path, "JPEG", quality=80, dpi=(150, 150))


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def generate(out: Path, config: dict[str, Any], limit: int | None = None, log: Any = lambda _: None) -> dict[str, Any]:
    applicants = people.build_applicants(config)
    seed, total = config["seed"], len(applicants)
    reference = date.fromisoformat(config["reference_date"])
    plan: dict[str, tuple[list[str], list[str]]] = {}
    for doc_type in DOC_TYPES:
        rng = random.Random(f"{seed}:plan:{doc_type}")
        plan[doc_type] = people.deck(config["formats"], total, rng), people.deck(config["effects"], total, rng)
    layouts = _aadhaar_layouts(config, applicants, random.Random(f"{seed}:layouts"))
    unreadable = [a["applicant_id"] for a in applicants if a["scenario"] == "unreadable"]

    truth = out / "ground_truth"
    for folder in (*(out / d for d in DOC_TYPES), truth, out / "splits"):
        folder.mkdir(parents=True, exist_ok=True)
    copies = {doc_type: zerox_plan(config, applicants, doc_type) for doc_type in DOC_TYPES}
    documents, annotations = [], []

    def add(a: dict[str, Any], doc_type: str, style: str, page: Page, document_id: str, kind: str, effect: str, copy_of: str | None) -> None:
        digest = hashlib.sha256(f"{seed}:{document_id}".encode()).digest()
        image, transform, steps = effects.apply(page.image, effect, np.random.default_rng(int.from_bytes(digest[:8], "big")))
        path = out / doc_type / f"{document_id}.{kind}"
        _save(image, path, reference)
        values = true_fields(a, doc_type)
        fields = {}
        for name in sorted(page.fields):
            places = [{"text": f["text"], "corners": effects.move(transform, f["box"])} for f in page.fields[name]]
            fields[name] = {"value": values[name], "places": places}
        data, readable = path.read_bytes(), effect != "unreadable"
        documents.append({
            "document_id": document_id, "applicant_id": a["applicant_id"], "split": a["split"], "document_type": doc_type,
            "layout": style, "file": f"{doc_type}/{path.name}", "format": kind, "mime_type": MIME[kind], "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "width": image.width, "height": image.height,
            "effect": effect, "effect_steps": steps, "zerox_copy_of": copy_of, "readable": readable, "synthetic": True,
        })
        annotations.append({
            "document_id": document_id, "document_type": doc_type, "readable": readable, "fields": fields,
            "lines": [{"text": t["text"], "corners": effects.move(transform, t["box"])} for t in page.texts],
        })

    for i, a in enumerate(applicants[:limit]):
        for doc_type in DOC_TYPES:
            document_id = f"{doc_type}_{i + 1:03d}"
            key = f"{seed}:{document_id}"
            style = layouts[i] if doc_type == "aadhaar" else a["marksheet" if doc_type == "marksheet" else f"{doc_type}_certificate"]["style"]
            page = templates.RENDERERS[doc_type](a, random.Random(key), style)
            kind, effect = plan[doc_type][0][i], plan[doc_type][1][i]
            # One document of each "unreadable" applicant is ruined, a different type each time.
            ruined = a["scenario"] == "unreadable" and DOC_TYPES[1 + unreadable.index(a["applicant_id"]) % 3] == doc_type
            if ruined:
                effect = "unreadable"
            add(a, doc_type, style, page, document_id, kind, effect, None)
            if i in copies[doc_type]:
                add(a, doc_type, style, page, f"{document_id}_zerox", copies[doc_type][i], "zerox", document_id)
        if (i + 1) % 10 == 0:
            log(f"{i + 1} of {total} applicants done")

    _write_json(truth / "applicants.json", applicants)
    _write_json(truth / "documents.json", documents)
    _write_json(truth / "expected_outcomes.json", [expected_outcome(a, reference) for a in applicants])
    with (truth / "annotations.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for item in annotations:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    by_id = {a["applicant_id"]: a for a in applicants}
    with (truth / "documents.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "file", "document_type", "layout", "format", "effect", "zerox_copy_of", "readable", "applicant_id", "name", "scheme",
            "scenario", "split",
        ])
        for d in documents:
            a = by_id[d["applicant_id"]]
            writer.writerow([
                d["file"], d["document_type"], d["layout"], d["format"], d["effect"], d["zerox_copy_of"] or "", "yes" if d["readable"] else "no",
                d["applicant_id"], a["full_name"], a["scheme_code"], a["scenario"], d["split"],
            ])
    for name in config["splits"]:
        ids = "\n".join(a["applicant_id"] for a in applicants if a["split"] == name)
        (out / "splits" / f"{name}_applicants.txt").write_text(ids + "\n", encoding="utf-8", newline="\n")

    def count(key: str) -> dict[str, dict[str, int]]:
        table: dict[str, dict[str, int]] = {}
        for d in documents:
            row = table.setdefault(d["document_type"], {})
            row[d[key]] = row.get(d[key], 0) + 1
        return {t: dict(sorted(r.items())) for t, r in table.items()}

    summary = {
        "dataset_name": config["dataset_name"], "dataset_version": config["dataset_version"], "seed": seed,
        "reference_date": config["reference_date"], "academic_year": config["academic_year"],
        "notice": "All people and values are fictional. No file is an official document.",
        "applicants": total, "documents": len(documents), "total_bytes": sum(d["bytes"] for d in documents),
        "applicants_per_scenario": config["scenarios"], "applicants_per_scheme": config["schemes"], "applicants_per_split": config["splits"],
        "zerox_copies": sum(d["zerox_copy_of"] is not None for d in documents),
        "formats": count("format"), "effects": count("effect"), "layouts": count("layout"),
    }
    _write_json(truth / "summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=people.DEFAULT_OUTPUT)
    parser.add_argument("--config", type=Path, default=people.CONFIG_PATH)
    parser.add_argument("--replace", action="store_true", help="delete the document folders of an earlier run first")
    args = parser.parse_args()
    import name_pairs
    import signatures
    import tampering

    folders = (*DOC_TYPES, *signatures.FOLDERS, tampering.FOLDER, "ground_truth", "splits")
    existing = [args.out / name for name in folders if (args.out / name).exists()]
    if existing and not args.replace:
        parser.error(f"{args.out} already holds a document set. Choose another folder or add --replace.")
    for folder in existing:
        shutil.rmtree(folder)
    config = people.load_config(args.config)
    generate(args.out, config, log=print)
    signatures.generate(args.out, config, log=print)
    tampering.generate(args.out, config, log=print)
    name_pairs.generate(args.out, config)
    import validate

    return validate.report(args.out)


if __name__ == "__main__":
    raise SystemExit(main())
