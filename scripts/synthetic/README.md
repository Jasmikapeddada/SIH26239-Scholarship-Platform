# Synthetic documents

Creates 500 fictional documents for training and testing: 100 Aadhaar-style cards, 100 income certificates, 100 community (caste) certificates and 100 marksheets, for 100 fictional applicants, plus 25 zerox (black-and-white) copies of each type. Each applicant has one of each, so details can be compared between documents. It also creates invented signatures and signed declaration pages: see "Signatures".

**None of these files is an official document.** Every page has a red `SYNTHETIC — NOT VALID` banner and marks across the page. This can't be switched off.

## Create the set again

The finished set is already in `05_Test_Data/synthetic_documents/`. You only need this after changing `config.json` or the drawing code. From the project folder in PowerShell, with Python 3.11 or newer:

```powershell
py -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
backend\.venv\Scripts\python scripts\synthetic\generate.py --replace
```

It takes about 8 minutes and checks itself at the end. To make only the signatures again, run `signatures.py --replace` instead; it leaves the 500 documents alone. To check an existing set:

```powershell
backend\.venv\Scripts\python scripts\synthetic\validate.py
```

The same settings, seed and library versions give the same files. Another Pillow version can change the image bytes, but not the applicants or the answers.

## What is in `05_Test_Data/synthetic_documents/`

| Folder or file | Content |
|---|---|
| `aadhaar/`, `income/`, `caste/`, `marksheet/` | 100 files each: 30 `.jpg`, 20 `.jpeg`, 25 `.png`, 25 `.pdf`. The same number in each folder is the same applicant. Also 25 zerox copies each, named after their original: `income_012_zerox.pdf` is a copy of document `income_012`. |
| `ground_truth/documents.csv` | One row per file: layout, effect, applicant, scenario, split. Opens in Excel. |
| `ground_truth/documents.json` | The same list with checksums, sizes and the exact values of each effect. |
| `ground_truth/annotations.jsonl` | For each file, the correct value and position of every field, and all printed text. |
| `ground_truth/applicants.json` | The 100 fictional applicants. |
| `ground_truth/expected_outcomes.json` | What a correct system should find for each applicant, and the results of the project's own rules. |
| `ground_truth/summary.json` | Counts and settings. |
| `signatures/`, `signed_declarations/` | See "Signatures" below. |
| `splits/` | 70 applicants for training, 15 for validation, 15 for testing. All documents of an applicant are in the same split. |

## Layouts

| Type | Layouts |
|---|---|
| Aadhaar | Long letter, card front, card back, both sides. Telugu and English. |
| Income | Andhra Pradesh and Telangana service-centre forms, and a plain Tahsildar office form |
| Caste | Andhra Pradesh community, nativity and date of birth form; Telangana community and date of birth form; central Scheduled Tribe form |
| Marksheet | School report card (Pre-Matric), board marks memo (Post-Matric), two university layouts (NFST) |

The owner's sample caste certificate is for a Backward Class. The Scheduled Tribe wording follows the published central form and the Andhra Pradesh form in G.O.Ms.No.5 of 08-08-2014. No Scheduled Tribe certificate issued by a service centre was available to compare with.

## Effects

Clean, rotation (small angles and 90, 180, 270 degrees), tilt (photographed at an angle), blur, noise, bad lighting, shadow, heavy JPEG compression, photocopy, low resolution, and several together. Three documents are unreadable on purpose.

A few of the 100 files of each type also have a light grey `photocopy` effect. The `_zerox` files are the real black-and-white copies: normal, faded, dark, or a copy of a copy, with toner spots, streaks and a dark paper edge. A zerox is made from a flat page, so it can be easier to read than its colour original. Its problems are the same as the original's, and it is in the same split.

## Planned problem cases

55 applicants have no problem. The others have one each: income above the limit (8), exactly at the limit (4), income certificate older than a year (5), different name on the marksheet (6), initials instead of the full name (5), different birth date on the caste certificate (5), community that is not a Scheduled Tribe (4), marks that don't add up (3), PG marks below 55% (2), unreadable document (3). `validate.py` fails if a planned problem is missing from the data or appears where it was not planned.

A missing, duplicate or wrong document needs no file of its own: leave a slot empty, or upload a file twice or into the wrong slot.

## Signatures

For testing the signature check (step 7, `07_Document_Authenticity/Signature_Verification`). All are invented and drawn by a program from pen strokes, a different style for each applicant.

`signatures/SIM-APP-0001/` and so on hold 16 pictures per applicant, 1,600 in all:

| File | Meaning |
|---|---|
| `reference_01` to `05` | The samples the student gave at registration |
| `genuine_01` to `05` | The same person signing again later, with natural differences |
| `forged_01` to `05` | Someone else imitating the signature, from rough to practised |
| `copied_01` | One of the reference signatures cut and pasted onto other paper |

Every picture is 600 x 280 pixels. **Use only the top 236 rows.** The red strip below holds the synthetic label and is the same on all of them.

`signed_declarations/` holds 100 one-page declarations, one per applicant, for testing that the signature is found and cut out first: 48 genuine, 29 forged, 11 signed by another applicant, 6 pasted copies, 6 not signed. 20 are zerox copies; others are rotated, tilted, blurred and so on. It is an invented form of this project, not a scheme document.

The answers are in `ground_truth/`:

| File | Content |
|---|---|
| `signature_tests.csv` | 1,600 questions: compare `test_file` with the five references of `applicant_id`. `should_match` is `yes`, `no` or `flag_as_copy`. `other_person` means another applicant's genuine signature. |
| `signature_pairs.csv` | The same questions as 7,500 pairs of pictures with `same_person` 1 or 0, for training and testing a Siamese network. Pasted copies are left out. |
| `signed_declarations.csv` | One row per page: the answer, and where the signature is (`left top right bottom` in pixels). |
| `signed_declarations.json` | The same with exact corners and effects. |
| `signatures.csv`, `signatures_summary.json` | All pictures with checksums, and the counts |

How to test: train only on rows with split `train`, choose the threshold on `validation`, then run `test` once. Report the share of forgeries accepted, the share of genuine signatures refused, and the equal error rate, with `forged` and `other_person` separately. The file names give the answer away, so a method must never read them.

A simple comparison of stroke directions, tried once, had an equal error rate of about 20% on the imitations and 1% on other people's signatures. So the set is neither trivial nor impossible.

These are computer-drawn, in English letters only. Their "forgeries" follow our own formula, so a good result shows that the code works, **not** that it catches real forgers. Use public sets of real signatures (CEDAR, BHSig260) for that.

## What is fictional

- Surnames, villages, mandals, schools, the board and the universities are invented. District, State, tribe and community names are real public names.
- Aadhaar-style numbers start with `0000` and have a wrong check digit, so none can be a real number.
- Photos are cartoons. Emblems, stamps, signatures, barcodes and QR codes are placeholders and carry no data.
- The samples the owner supplied were used for layout only. Nothing from them is stored here.

## Limits

Good results on these files don't prove good results on real documents. Real ones have other printing, paper, stamps, handwriting and layouts, and no red marks. Report them as results on synthetic data. These files can't show that a real document is genuine.

The fonts in `fonts/` are free to redistribute; their licences are beside them.
