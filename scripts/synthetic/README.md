# Synthetic documents

Creates 500 fictional documents for training and testing: 100 Aadhaar-style cards, 100 income certificates, 100 community (caste) certificates and 100 marksheets, for 100 fictional applicants, plus 25 zerox (black-and-white) copies of each type. Each applicant has one of each, so details can be compared between documents. It also creates invented signatures and signed declaration pages: see "Signatures". It also makes edited copies of the documents and pairs of names: see "Tampered documents" and "Name pairs".

**None of these files is an official document.** Every page has a red `SYNTHETIC — NOT VALID` banner and marks across the page. This can't be switched off.

## Create the set again

The finished set is already in `05_Test_Data/synthetic_documents/`. You only need this after changing `config.json` or the drawing code. From the project folder in PowerShell, with Python 3.11 or newer:

```powershell
py -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
backend\.venv\Scripts\python scripts\synthetic\generate.py --replace
```

It takes about 12 minutes and checks itself at the end. To make only the signatures again, run `signatures.py --replace` instead; it leaves the 500 documents alone. `tampering.py --replace` does the same for the tampered documents and the name pairs. To check an existing set:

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
| `tampering/` | See "Tampered documents" below. |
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

For testing the signature check (step 8 of the team's testing). All are invented and drawn by a program from pen strokes, a different style for each applicant.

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

## Tampered documents

For testing tampering detection (step 7 of the team's testing). `tampering/` holds 400 JPG files, `tamper_001.jpg` to `tamper_400.jpg`: 200 edited documents and an untouched twin of each. Two documents of every applicant were used, with the same text and layout as in the main folders.

| Type | Files | What was done |
|---|---|---|
| `changed_text` | 50 | A name, date, income or mark was typed over, with the same or another font |
| `copy_move` | 50 | A digit, seal or signature was copied from one place to another on the same page |
| `pasted_from_other` | 50 | A photo, signature or text was pasted in from another applicant's document |
| `erased` | 50 | A value was covered with paper colour or blurred |

A twin has the same scan noise, first saving and last saving. Only the edited area is different, so file size, quality and format can't give the answer away. File numbers are in random order. The last saving is `high_quality` (91 of the 200 pairs), `lower_quality` (29), `messaging_app` (40: made smaller and compressed) or `zerox` (40).

`ground_truth/tampering.csv` has the answers: `tampered` (yes or no), `type`, `method`, `field`, `original_text`, `shown_text`, `area` (the edited part, `left top right bottom` in pixels), `copied_from_area`, `finish`, and the name of the twin. `tampering.json` adds exact corners, JPEG qualities and checksums.

Rules for a fair test:

- Give the method the picture only. Never compare a file with its twin while detecting; real uploads have no twin.
- Report how many edited files were found, how many untouched files were wrongly flagged, and whether the right area was marked. Give each type and each `finish` separately.
- 140 edited files are for training, 30 for validation and 30 for testing, by the applicant split.

A simple trial shows this is hard. Error level analysis with one fixed quality of 90 did no better than guessing on whole pages. Trying the qualities 70 to 88 and keeping the best fit gave an area under the ROC curve of 0.75 on `high_quality` files (0.5 is guessing, 1.0 is perfect). It stayed at about 0.5 on `lower_quality`, `messaging_app` and `zerox` files. The trial used all 200 pairs and was not tuned.

The marks across the page run on over each edit, so they don't show where it is. Edits were made by a program: good results don't prove that real forgeries would be found.

## Name pairs

For testing name matching between documents (step 6). `ground_truth/name_pairs.csv` has 400 rows: two names, `difference` and `expected`. Compare `name_1` with `name_2` and check the result against `expected`. `difference` is only for the report; a method must not use it.

| `difference` | Rows | `expected` | Example |
|---|---|---|---|
| `same` (capitals, spaces, title) | 40 | MATCH | Ragikonda Revathi, RAGIKONDA REVATHI |
| `changed_order` | 60 | MATCH | Maredukona Ravi, Ravi Maredukona |
| `ocr_error` | 100 | MATCH | Gaddivanam Ravi, Gadd1vanam Ravi |
| `initials` | 60 | NEEDS_REVIEW | Tellakaluva Sarala, T. Sarala |
| `spelling` | 40 | NEEDS_REVIEW | Meghamala Anitha, Meghamala Anita |
| `different_given_name` | 60 | MISMATCH | Selayeti Suresh, Selayeti Mahesh |
| `different_surname` | 40 | MISMATCH | Ragikonda Lokesh, Tellakaluva Lokesh |

280 rows are for training or choosing limits, 60 for validation, 60 for testing. With limits chosen on the training rows, a single similarity score gave the expected answer on 53% (Levenshtein), 63% (Jaro-Winkler) and 70% (token sort) of the test rows. Extra rules for initials and for comparing surname and given name separately are needed.

`expected` for `spelling` and `initials` is this project's choice: an officer looks at them.

## What is fictional

- Surnames, villages, mandals, schools, the board and the universities are invented. District, State, tribe and community names are real public names.
- Aadhaar-style numbers start with `0000` and have a wrong check digit, so none can be a real number.
- Photos are cartoons. Emblems, stamps, signatures, barcodes and QR codes are placeholders and carry no data.
- The samples the owner supplied were used for layout only. Nothing from them is stored here.

## Limits

Good results on these files don't prove good results on real documents. Real ones have other printing, paper, stamps, handwriting and layouts, and no red marks. Report them as results on synthetic data. These files can't show that a real document is genuine.

The fonts in `fonts/` are free to redistribute; their licences are beside them.
