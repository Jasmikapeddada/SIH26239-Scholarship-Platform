"""Draws the four document types. The layout, labels and wording follow the owner's sample documents.

Logos, State emblems, seals, signatures, photographs and scannable codes are replaced by placeholders, website
addresses use reserved test names, and the watermark is part of every drawing function and can't be switched off.
"""

from __future__ import annotations

import math
import random
from datetime import date
from typing import Any

from page import Page

A4 = (1240, 1754)
CARD = (1012, 638)
VERIFY = "https://verify.example.test"
ONES = [
    "Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve", "Thirteen",
    "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen",
]
TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def words(n: int) -> str:
    """Whole rupees in the Indian numbering system."""
    parts = []
    for size, name in ((10**7, "Crore"), (10**5, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if n >= size:
            parts.append(f"{words(n // size)} {name}")
            n %= size
    if n or not parts:
        parts.append(ONES[n] if n < 20 else TENS[n // 10] + (f" {ONES[n % 10]}" if n % 10 else ""))
    return " ".join(parts)


def dmy(iso: str, sep: str = "/") -> str:
    return date.fromisoformat(iso).strftime(f"%d{sep}%m{sep}%Y")


def masked(number: str) -> str:
    return f"XXXXXXXX{number[-4:]}"


def spaced(number: str) -> str:
    return " ".join(number[i:i + 4] for i in range(0, 12, 4))


# Aadhaar


def _tricolour(p: Page, top: int, height: int, right: int) -> None:
    for x in range(260, right):
        wave = round(5 * math.sin(x / 60))
        p.draw.line((x, top + wave, x, top + height + wave), fill="#f59a3c")
        p.draw.line((x, top + height + 14 + wave, x, top + height * 2 + 14 + wave), fill="#4ea94b")


def aadhaar_front(a: dict[str, Any], rng: random.Random, show_masked: bool) -> Page:
    p = Page(*CARD, "#fdfdfb")
    p.guilloche(560, 340, 420, 230, "#e6efe4", petals=7)
    p.emblem(90, 88, 52, "#444")
    _tricolour(p, 34, 42, 960)
    p.text(610, 34, "భారత ప్రభుత్వం", 32, bold=True, align="center")
    p.text(610, 92, "Government of India", 31, bold=True, align="center")
    p.avatar(44, 178, 210, 262, a["applicant_id"], a["gender"])
    p.text(290, 176, a["full_name_te"], 31, max_width=440)
    p.text(290, 222, a["full_name"], 31, field="student_name", max_width=440)
    x = p.text(290, 270, "పుట్టిన తేదీ / DOB: ", 27)
    p.text(x, 270, dmy(a["date_of_birth"]), 27, field="date_of_birth")
    p.text(290, 314, "పురుషుడు / MALE" if a["gender"] == "MALE" else "స్త్రీ / FEMALE", 27, field="gender")
    p.fake_qr(770, 190, 200, rng)
    number = f"XXXX XXXX {a['identity_number'][-4:]}" if show_masked else spaced(a["identity_number"])
    p.text(506, 462, number, 50, bold=True, align="center", field="identity_number")
    p.draw.line((0, 536, CARD[0], 536), fill="#c62828", width=4)
    p.text(506, 546, "నా ఆధార్, నా గుర్తింపు", 32, bold=True, align="center")
    p.draw.rectangle((0, 0, CARD[0] - 1, CARD[1] - 1), outline="#999", width=2)
    p.watermark(598, size=26)
    return p


def aadhaar_back(a: dict[str, Any], rng: random.Random, show_masked: bool) -> Page:
    p = Page(*CARD)
    for y in range(CARD[1]):
        t = y / CARD[1]
        top, mid, low = (245, 190, 160), (253, 250, 245), (175, 215, 165)
        one, two, k = (top, mid, t / 0.55) if t < 0.55 else (mid, low, (t - 0.55) / 0.45)
        p.draw.line((0, y, CARD[0], y), fill=tuple(round(m + (n - m) * k) for m, n in zip(one, two, strict=True)))
    p.guilloche(330, 330, 270, 200, "#c9c3b6", petals=8)
    p.emblem(80, 82, 48, "#444")
    p.text(500, 30, "భారత విశిష్ట గుర్తింపు ప్రాధికార సంస్థ", 30, bold=True, align="center")
    p.text(500, 78, "Unique Identification Authority of India", 31, align="center")
    p.text(940, 60, "AADHAAR", 22, bold=True, fill="#b5482a", align="center")
    te, ad = a["address"]["te"], a["address"]
    y = 150
    p.text(60, y, "చిరునామా:", 24, bold=True)
    for line in te:
        y += 36
        p.text(60, y, line, 23)
    y += 44
    relation = "S/O" if a["gender"] == "MALE" else "D/O"
    p.text(60, y, "Address:", 24, bold=True)
    lines = [f"{relation}: {a['father_name']},", f"{ad['house']}, {ad['village']},", f"{ad['mandal']} Mandal,",
             f"{ad['district']},", f"{a['state']} - {ad['pin']}"]
    for i, line in enumerate(lines):
        y += 32
        p.text(60, y, line, 24, field="father_name" if i == 0 else "address", max_width=570)
    p.fake_qr(690, 140, 280, rng, 57)
    number = f"XXXX XXXX {a['identity_number'][-4:]}" if show_masked else spaced(a["identity_number"])
    p.text(830, 440, number, 36, bold=True, align="center", field="identity_number")
    p.draw.line((0, 548, CARD[0], 548), fill="#a33", width=4)
    for x, item in ((130, "0000"), (460, "help@example.test"), (830, "www.example.test")):
        p.text(x, 560, item, 24, align="center", bold=True)
    p.draw.rectangle((0, 0, CARD[0] - 1, CARD[1] - 1), outline="#999", width=2)
    p.watermark(598, size=26)
    return p


def aadhaar(a: dict[str, Any], rng: random.Random, style: str) -> Page:
    show_masked = rng.random() < 0.25
    if style == "card_front":
        return aadhaar_front(a, rng, show_masked)
    if style == "card_back":
        return aadhaar_back(a, rng, show_masked)
    front, back = aadhaar_front(a, rng, show_masked), aadhaar_back(a, rng, show_masked)
    if style == "card_both_sides":
        p = Page(1130, 1480)
        p.watermark(0, size=28)
        p.paste(front, 59, 70)
        p.paste(back, 59, 770)
        return p
    # The long letter: the address part on top, the information panel beside it, both card sides at the bottom.
    p = Page(2160, 1650)
    p.emblem(110, 120, 60, "#444")
    p.draw.rectangle((40, 200, 1050, 260), fill="#e8703a")
    p.draw.rectangle((40, 262, 1050, 322), fill="#58b04c")
    p.text(545, 206, "భారత విశిష్ట గుర్తింపు ప్రాధికార సంస్థ", 36, bold=True, align="center")
    p.text(545, 268, "Government of India", 38, bold=True, align="center")
    p.text(560, 90, "Unique Identification Authority of India", 38, align="center")
    p.text(60, 350, f"నమోదు సంఖ్య / Enrolment No.: 0000/{rng.randrange(100000):05d}/{rng.randrange(100000):05d}", 28)
    relation = "S/O" if a["gender"] == "MALE" else "D/O"
    ad = a["address"]
    lines = ["To", a["full_name_te"], a["full_name"], f"{relation}: {a['father_name']}", f"{ad['house']}, {ad['village']}",
             f"{ad['mandal']} Mandal", ad["district"], f"{a['state']} - {ad['pin']}"]
    for i, line in enumerate(lines):
        field = {2: "student_name", 3: "father_name"}.get(i) or ("address" if i > 3 else None)
        p.text(80, 410 + i * 40, line, 29, field=field)
    p.fake_qr(720, 440, 280, rng, 57)
    p.text(545, 770, "మీ ఆధార్ సంఖ్య / Your Aadhaar No. :", 32, bold=True, align="center")
    number = f"XXXX XXXX {a['identity_number'][-4:]}" if show_masked else spaced(a["identity_number"])
    p.text(545, 816, number, 50, bold=True, align="center", field="identity_number")
    p.text(545, 884, "నా ఆధార్, నా గుర్తింపు", 36, bold=True, align="center", fill="#b71c1c")
    p.text(1620, 110, "AADHAAR", 44, bold=True, align="center", fill="#b5482a")
    p.text(1620, 220, "సమాచారం / INFORMATION", 34, bold=True, align="center")
    notes = ["Aadhaar is a proof of identity, not of citizenship.", "To establish identity, authenticate online.",
             "This is electronically generated letter.", "Aadhaar is valid throughout the country.",
             "Aadhaar will be helpful in availing Government", "and Non-Government services in future."]
    for i, line in enumerate(notes):
        if i < 5:
            p.draw.rectangle((1150, 312 + i * 66, 1164, 326 + i * 66), fill="#c62828")
        p.text(1185, 300 + i * 66, line, 32)
    p.draw.line((0, 948, 2160, 948), fill="#777", width=2)
    p.draw.line((1090, 0, 1090, 1650), fill="#777", width=2)
    p.watermark(0, size=32)
    p.paste(front, 40, 985)
    p.paste(back, 1112, 985)
    return p


# Income certificate


def _service_header(p: Page, a: dict[str, Any], cert: dict[str, Any], rng: random.Random, accent: str, prefix: str) -> None:
    centre = p.width // 2
    for x, label in ((170, "mee seva"), (p.width - 170, "మీ సేవ")):
        p.draw.ellipse((x - 105, 105, x + 105, 205), outline=accent, width=5)
        p.text(x, 132, label, 34, "calibri", bold=True, align="center", fill="#555")
    p.emblem(centre, 172, 70, accent)
    p.text(p.width - 90, 218, f"{prefix} {cert['serial']}", 28, align="right", field="serial_number")
    p.text(centre, 268, f"GOVERNMENT OF {a['state'].upper()}", 31, "serif", bold=True, align="center", field="issuer")
    p.text(centre, 308, "REVENUE DEPARTMENT", 31, "serif", bold=True, align="center", field="issuer")
    p.text(p.width - 90, 352, "Application No", 18, "verdana", bold=True, align="right")
    p.fake_barcode(p.width - 330, 380, 240, 52, rng)
    p.text(p.width - 90, 440, cert["application_number"], 19, "verdana", bold=True, align="right", field="certificate_number")
    x = p.width - 90 - p.length(f"Date : {dmy(cert['issue_date'])}", 19, "verdana", True)
    x = p.text(x, 468, "Date : ", 19, "verdana", bold=True)
    p.text(x, 468, dmy(cert["issue_date"]), 19, "verdana", bold=True, field="issue_date")


def _signed_by(p: Page, a: dict[str, Any], cert: dict[str, Any], rng: random.Random, x: int, y: int, designation: str) -> None:
    p.text(x, y, "Certified By", 19, "verdana", bold=True)
    p.scribble(x + 10, y + 34, 200, 70, rng)
    rows = [("Name : ", cert["officer"], None), ("Designation : ", designation, "issuer"),
            ("Mandal : ", a["address"]["mandal"], None), ("District : ", a["address"]["district"], None)]
    for i, (label, value, field) in enumerate(rows):
        end = p.text(x, y + 124 + i * 30, label, 19, "verdana", bold=True)
        p.text(end, y + 124 + i * 30, value, 19, "verdana", bold=True, field=field, max_width=p.width - end - 60)


def income(a: dict[str, Any], rng: random.Random, style: str) -> Page:
    cert, ad = a["income_certificate"], a["address"]
    p = Page(*A4, "#fffefb")
    amount = f"{cert['annual_income']}.00"
    in_words = words(cert["annual_income"])
    if style == "manual_form":
        p.draw.rectangle((60, 60, p.width - 60, p.height - 60), outline="#333", width=3)
        p.emblem(p.width // 2, 170, 66, "#333")
        p.text(620, 256, f"GOVERNMENT OF {a['state'].upper()}", 34, "serif", bold=True, align="center", field="issuer")
        p.text(620, 300, f"OFFICE OF THE TAHSILDAR, {ad['mandal'].upper()} MANDAL", 27, "serif", bold=True, align="center", field="issuer")
        x = p.text(110, 380, "Certificate No : ", 25, "serif")
        p.text(x, 380, cert["application_number"], 25, "serif", bold=True, field="certificate_number")
        x = p.text(850, 380, "Date : ", 25, "serif")
        p.text(x, 380, dmy(cert["issue_date"], "-"), 25, "serif", bold=True, field="issue_date")
        p.text(620, 470, "INCOME CERTIFICATE", 40, "serif", bold=True, align="center", underline=True)
        y = p.paragraph(110, 580, 1020, [
            "This is to certify that Sri/Smt", (a["father_name"], "parent_name"), "father of", (a["full_name"], "student_name"),
            "is a resident of House No.", (ad["house"], None), ",", (ad["village"], None), "Village,", (ad["mandal"], None),
            "Mandal,", (ad["district"], None), "District, and that the gross annual income of the family from all sources is as given below."],
            27, "serif", 1.9, 70)
        rows = [("Annual income (in figures)", f"Rs. {cert['annual_income']}/-", "annual_income"),
                ("Annual income (in words)", f"Rupees {in_words} only", "annual_income_words"),
                ("Aadhaar number", masked(a["identity_number"]), "identity_number"),
                ("Purpose", "Scholarship / fee reimbursement", None), ("Validity", "One year from the date of issue", None)]
        for i, (label, value, field) in enumerate(rows):
            top = round(y + 30 + i * 64)
            p.draw.rectangle((110, top, 480, top + 64), outline="#333", width=2)
            p.draw.rectangle((480, top, 1130, top + 64), outline="#333", width=2)
            p.text(125, top + 16, label, 25, "serif")
            p.text(495, top + 16, value, 25, "serif", bold=True, field=field, max_width=620)
        p.stamp(260, 1400, 95)
        _signed_by(p, a, cert, rng, 740, 1290, "TAHSILDAR")
        p.watermark(p.height - 56, size=30)
        return p
    telangana = style.endswith("ts")
    accent, tone = ("#3d8a70", "#f3dccf") if telangana else ("#3f9150", "#ece9d9")
    p.tiled_words(f"GOVERNMENT OF {a['state'].upper()}", tone)
    p.guilloche(620, 900, 540, 460, "#eab99f" if telangana else "#dccfb0", petals=11, rings=16)
    if telangana:
        p.draw.rectangle((50, 1560, 1190, 1650), fill="#f1d3c2")
    p.wavy_border(accent, "#cfe5d6")
    _service_header(p, a, cert, rng, accent, "TSGGDI" if telangana else "AP04")
    p.text(620, 580, "INCOME CERTIFICATE", 30, "verdana" if not telangana else "serif", bold=True, align="center", underline=True)
    y = p.paragraph(80, 660, 1085, [
        "This is to certify that the annual income from all Sources of Sri/Srimathi/Kumari", (a["father_name"], "parent_name"),
        "S/o /H/o /D/o / W/o /F/o /M/o /G/o", (a["full_name"], "student_name"), "of village / Town", (ad["village"], None), "Door No",
        (ad["house"], None), "Mandal", (ad["mandal"], None), "District", (ad["district"], None), "Rs.", (amount, "annual_income"),
        "(Rupees", (in_words, "annual_income_words"), "only). The Aadhaar Number of the applicant",
        (masked(a["identity_number"]), "identity_number"), "."], 20, indent=60)
    y = p.paragraph(80, y + 24, 1085, [
        "This certificate is issued for the purpose of filing application for sanction of scholarship/fee reimbursement, availment "
        "of benefits under any scheme of Government, as requested by the applicant. This certificate will be valid for a period of "
        "one year from the date of issue."], 20, indent=60)
    p.text(80, 1080, "Photograph of the applicant", 18, "verdana", bold=True)
    p.avatar(80, 1112, 116, 130, a["applicant_id"], a["gender"])
    p.text(80, 1262, "TO", 18, "verdana", bold=True)
    for i, line in enumerate([f"Sri/Srimathi/Kumari : {a['father_name']}", f"S/o / D/o / W/o /F/o /M/o /G/o: {a['full_name']}",
                              f"village / Town : {ad['village']}", f"Mandal : {ad['mandal']}", f"District : {ad['district']}"]):
        p.text(80, 1290 + i * 28, line, 18, "verdana", bold=True)
    _signed_by(p, a, cert, rng, 760, 1080, rng.choice(["TAHSILDAR", "NAIB TAHSILDAR"]))
    p.paragraph(80, 1470, 1085, [
        "This is a Digitally Signed Certificate, does not require physical signature. And this certificate can be verified at "
        f"{VERIFY} by furnishing the application number mentioned in the certificate."], 16)
    p.watermark(46, size=30)
    return p


# Community (caste) certificate


def caste(a: dict[str, Any], rng: random.Random, style: str) -> Page:
    cert, ad = a["caste_certificate"], a["address"]
    p = Page(*A4, "#fffefb")
    name, father, tribe = a["full_name"], a["father_name"], cert["community"]
    scheduled = cert["category"] == "ST"
    if style == "central_form":
        p.emblem(620, 130, 60, "#333")
        p.text(620, 215, f"GOVERNMENT OF {a['state'].upper()}", 32, "serif", bold=True, align="center", field="issuer")
        title = "FORM OF CERTIFICATE TO BE PRODUCED BY A CANDIDATE BELONGING TO"
        p.text(620, 275, title, 25, "serif", bold=True, align="center")
        p.text(620, 310, "SCHEDULED TRIBE" if scheduled else "BACKWARD CLASS", 28, "serif", bold=True, align="center")
        x = p.text(100, 380, "Certificate No. ", 24, "serif")
        p.text(x, 380, cert["application_number"], 24, "serif", bold=True, field="certificate_number")
        order = ("under the Constitution (Scheduled Tribes) Order, 1950, as amended by the Scheduled Castes and Scheduled Tribes "
                 "Orders (Amendment) Act, 1976." if scheduled else "under G.O.Ms.No.1793, Education, dated 23.09.1970 as amended.")
        status = "a Scheduled Tribe" if scheduled else "a Backward Class (Group B)"
        y = p.paragraph(100, 460, 1040, [
            "1. This is to certify that Shri/Shrimati/Kumari", (name, "student_name"), "son/daughter of", (father, "father_name"),
            "of village/town", (ad["village"], None), "in District", (ad["district"], None), "of the State", (a["state"], "state"),
            "belongs to the", (tribe, "community"), "Community which is recognised as", (status, "category"), order], 26, "serif", 1.9)
        y = p.paragraph(100, y + 24, 1040, [
            "2. Shri/Shrimati/Kumari", (name, "student_name"), "and/or his/her family ordinarily reside(s) in village/town",
            (ad["village"], None), "of", (ad["district"], None), "District of the State of", (a["state"], "state"), "."], 26, "serif", 1.9)
        x = p.text(100, y + 60, "Place : ", 25, "serif")
        p.text(x, y + 60, ad["mandal"], 25, "serif", bold=True)
        x = p.text(100, y + 100, "Date : ", 25, "serif")
        p.text(x, y + 100, dmy(cert["issue_date"], "-"), 25, "serif", bold=True, field="issue_date")
        p.stamp(560, round(y) + 180, 90)
        _signed_by(p, a, cert, rng, 760, round(y) + 60, "TAHSILDAR")
        p.draw.rectangle((50, 50, 1190, 1690), outline="#333", width=2)
        p.watermark(p.height - 56, size=30)
        return p
    telangana = style.endswith("ts")
    accent = "#3d8a70" if telangana else "#2f9d4d"
    p.tiled_words(f"GOVERNMENT OF {a['state'].upper()}", "#f3e4da" if telangana else "#f1efe4")
    p.guilloche(620, 900, 480, 420, "#ecd2bd", petals=10)
    p.wavy_border(accent, "#cfe5d6")
    _service_header(p, a, cert, rng, accent, "TSGGDC" if telangana else "AP04")
    titled = "COMMUNITY AND DATE OF BIRTH CERTIFICATE" if telangana else "COMMUNITY , NATIVITY & DATE OF BIRTH CERTIFICATE"
    p.text(620, 560, titled, 27, "serif", bold=True, align="center")
    recognised = (["Community which is recognised as", ("Scheduled Tribe", "category"),
                   "under the Constitution (Scheduled Tribes) Order, 1950, as amended from time to time."] if scheduled else
                  ["Community / Caste which is recognised as", ("Backward Class (Group B)", "category"),
                   "under G.O.Ms No.1793, Education, dt.23.09.1970 as amended from time to time."])
    where = [(ad["village"], None), "village / Town of", (ad["mandal"], None), "Mandal of", (ad["district"], None),
             "District of the State", (a["state"], "state")]
    who = "that Sri/Srimathi/Kumari"
    born = date.fromisoformat(cert["date_of_birth"])
    year_words = " ".join(ONES[int(c)] for c in str(born.year))
    day_words = " ".join(ONES[int(c)] for c in f"{born.day:02d}")
    paragraphs: list[list[Any]] = [
        [f"This is to certify {who}", (name, "student_name"), "S/o / D/o / M/o / F/o / W/o / H/o / C/o Sri.", (father, "father_name"),
         "of", *where, "belongs to", (tribe, "community"), *recognised]]
    if not telangana:
        paragraphs.append([f"It is certified {who}", (name, "student_name"), "is a native of", *where, "."])
        paragraphs.append([f"It is certified that the place of Birth of {who[5:]}", (name, "student_name"), "is", *where, "."])
    paragraphs.append([
        f"It is certified that the Date of Birth of {who[5:]}", (name, "student_name"), "is",
        (f"{born.day:02d}", "date_of_birth"), "Day", (born.strftime("%B"), "date_of_birth"), "Month", (str(born.year), "date_of_birth"),
        "Year (in words)", (f"{day_words} - {born:%B} - {year_words}", "date_of_birth_words"),
        "as per the declaration given by his/her Father/Mother/Guardian and as entered in the School records where he/she studied."])
    y: float = 630
    for i, parts in enumerate(paragraphs, start=1):
        y = p.paragraph(85, y, 1075, [f"{i}. {parts[0]}", *parts[1:]], 20) + 8
    _signed_by(p, a, cert, rng, 740, round(max(y + 20, 1130)), "TAHSILDAR")
    p.paragraph(85, 1500, 1075, [
        "Note : This is Digitally Signed Certificate, does not require physical signature. And this certificate can be verified at "
        f"{VERIFY} by furnishing the application number mentioned in the Certificate."], 16)
    p.watermark(46, size=30)
    return p


# Marksheets


def _grade(percent: float) -> str:
    for limit, grade in ((90, "A1"), (80, "A2"), (70, "B1"), (60, "B2"), (50, "C1"), (40, "C2"), (35, "D")):
        if percent >= limit:
            return grade
    return "E"


def _table(p: Page, x: int, y: int, widths: list[int], rows: list[list[Any]], height: int, size: int, family: str,
           header_fill: str | None = None) -> int:
    """Rows of cells; a cell is text or (text, field). The first column is left aligned. The first row is the header."""
    for r, row in enumerate(rows):
        left, top = x, y + r * height
        for c, cell in enumerate(row):
            text, field = cell if isinstance(cell, tuple) else (cell, None)
            right = left + widths[c]
            p.draw.rectangle((left, top, right, top + height), outline="#222", width=2, fill=header_fill if r == 0 else None)
            pad = (height - size) // 2 - 2
            if c == 0:
                p.text(left + 12, top + pad, text, size, family, bold=r == 0, field=field, max_width=widths[c] - 20)
            else:
                p.text((left + right) / 2, top + pad, text, size, family, bold=r == 0 or bool(field), align="center",
                       field=field, max_width=widths[c] - 12)
            left = right
    return y + len(rows) * height


def _pairs(p: Page, x: int, y: int, rows: list[tuple[str, str, str | None]], size: int, family: str, gap: int, value_x: int) -> None:
    for i, (label, value, field) in enumerate(rows):
        p.text(x, y + i * gap, label, size, family)
        p.text(value_x, y + i * gap, value, size, family, bold=True, field=field)


def marksheet(a: dict[str, Any], rng: random.Random, style: str) -> Page:
    m = a["marksheet"]
    p = Page(*A4)
    total, maximum = str(m["marks_obtained"]), str(m["maximum_marks"])
    percent = f"{m['percentage']:.2f}"
    if style == "school_report_card":
        p.tiled_words("SAMPLE SCHOOL", "#eeeeee", 18, 34)
        p.draw.rectangle((70, 90, 1170, 290), fill="white", outline="#333", width=3)
        p.emblem(170, 190, 70, "#357a38")
        p.emblem(1070, 190, 70, "#c98a1b")
        p.text(620, 104, m["institution"].upper(), 34, "calibri", bold=True, align="center", field="institution", max_width=740)
        for i, line in enumerate(["A residential school in a fictional district", f"{a['address']['mandal']}, {a['state']}",
                                  "School Website: www.example.test"]):
            p.text(620, 156 + i * 36, line, 25, "calibri", align="center")
        p.draw.rectangle((70, 310, 1170, 1650), fill="white", outline="#333", width=3)
        p.text(620, 322, "Report Card (Annual Examination)", 40, "calibri", align="center")
        x = p.text(360, 378, "Class : ", 30, "calibri")
        x = p.text(x, 378, m["qualification"].removeprefix("Class "), 30, "calibri", field="qualification")
        x = p.text(x + 30, 378, "Section : A    Session : ", 30, "calibri")
        p.text(x, 378, m["year"], 30, "calibri", field="year")
        p.draw.rectangle((70, 425, 1170, 470), fill="#fdbf11", outline="#333", width=2)
        p.text(620, 428, "Student Details", 32, "calibri", bold=True, align="center")
        _pairs(p, 90, 486, [("Admission No", f": {m['registration_number']}", None), ("Student Name", m["student_name"], "student_name"),
                            ("Mother's Name", a["mother_name"], "mother_name"), ("Father's Name", a["father_name"], "father_name"),
                            ("Address", f"{a['address']['village']}, {a['address']['district']}", None)], 28, "calibri", 40, 290)
        _pairs(p, 790, 486, [("Roll No", m["roll_number"], "roll_number"), ("DOB", dmy(a["date_of_birth"], "-"), "date_of_birth"),
                             ("Attendance", f"{rng.randint(165, 210)} / 214", None)], 28, "calibri", 40, 950)
        p.draw.rectangle((70, 710, 1170, 756), fill="#92c353", outline="#333", width=2)
        p.text(620, 714, "Academic Performance : Scholastic Areas (8 Point Scale)", 31, "calibri", align="center")
        rows: list[list[Any]] = [["Subject", "Periodic Test (10)", "Notebook (5)", "Enrichment (5)", "Annual (80)", "Marks (100)", "Grade"]]
        for i, s in enumerate(m["subjects"]):
            small = [min(10, round(s["obtained"] / 10)), min(5, round(s["obtained"] / 20)), min(5, round(s["obtained"] / 20))]
            rows.append([s["subject"], *map(str, small), str(s["obtained"] - sum(small)),
                         (str(s["obtained"]), f"subject_{i + 1}_marks"), _grade(s["obtained"])])
        rows.append(["GRAND TOTAL", "", "", "", (maximum, "maximum_marks"), (total, "marks_obtained"), _grade(m["percentage"])])
        y = _table(p, 70, 756, [310, 155, 130, 140, 125, 130, 110], rows, 48, 24, "calibri")
        x = p.text(90, y + 14, "Percentage : ", 29, "calibri", bold=True)
        p.text(x, y + 14, f"{percent} %", 29, "calibri", bold=True, field="percentage")
        x = p.text(650, y + 14, "Result : ", 29, "calibri", bold=True)
        p.text(x, y + 14, "PROMOTED", 29, "calibri", bold=True, field="result")
        p.draw.rectangle((70, y + 64, 1170, y + 108), fill="#9cc2e5", outline="#333", width=2)
        p.text(620, y + 68, "Co-Scholastic Areas [On A 3-Point (A-C) Grading Scale]", 28, "calibri", align="center")
        _table(p, 70, y + 108, [980, 120], [["Work Education", rng.choice("AB")], ["Art Education", rng.choice("AB")],
                                            ["Health & Physical Education", rng.choice("AB")], ["Discipline", "A"]], 40, 25, "calibri")
        p.text(90, 1450, f"Date : {rng.randint(20, 30)}-04-2026", 28, "calibri")
        p.scribble(470, 1500, 190, 70, rng)
        p.scribble(900, 1500, 190, 70, rng)
        for x, label in ((90, f"Place : {a['address']['mandal']}"), (480, "Class Teacher"), (930, "Principal")):
            p.text(x, 1594, label, 28, "calibri")
        p.watermark(30, size=30)
        return p
    if style == "board_marks_memo":
        for i in range(0, 60, 4):
            p.draw.rectangle((20 + i, 20 + i, 1220 - i, 1734 - i), outline="#7d9273" if i % 8 else "#c6d2bf", width=2)
        for y in range(1330, 1660):
            t = (y - 1330) / 330
            p.draw.line((82, y, 1158, y), fill=(round(250 - 25 * t), round(246 - 12 * t), round(225 - 10 * t)))
        x = p.text(110, 100, "NO.  ", 22, "serif")
        p.text(x, 100, f"SIM/{m['registration_number'][-5:]}", 24, "serif-italic", field="certificate_number")
        p.arc_text(620, 1380, 1190, "Kalpana Board Of Secondary Education", 60, "blackletter", "#222")
        p.emblem(620, 312, 56, "#333")
        p.text(620, 392, "MARKS MEMO OF SECONDARY SCHOOL CERTIFICATE", 27, "serif", bold=True, align="center", field="qualification")
        x = p.text(480, 432, "(CLASS X EXAMINATION) ", 24, "serif", bold=True, align="left")
        p.text(x, 432, m["year"], 24, "serif", bold=True, field="year")
        p.text(380, 494, "ROLL NO.", 24, "serif")
        p.draw.rectangle((510, 480, 790, 536), outline="#222", width=2)
        p.text(650, 492, m["roll_number"], 26, "serif-italic", align="center", field="roll_number")
        p.avatar(990, 400, 150, 190, a["applicant_id"], a["gender"])
        relation = "SON" if a["gender"] == "MALE" else "DAUGHTER"
        items = [("NAME", m["student_name"].upper(), "student_name"), (f"{relation} OF", a["father_name"].upper(), "father_name"),
                 ("MOTHER'S NAME", a["mother_name"].upper(), "mother_name"), ("DATE OF BIRTH", dmy(a["date_of_birth"]), "date_of_birth"),
                 ("APPEARING FROM", m["institution"].upper(), "institution")]
        for i, (label, value, field) in enumerate(items):
            x = p.text(110, 566 + i * 44, label, 23, "serif")
            p.text(x + 28, 564 + i * 44, value, 25, "serif-italic", field=field)
        rows = [["SUBJECT", "MAX. WRITTEN", "MAX. INTERNAL", "MAX. TOTAL", "WRITTEN", "INTERNAL", "TOTAL", "GRADE"]]
        for i, s in enumerate(m["subjects"]):
            internal = min(20, max(8, round(s["obtained"] / 5)))
            rows.append([s["subject"], "80", "20", "100", str(s["obtained"] - internal), str(internal),
                         (str(s["obtained"]), f"subject_{i + 1}_marks"), _grade(s["obtained"])])
        rows.append(["GRAND TOTAL", "", "", (maximum, "maximum_marks"), "", "", (total, "marks_obtained"), _grade(m["percentage"])])
        y = _table(p, 105, 800, [330, 110, 110, 100, 105, 100, 95, 80], rows, 50, 20, "serif")
        x = p.text(110, y + 22, "RESULT :  ", 25, "serif", bold=True)
        p.text(x, y + 22, "PASS", 26, "serif-italic", field="result")
        x = p.text(560, y + 22, "PERCENTAGE :  ", 25, "serif", bold=True)
        p.text(x, y + 22, percent, 26, "serif-italic", field="percentage")
        scale = [["Marks", "Grade"], ["90-100", "A1"], ["80-89", "A2"], ["70-79", "B1"], ["60-69", "B2"], ["50-59", "C1"],
                 ["40-49", "C2"], ["35-39", "D"]]
        _table(p, 105, y + 80, [220, 120], scale, 34, 20, "serif")
        p.stamp(620, 1500, 80)
        for x, label in ((130, "Deputy Secretary (Exam.)"), (900, "Secretary")):
            p.scribble(x, 1555, 200, 64, rng)
            p.text(x + 100, 1628, label, 20, "serif", bold=True, align="center")
        p.watermark(p.height - 54, size=30)
        return p
    blue = style == "university_blue"
    accent = "#1c8ccb" if blue else "#e8b923"
    p.tiled_words(m["institution"].upper(), "#f3efe2" if blue else "#eeeeee", 16, 34)
    p.draw.rectangle((44, 44, 1196, 1690), outline=accent, width=9 if blue else 18)
    if blue:
        for x in (44, 1096):
            for y in (44, 1590):
                for k in range(3):
                    p.draw.rectangle((x + k * 16, y + k * 16, x + 100 - k * 16, y + 100 - k * 16), outline=accent, width=6)
        p.arc_text(620, 1150, 960, m["institution"].upper(), 66, "calibri", "#142a55")
        p.fields["institution"] = [dict(p.texts[-1])]
        p.emblem(620, 312, 62, "#142a55")
        top = 392
        p.text(620, top, "A fictional university created for software testing", 23, "calibri", align="center")
        p.text(620, top + 44, "MARKSHEET", 42, "calibri", bold=True, align="center", fill="#142a55")
    else:
        p.emblem(150, 160, 70, "#8a4b9c")
        p.text(680, 106, m["institution"].upper(), 60, bold=True, align="center", fill="#c62828", field="institution", max_width=900)
        p.text(680, 186, "A fictional university created for software testing", 25, align="center")
        p.text(620, 300, "STATEMENT OF MARKS", 38, bold=True, align="center", underline=True)
        top = 330
    left = [("Name :", m["student_name"].upper(), "student_name"), ("Father's Name :", a["father_name"], "father_name"),
            ("Course :", m["qualification"], "qualification")]
    if not blue:
        left = [("Student's Name :-", m["student_name"], "student_name"), ("Father's Name :-", a["father_name"], "father_name"),
                ("Course :-", m["qualification"], "qualification")]
    family = "calibri" if blue else "serif"
    _pairs(p, 110, top + 120, left, 28, family, 46, 340)
    _pairs(p, 110, top + 258, [("Roll No :", m["roll_number"], "roll_number"), ("Registration No :", m["registration_number"], None)],
           28, family, 46, 340)
    _pairs(p, 720, top + 258, [("Year :", m["year"], "year"), ("Date of Birth :", dmy(a["date_of_birth"]), "date_of_birth")], 28, family, 46, 910)
    p.avatar(990, top + 60, 140, 170, a["applicant_id"], a["gender"])
    rows = [["Subject", "Full Marks", "Pass Marks", "Obtained Marks"]]
    for i, s in enumerate(m["subjects"]):
        subject = s["subject"] if blue else f"{i + 1}.  {s['subject']}"
        rows.append([subject, "100", "40", (str(s["obtained"]), f"subject_{i + 1}_marks")])
    rows.append(["Grand Total", (maximum, "maximum_marks"), "240", (total, "marks_obtained")])
    y = _table(p, 110, top + 380, [500, 160, 160, 200], rows, 62, 27, family, "#eaf4fb" if blue else "#eeeeee")
    x = p.text(110, y + 26, "Overall Percentage : ", 29, family)
    p.text(x, y + 26, f"{percent} %", 29, family, bold=True, field="percentage")
    x = p.text(760, y + 26, "Grade : ", 29, family)
    p.text(x, y + 26, _grade(m["percentage"]), 29, family, bold=True)
    if blue:
        _table(p, 160, y + 90, [240, 170, 170, 170, 170], [["Performance", "EXCELLENT", "VERY GOOD", "GOOD", "PASS"],
               ["Mark Range", "80-100", "60-79", "50-59", "40-49"]], 50, 24, family)
    else:
        p.fake_qr(130, 1450, 140, rng)
    p.stamp(620, 1500, 76)
    for x, label in ((330 if not blue else 130, "Checked By"), (880, "Controller of Examinations")):
        p.scribble(x, 1500, 190, 70, rng)
        p.text(x + 95, 1580, label, 23, family, align="center")
    p.watermark(1634, size=30)
    return p


RENDERERS = {"aadhaar": aadhaar, "income": income, "caste": caste, "marksheet": marksheet}
