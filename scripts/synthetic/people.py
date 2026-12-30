"""Fictional applicants. The surnames, villages and mandals are invented; no record describes a real person."""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).with_name("config.json")
DEFAULT_OUTPUT = Path(__file__).resolve().parents[2] / "05_Test_Data" / "synthetic_documents"

MALE = [
    ("Arjun", "అర్జున్"), ("Kiran", "కిరణ్"), ("Ravi", "రవి"), ("Suresh", "సురేష్"), ("Mahesh", "మహేష్"),
    ("Naveen", "నవీన్"), ("Praveen", "ప్రవీణ్"), ("Rajesh", "రాజేష్"), ("Vamsi", "వంశీ"), ("Harish", "హరీష్"),
    ("Ganesh", "గణేష్"), ("Prasad", "ప్రసాద్"), ("Ramesh", "రమేష్"), ("Anil", "అనిల్"), ("Sunil", "సునీల్"),
    ("Tarun", "తరుణ్"), ("Rohit", "రోహిత్"), ("Mohan", "మోహన్"), ("Manoj", "మనోజ్"), ("Vinod", "వినోద్"),
    ("Lokesh", "లోకేష్"), ("Dinesh", "దినేష్"),
]
FEMALE = [
    ("Lakshmi", "లక్ష్మి"), ("Swathi", "స్వాతి"), ("Anusha", "అనూష"), ("Divya", "దివ్య"), ("Kavitha", "కవిత"),
    ("Sravani", "శ్రావణి"), ("Jyothi", "జ్యోతి"), ("Mounika", "మౌనిక"), ("Bhavani", "భవాని"), ("Padma", "పద్మ"),
    ("Sunitha", "సునీత"), ("Radha", "రాధ"), ("Geetha", "గీత"), ("Latha", "లత"), ("Revathi", "రేవతి"),
    ("Sandhya", "సంధ్య"), ("Pavani", "పావని"), ("Madhavi", "మాధవి"), ("Nandini", "నందిని"), ("Sarala", "సరళ"),
    ("Anitha", "అనిత"), ("Kalyani", "కళ్యాణి"),
]
SURNAMES = [
    ("Vennelakona", "వెన్నెలకోన"), ("Kondamalli", "కొండమల్లి"), ("Adavipalli", "అడవిపల్లి"),
    ("Nemalikonda", "నెమలికొండ"), ("Puvvulavada", "పువ్వులవాడ"), ("Chukkalagudi", "చుక్కలగూడి"),
    ("Tellakaluva", "తెల్లకలువ"), ("Jajimalli", "జాజిమల్లి"), ("Selayeti", "సెలయేటి"),
    ("Maredukona", "మారేడుకోన"), ("Ippachettu", "ఇప్పచెట్టు"), ("Chilakavanam", "చిలకవనం"),
    ("Meghamala", "మేఘమాల"), ("Nallakaluva", "నల్లకలువ"), ("Ragikonda", "రాగికొండ"),
    ("Vedurukona", "వెదురుకోన"), ("Tenepalli", "తేనెపల్లి"), ("Gaddivanam", "గడ్డివనం"),
]
VILLAGES = [
    ("Kalpanapalli", "కల్పనపల్లి"), ("Namunapuram", "నమూనాపురం"), ("Udaharanapeta", "ఉదాహరణపేట"),
    ("Oohagudem", "ఊహాగూడెం"), ("Kathanagaram", "కథానగరం"), ("Swapnapalli", "స్వప్నపల్లి"),
]
MANDALS = [("Kalpana Nagar", "కల్పన నగర్"), ("Namuna Nagar", "నమూనా నగర్"), ("Udaharana Nagar", "ఉదాహరణ నగర్")]
STATES = {
    "AP": ("Andhra Pradesh", "ఆంధ్ర ప్రదేశ్"),
    "TS": ("Telangana", "తెలంగాణ"),
}
DISTRICTS = {
    "AP": [
        ("Alluri Sitharama Raju", "అల్లూరి సీతారామరాజు"), ("Parvathipuram Manyam", "పార్వతీపురం మన్యం"),
        ("Eluru", "ఏలూరు"), ("Anakapalli", "అనకాపల్లి"), ("Srikakulam", "శ్రీకాకుళం"),
    ],
    "TS": [
        ("Bhadradri Kothagudem", "భద్రాద్రి కొత్తగూడెం"), ("Khammam", "ఖమ్మం"), ("Adilabad", "ఆదిలాబాద్"),
        ("Mulugu", "ములుగు"), ("Warangal", "వరంగల్"),
    ],
}
# Entries of the Scheduled Tribes lists that are not restricted to some districts.
TRIBES = {
    "AP": ["Bagata", "Chenchu", "Jatapu", "Konda Dhora", "Konda Kapu", "Koya", "Savara", "Sugali", "Yerukula", "Yenadi"],
    "TS": ["Chenchu", "Gond", "Kolam", "Konda Reddi", "Koya", "Lambadi", "Pardhan", "Yerukula"],
}
PRE_SUBJECTS = ["TELUGU", "HINDI", "ENGLISH", "MATHEMATICS", "GENERAL SCIENCE", "SOCIAL STUDIES"]
SSC_SUBJECTS = ["FIRST LANGUAGE (TELUGU)", "SECOND LANGUAGE (HINDI)", "THIRD LANGUAGE (ENGLISH)", "MATHEMATICS",
                "GENERAL SCIENCE", "SOCIAL STUDIES"]
