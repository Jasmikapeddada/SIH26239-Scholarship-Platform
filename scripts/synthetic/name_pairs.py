"""Pairs of names for testing name matching between documents (step 6). All names are fictional.

    python scripts/synthetic/name_pairs.py --out 05_Test_Data/synthetic_documents
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "backend")]

import people  # noqa: E402

EXPECTED = {
    "same": "MATCH", "changed_order": "MATCH", "ocr_error": "MATCH", "initials": "NEEDS_REVIEW", "spelling": "NEEDS_REVIEW",
    "different_given_name": "MISMATCH", "different_surname": "MISMATCH",
}
# Letters that OCR often confuses. Both directions are not always listed, because some are much rarer.
CONFUSED = {
    "l": ["1", "I", "i"], "i": ["l", "1", "j"], "o": ["0", "c"], "a": ["o", "e"], "e": ["c", "a"], "n": ["r", "h"], "m": ["rn", "nn"],
    "u": ["v", "ii"], "v": ["u", "y"], "h": ["b", "n"], "g": ["9", "q"], "s": ["5"], "t": ["f"], "k": ["lc"], "d": ["cl"], "y": ["v"],
    "S": ["5"], "B": ["8"], "R": ["P"], "P": ["F"], "G": ["C", "6"], "I": ["l", "1"], "M": ["N"], "N": ["M"], "C": ["G"], "V": ["Y"],
}
SPELLINGS = {
    "Lakshmi": ["Laxmi", "Lakshmy"], "Swathi": ["Swati"], "Anusha": ["Anoosha"], "Divya": ["Divia"], "Kavitha": ["Kavita"], "Sravani": ["Shravani"],
    "Jyothi": ["Jyoti"], "Mounika": ["Mounica"], "Bhavani": ["Bhawani"], "Padma": ["Padmaa"], "Sunitha": ["Sunita"], "Geetha": ["Geeta", "Gita"],
    "Latha": ["Lata"], "Revathi": ["Revati"], "Sandhya": ["Sandya"], "Madhavi": ["Madhavee"], "Anitha": ["Anita"], "Kalyani": ["Kalyanee"],
    "Naveen": ["Navin"], "Praveen": ["Pravin"], "Vamsi": ["Vamshi"], "Harish": ["Hareesh"], "Prasad": ["Prasadh"], "Sunil": ["Suneel"],
    "Rohit": ["Rohith"], "Vinod": ["Vinodh"], "Suresh": ["Sureesh"], "Dinesh": ["Dhinesh"], "Ganesh": ["Ganesha"], "Tarun": ["Tharun"],
}
GIVEN = [n for n, _ in people.MALE + people.FEMALE]
SURNAMES = [n for n, _ in people.SURNAMES]


def _ocr(name: str, rng: random.Random) -> str:
    letters, used, limit = list(name), 0, rng.choice([1, 1, 2])
    for i in rng.sample(range(len(letters)), len(letters)):
        if letters[i] in CONFUSED and used < limit:
            letters[i] = rng.choice(CONFUSED[letters[i]])
            used += 1
    text = "".join(letters)
    return text.replace(" ", "", 1) if rng.random() < 0.12 else text


def variant(kind: str, name: str, rng: random.Random, title: str = "Kum.") -> str:
    surname, given = name.split()
    if kind == "same":
        return rng.choice([name.upper(), f"{surname}  {given}", name.lower(), f"{title} {name}", f"{surname.upper()} {given}"])
    if kind == "changed_order":
        return rng.choice([f"{given} {surname}", f"{given} {surname}", f"{given.upper()} {surname.upper()}", f"{given}, {surname}"])
    if kind == "ocr_error":
        return _ocr(rng.choice([name, name, name.title()]), rng)
    if kind == "initials":
        first = surname[0]
        return rng.choice([f"{first}. {given}", f"{first} {given}", f"{given} {first}.", f"{first}.{given}", f"{surname} {given[0]}."])
    if kind == "spelling":
        return f"{surname} {rng.choice(SPELLINGS[given])}"
    if kind == "different_given_name":
        # Half of them start with the same letter or sound alike, as with brothers and sisters.
        close = [g for g in GIVEN if g != given and (g[0] == given[0] or g[-3:] == given[-3:])]
        return f"{surname} {rng.choice(close if close and rng.random() < 0.5 else [g for g in GIVEN if g != given])}"
    return f"{rng.choice([s for s in SURNAMES if s != surname])} {given}"


def build(config: dict[str, Any]) -> list[dict[str, Any]]:
    applicants, rows, seen = people.build_applicants(config), [], set()
    total = len(applicants)
    for kind, count in config["name_pairs"]["counts"].items():
        for split, size in config["splits"].items():
            rng = random.Random(f"{config['seed']}:names:{kind}:{split}")
            members = [a for a in applicants if a["split"] == split and (kind != "spelling" or a["full_name"].split()[-1] in SPELLINGS)]
            wanted, made = round(count * size / total), 0
            while made < wanted:
                a = members[made % len(members)] if made else rng.choice(members)
                a = rng.choice(members) if (a["applicant_id"], kind) in seen else a
                second = variant(kind, a["full_name"], rng, "Kum." if a["gender"] == "FEMALE" else "Sri")
                if second == a["full_name"] or (a["full_name"], second) in seen:
                    continue
                seen |= {(a["full_name"], second), (a["applicant_id"], kind)}
                made += 1
                rows.append({"split": split, "applicant_id": a["applicant_id"], "name_1": a["full_name"], "name_2": second, "difference": kind,
                             "expected": EXPECTED[kind]})
    random.Random(f"{config['seed']}:names:order").shuffle(rows)
    return [{"pair_id": f"N{i:03d}", **r} for i, r in enumerate(rows, start=1)]


def generate(out: Path, config: dict[str, Any]) -> list[dict[str, Any]]:
    from signatures import _write_csv

    rows = build(config)
    (out / "ground_truth").mkdir(parents=True, exist_ok=True)
    _write_csv(out / "ground_truth/name_pairs.csv", rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=people.DEFAULT_OUTPUT)
    print(f"{len(generate(parser.parse_args().out, people.load_config()))} name pairs written")
