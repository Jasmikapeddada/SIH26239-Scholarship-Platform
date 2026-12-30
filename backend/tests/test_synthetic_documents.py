"""The Phase 7 document generator (scripts/synthetic). Skipped where the generator or numpy is not installed."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
SCRIPTS = Path(__file__).resolve().parents[2] / "scripts" / "synthetic"
if not SCRIPTS.is_dir():
    pytest.skip("scripts/synthetic is not in this checkout", allow_module_level=True)
sys.path.insert(0, str(SCRIPTS))

import effects  # noqa: E402
import generate  # noqa: E402
import name_pairs  # noqa: E402
import people  # noqa: E402
import signatures  # noqa: E402
import tampering  # noqa: E402
import templates  # noqa: E402
import validate  # noqa: E402
from page import Page  # noqa: E402
from PIL import Image  # noqa: E402

from app.services.upload_check import check_upload  # noqa: E402

FEW = 4


@pytest.fixture(scope="module")
def config():
    return people.load_config()


@pytest.fixture(scope="module")
def applicants(config):
    return people.build_applicants(config)


@pytest.fixture(scope="module")
def small_set(tmp_path_factory, config):
    out = tmp_path_factory.mktemp("synthetic")
    generate.generate(out, config, limit=FEW)
    return out


def test_applicants_are_the_same_every_time(config, applicants):
    assert people.build_applicants(config) == applicants
    assert people.build_applicants({**config, "seed": 1}) != applicants


def test_counts_and_unique_people(config, applicants):
    assert len(applicants) == 100
    assert len({a["applicant_id"] for a in applicants}) == len({a["full_name"] for a in applicants}) == 100
    for key, wanted in (("scenario", "scenarios"), ("scheme_code", "schemes"), ("split", "splits")):
        found = {name: sum(a[key] == name for a in applicants) for name in config[wanted]}
        assert found == config[wanted]
    assert sum(config["formats"].values()) == sum(config["effects"].values()) == 100


def test_identity_numbers_can_never_be_real(applicants):
    # 236 with check digit 3 is the usual worked example of the Verhoeff scheme.
    assert people.verhoeff_valid("2363")
    assert not people.verhoeff_valid("2364")
    for a in applicants:
        assert len(a["identity_number"]) == 12
        assert a["identity_number"].startswith("0000")
        assert not people.verhoeff_valid(a["identity_number"])


def test_planned_problems_give_the_expected_rule_results(config, applicants):
    from datetime import date

    reference = date.fromisoformat(config["reference_date"])
    results = {a["applicant_id"]: generate.expected_outcome(a, reference) for a in applicants}
    for a in applicants:
        outcome = results[a["applicant_id"]]
        found = set(outcome["rule_outcomes"].values())
        if a["scenario"] == "income_above_limit":
            assert "FAIL" in found
        elif a["scenario"] in ("pg_below_55", "not_scheduled_tribe"):
            # The owner's decision on NF003: below 55 goes to an officer and is never an automatic rejection.
            assert "MANUAL_REVIEW" in found
            assert "FAIL" not in found
        else:
            assert found == {"PASS"}
        assert outcome["final_decision_by"] == "officer"


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(0, "Zero"), (94000, "Ninety Four Thousand"), (199999, "One Lakh Ninety Nine Thousand Nine Hundred Ninety Nine"),
     (250001, "Two Lakh Fifty Thousand One"), (12000000, "One Crore Twenty Lakh")],
)
def test_amount_in_words(amount, expected):
    assert templates.words(amount) == expected


def test_a_field_position_follows_the_page():
    page = Image.new("RGB", (600, 400), "white")
    page.paste((0, 0, 255), (100, 80, 160, 120))
    for effect in ("rotation", "tilt", "combined", "low_resolution"):
        for seed in range(4):
            image, transform, _ = effects.apply(page, effect, np.random.default_rng(seed))
            corners = np.array(effects.move(transform, (100, 80, 160, 120)))
            x, y = corners.mean(axis=0)
            red, _, blue = image.getpixel((round(x), round(y)))
            assert blue > red + 60, (effect, seed)


def test_small_set_is_repeatable_and_can_be_uploaded(small_set, tmp_path, config):
    generate.generate(tmp_path, config, limit=FEW)
    documents = json.loads((small_set / "ground_truth/documents.json").read_text(encoding="utf-8"))
    assert documents == json.loads((tmp_path / "ground_truth/documents.json").read_text(encoding="utf-8"))
    assert sum(d["zerox_copy_of"] is None for d in documents) == FEW * 4
    for d in documents:
        data = (small_set / d["file"]).read_bytes()
        assert data == (tmp_path / d["file"]).read_bytes()
        checked = check_upload(data, d["file"].split("/")[1], ["pdf", "jpg", "jpeg", "png"], 5)
        assert checked.mime_type == d["mime_type"]


def test_zerox_copies_belong_to_an_original_and_keep_its_split(config, applicants):
    for doc_type in generate.DOC_TYPES:
        plan = generate.zerox_plan(config, applicants, doc_type)
        assert plan == generate.zerox_plan(config, applicants, doc_type)
        assert len(plan) == sum(config["zerox_copies"].values()) == 25
        assert {applicants[i]["split"] for i in plan} == {"train", "validation", "test"}
        assert all(applicants[i]["scenario"] != "unreadable" for i in plan)


def test_a_zerox_copy_has_no_colour_but_keeps_the_synthetic_marks():
    page = Page(600, 800, "#fffefb")
    page.watermark(0)
    marks = np.asarray(page.image).astype(int)[60:]
    looks = set()
    for seed in range(16):
        image, _, steps = effects.apply(page.image, "zerox", np.random.default_rng(seed))
        looks.add(steps[1]["look"])
        data = np.asarray(image).astype(int)
        assert np.ptp(data, axis=2).max() == 0
        # The share of the page darker than clean paper must stay close to the share covered by the marks.
        middle = data[60:, 60:-60, 0]
        assert (middle < 236).mean() > 0.5 * (np.ptp(marks, axis=2) > 20).mean(), steps
    assert looks == {"normal", "faded", "dark", "copy_of_a_copy"}


def test_every_page_carries_the_synthetic_banner(small_set):
    for line in (small_set / "ground_truth/annotations.jsonl").read_text(encoding="utf-8").splitlines():
        note = json.loads(line)
        assert any("SYNTHETIC — NOT VALID" in item["text"] for item in note["lines"])
        assert note["fields"]


def test_the_checker_finds_missing_and_changed_files(small_set, config):
    problems = validate.check(small_set, config)
    # Only 4 of the 100 applicants were drawn, so the checker must complain about the counts.
    assert any("files instead of 100" in p for p in problems)
    assert not any("changed since" in p or "cannot be opened" in p for p in problems)
    victim = next((small_set / "income").iterdir())
    original = victim.read_bytes()
    victim.write_bytes(original[: len(original) // 3])
    try:
        assert any(victim.name in p for p in validate.check(small_set, config))
    finally:
        victim.write_bytes(original)


@pytest.fixture(scope="module")
def signature_set(tmp_path_factory, config):
    out = tmp_path_factory.mktemp("signatures")
    signatures.generate(out, config, limit=3)
    return out


def test_signatures_are_repeatable(signature_set, tmp_path, config):
    signatures.generate(tmp_path, config, limit=3)
    made = sorted(p.relative_to(signature_set) for p in signature_set.rglob("*") if p.is_file())
    assert len([p for p in made if p.suffix == ".jpg" and p.parts[0] == "signatures"]) == 3 * 16
    assert all((signature_set / p).read_bytes() == (tmp_path / p).read_bytes() for p in made)


def test_every_applicant_signs_differently(config, applicants):
    styles = [signatures.style_of(a, config["seed"]) for a in applicants]
    assert len({(s["text"], s["slant"], s["stretch"]) for s in styles}) == 100


def test_signature_questions_never_mix_the_splits(config, applicants):
    split = {a["applicant_id"]: a["split"] for a in applicants}
    tests = signatures.build_tests(config, applicants)
    assert len(tests) == 1600
    assert {t["test_type"]: t["should_match"] for t in tests} == {
        "genuine": "yes", "forged": "no", "other_person": "no", "copied": "flag_as_copy",
    }
    for t in tests:
        signer = t["test_file"].split("/")[1]
        assert (signer != t["applicant_id"]) == (t["test_type"] == "other_person")
        assert split[signer] == split[t["applicant_id"]] == t["split"]


def test_the_red_marks_stay_off_the_signature(config, applicants):
    for layout in range(3):
        rng = np.random.default_rng(layout)
        page = signatures.declaration(applicants[0], None, layout, people.date(2026, 12, 1), rng)
        left, top, right, bottom = page.fields["signature_area"][0]["box"]
        inside = np.asarray(page.image).astype(int)[top + 4:bottom - 4, left + 4:right - 4]
        assert np.ptp(inside, axis=2).max() <= 4
        assert np.ptp(np.asarray(page.image).astype(int), axis=2).max() > 100


def test_a_tampered_document_differs_from_its_twin_only_in_the_marked_area(tmp_path, config):
    tampering.generate(tmp_path, config, limit=4)
    rows = json.loads((tmp_path / "ground_truth/tampering.json").read_text(encoding="utf-8"))
    assert len(rows) == 8
    files = {r["file"]: r for r in rows}
    for r in (r for r in rows if r["tampered"]):
        twin = files[r["twin"]]
        assert not twin["tampered"]
        assert all(twin[k] == r[k] for k in ("finish", "last_jpeg_quality", "applicant_id"))
        pictures = [np.asarray(Image.open(tmp_path / f).convert("L")).astype(int) for f in (r["file"], r["twin"])]
        changed = np.abs(pictures[0] - pictures[1])
        (left, top), (right, bottom) = np.min(r["corners"], axis=0), np.max(r["corners"], axis=0)
        assert changed.max() > 40
        changed[max(0, int(top) - 18):int(bottom) + 19, max(0, int(left) - 18):int(right) + 19] = 0
        assert changed.max() <= 2


def test_tampering_plan_keeps_the_splits_and_counts(config, applicants):
    jobs = tampering.plan(config, applicants)
    assert len({(j["applicant"]["applicant_id"], j["document_type"]) for j in jobs}) == len(jobs) == 200
    assert all(j["split"] == j["applicant"]["split"] for j in jobs)
    assert {t: sum(j["type"] == t for j in jobs) for t in tampering.EDITS} == dict.fromkeys(tampering.EDITS, 50)


def test_name_pairs_have_the_right_answers(config, applicants):
    rows = name_pairs.build(config)
    assert rows == name_pairs.build(config)
    assert len(rows) == len({(r["name_1"], r["name_2"]) for r in rows}) == 400
    split = {a["applicant_id"]: a["split"] for a in applicants}
    people_named = {a["full_name"] for a in applicants}
    for r in rows:
        assert r["split"] == split[r["applicant_id"]]
        surname, given = r["name_1"].split()
        if r["difference"] == "different_given_name":
            assert r["name_2"].split()[0] == surname
            assert r["name_2"].split()[1] != given
        if r["difference"] == "ocr_error":
            # A misread name must not turn into another applicant's name, or the answer would be wrong.
            assert r["name_2"] not in people_named