PG_COURSES = {
    "M.Sc. (Botany)": ["Plant Diversity", "Cell and Molecular Biology", "Genetics and Plant Breeding",
                       "Plant Physiology", "Ecology and Conservation", "Practical (Project Based)"],
    "M.A. (Economics)": ["Microeconomic Analysis", "Macroeconomic Analysis", "Quantitative Methods",
                         "Public Economics", "Tribal Development Economics", "Dissertation"],
    "M.Sc. (Computer Science)": ["Advanced Data Structures", "Operating Systems", "Database Systems",
                                 "Machine Learning", "Computer Networks", "Project Work"],
}
INCOME_LIMIT = 250000


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def verhoeff_valid(number: str) -> bool:
    """True when the last digit is the correct Verhoeff check digit (the check used for Aadhaar numbers)."""
    d = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
         [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
         [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
         [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
    p = [list(range(10)), [1, 5, 7, 6, 2, 8, 3, 0, 9, 4]]
    for i in range(2, 8):
        p.append([p[i - 1][p[1][j]] for j in range(10)])
    c = 0
    for i, digit in enumerate(reversed(number)):
        c = d[c][p[i % 8][int(digit)]]
    return c == 0


def never_valid_number(index: int, rng: random.Random) -> str:
    """12 digits that can never be an Aadhaar number: starts with 0000 and has a wrong check digit."""
    while True:
        number = f"0000{rng.randrange(10**5):05d}{index:03d}"
        if not verhoeff_valid(number):
            return number


def deck(counts: dict[str, int], total: int, rng: random.Random) -> list[str]:
    deck = [name for name, count in counts.items() for _ in range(count)]
    if len(deck) != total:
        raise ValueError(f"Counts add up to {len(deck)}, expected {total}: {counts}")
    rng.shuffle(deck)
    return deck


def _marks(rng: random.Random, subjects: list[str], maximum: int, low: float, high: float) -> list[dict[str, Any]]:
    return [{"subject": s, "maximum": maximum, "obtained": round(maximum * rng.uniform(low, high))} for s in subjects]


def _marksheet(scheme: str, scenario: str, rng: random.Random, index: int) -> dict[str, Any]:
    if scheme == "MOTA_PRE_MATRIC_ST":
        level = rng.choice(["VIII", "IX"])
        sheet = {"style": "school_report_card", "qualification": f"Class {level}", "year": "2025-26",
                 "institution": f"Kalpana Tribal Welfare Residential School {rng.randint(1, 40):02d}",
                 "subjects": _marks(rng, PRE_SUBJECTS, 100, 0.42, 0.95), "roll_number": f"{rng.randint(1, 60)}"}
    elif scheme == "MOTA_POST_MATRIC_ST":
        sheet = {"style": "board_marks_memo", "qualification": "Secondary School Certificate (Class X)", "year": "2026",
                 "institution": f"Namuna High School {rng.randint(1, 60):02d}",
                 "subjects": _marks(rng, SSC_SUBJECTS, 100, 0.42, 0.95), "roll_number": f"00{index:03d}{rng.randrange(10**5):05d}"}
    else:
        course = rng.choice(sorted(PG_COURSES))
        low, high = (0.44, 0.52) if scenario == "pg_below_55" else (0.58, 0.92)
        sheet = {"style": rng.choice(["university_blue", "university_yellow"]), "qualification": course, "year": "2025",
                 "institution": f"Udaharana University {rng.randint(1, 20):02d}",
                 "subjects": _marks(rng, PG_COURSES[course], 100, low, high), "roll_number": f"PG00{index:03d}"}
    obtained = sum(s["obtained"] for s in sheet["subjects"])
    sheet["maximum_marks"] = sum(s["maximum"] for s in sheet["subjects"])
    # The printed total is wrong on purpose in this scenario.
    sheet["marks_obtained"] = obtained + (rng.choice([-30, -20, 20]) if scenario == "marks_total_mismatch" else 0)
    sheet["percentage"] = round(sheet["marks_obtained"] / sheet["maximum_marks"] * 100, 2)
    sheet["registration_number"] = f"SIMREG{index:05d}"
    return sheet


def _birth_date(scheme: str, rng: random.Random) -> date:
    first, last = {"MOTA_PRE_MATRIC_ST": (2010, 2013), "MOTA_POST_MATRIC_ST": (2009, 2010)}.get(scheme, (1996, 2002))
    return date(rng.randint(first, last), rng.randint(1, 12), rng.randint(1, 28))


def _scheme_deck(config: dict[str, Any], scenarios: list[str], rng: random.Random) -> list[str]:
    """Give every scenario a scheme whose rules can see it: PG marks need NFST, the income limit does not apply to it."""
    pool = dict(config["schemes"])
    result: list[str | None] = [None] * len(scenarios)

    def take(options: list[str]) -> str:
        choices = [s for s in options if pool[s] > 0]
        choice = rng.choices(choices, [pool[s] for s in choices])[0]
        pool[choice] -= 1
        return choice

    income = ["MOTA_PRE_MATRIC_ST", "MOTA_POST_MATRIC_ST"]
    wanted = {"pg_below_55": ["MOTA_NFST_ST"], "income_above_limit": income, "income_at_limit": income,
              "income_expired": income}
    for i, scenario in enumerate(scenarios):
        if scenario in wanted:
            result[i] = take(wanted[scenario])
    for i, scheme in enumerate(result):
        if scheme is None:
            result[i] = take(list(pool))
    return [str(s) for s in result]


def _splits(config: dict[str, Any], scenarios: list[str], rng: random.Random) -> list[str]:
    """Whole applicants go to one split. Each scenario is spread over the splits as evenly as its size allows."""
    order = sorted(range(len(scenarios)), key=lambda i: (scenarios[i], rng.random()))
    total = len(scenarios)
    placed = {name: 0 for name in config["splits"]}
    result = [""] * total
    for position, i in enumerate(order, start=1):
        # Largest shortfall against the target share so far.
        name = max(placed, key=lambda s: config["splits"][s] / total * position - placed[s])
        placed[name] += 1
        result[i] = name
    return result


def build_applicants(config: dict[str, Any]) -> list[dict[str, Any]]:
    rng = random.Random(f"{config['seed']}:applicants")
    total = config["applicants"]
    reference = date.fromisoformat(config["reference_date"])
    scenarios = deck(config["scenarios"], total, rng)
    schemes = _scheme_deck(config, scenarios, rng)
    splits = _splits(config, scenarios, rng)
    names_used: set[str] = set()
    applicants = []
    for i in range(total):
        index, scenario, scheme = i + 1, scenarios[i], schemes[i]
        gender = "FEMALE" if i % 2 else "MALE"
        while True:
            surname = rng.choice(SURNAMES)
            given = rng.choice(FEMALE if gender == "FEMALE" else MALE)
            if f"{surname[0]} {given[0]}" not in names_used:
                names_used.add(f"{surname[0]} {given[0]}")
                break
        father = rng.choice([n for n in MALE if n != given])
        mother = rng.choice([n for n in FEMALE if n != given])
        state = "AP" if i % 4 < 2 else "TS"
        born = _birth_date(scheme, rng)
        village, mandal, district = rng.choice(VILLAGES), rng.choice(MANDALS), rng.choice(DISTRICTS[state])
        house = f"{rng.randint(1, 9)}-{rng.randint(1, 99)}"
        number = never_valid_number(index, rng)

        income = rng.randrange(48000, 236000, 1000)
        if scenario == "income_above_limit":
            income = rng.choice([250001, 262000, 285000, 310000, 360000, 420000, 540000])
        elif scenario == "income_at_limit":
            income = INCOME_LIMIT
        issued = reference - timedelta(days=rng.randint(20, 240))
        if scenario == "income_expired":
            issued = reference - timedelta(days=rng.randint(400, 800))
        sheet = _marksheet(scheme, scenario, rng, index)

        full = f"{surname[0]} {given[0]}"
        sheet_name = full
        if scenario == "name_mismatch":
            other = rng.choice([n for n in (FEMALE if gender == "FEMALE" else MALE) if n not in (given, father, mother)])
            sheet_name = f"{surname[0]} {other[0]}"
        elif scenario == "name_variation":
            sheet_name = f"{surname[0][0]}. {given[0]}"
        caste_born = born
        if scenario == "dob_mismatch":
            caste_born = born.replace(year=born.year - 1, month=born.month % 12 + 1)

        community, group = rng.choice(TRIBES[state]), "ST"
        if scenario == "not_scheduled_tribe":
            community, group = "Kuruba", "BC-B"
        officer = f"{rng.choice(SURNAMES)[0][0]}. {rng.choice(MALE + FEMALE)[0]}"
        applicants.append({
            "applicant_id": f"SIM-APP-{index:04d}",
            "fictional": True,
            "split": splits[i],
            "scheme_code": scheme,
            "scenario": scenario,
            "full_name": full,
            "full_name_te": f"{surname[1]} {given[1]}",
            "gender": gender,
            "date_of_birth": born.isoformat(),
            "father_name": f"{surname[0]} {father[0]}",
            "father_name_te": f"{surname[1]} {father[1]}",
            "mother_name": f"{surname[0]} {mother[0]}",
            "state_code": state,
            "state": STATES[state][0],
            "address": {
                "house": house, "village": village[0], "mandal": mandal[0], "district": district[0],
                "pin": f"000{rng.randint(1, 999):03d}",
                "te": [f"{house}, {village[1]},", f"{mandal[1]} మండలం,", f"{district[1]},", STATES[state][1]],
            },
            "identity_number": number,
            "income_certificate": {
                "annual_income": income, "issue_date": issued.isoformat(),
                "application_number": f"IC0000000{index:05d}", "serial": f"00000{index:03d}",
                "officer": officer, "style": "manual_form" if i % 5 == 4 else f"service_centre_{state.lower()}",
            },
            "caste_certificate": {
                "community": community, "category": group, "date_of_birth": caste_born.isoformat(),
                "issue_date": (reference - timedelta(days=rng.randint(60, 2500))).isoformat(),
                "application_number": f"CGC0000000{index:05d}", "serial": f"00000{index:03d}",
                "officer": officer, "style": "central_form" if i % 5 == 2 and scenario != "dob_mismatch" else f"service_centre_{state.lower()}",
            },
            "marksheet": {**sheet, "student_name": sheet_name},
        })
    return applicants
