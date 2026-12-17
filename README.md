# SIH26239 – AI-Powered Scholarship Document Intelligence and Fellowship Management System

A collaborative dataset and documentation repository for the SIH26239 project under the Ministry of Tribal Affairs (MoTA).

## Project purpose

This repository organizes scheme-specific information, eligibility rules, document requirements, application workflows, financial benefits, and synthetic test cases to support development and evaluation of an AI-assisted scholarship document intelligence system.

The system is intended to assist students and authorized officers. AI outputs are advisory; final application decisions remain with authorized human officers.

## Repository structure

```text
SIH26239-Scholarship-Platform/
├── 01_Scheme_Data/
│   ├── 01_Pre_Matric/
│   ├── 02_Post_Matric/
│   ├── 03_Top_Class/
│   ├── 04_National_Fellowship_ST/
│   └── 05_Other_Assigned_Scheme/
├── 02_Common_Data/
├── 03_AI_Dataset/
├── 04_Rules_Engine/
├── 05_Test_Data/
├── README.md
└── DATA_DICTIONARY.xlsx
```

Each scheme folder is intended to contain:

1. `01_Official_Documents/`
2. `02_Extracted_Data/`
3. `03_Eligibility_and_Rules/`
4. `04_Document_Requirements/`
5. `05_Application_Workflow/`
6. `06_Financial_Benefits/`
7. `07_Test_Cases/`

## Collaboration workflow

- Work only in your assigned scheme or module folder.
- Create a separate branch for substantial changes.
- Use clear commit messages.
- Open a Pull Request to propose changes to `main`.
- Include source references and the applicable academic year/guideline version when adding scheme rules.
- Do not overwrite another member's work; pull the latest changes before editing.

## Data and privacy rules

**Never commit real student personal data.** Do not upload real Aadhaar numbers or scans, certificates containing personal information, bank details, phone numbers, addresses, passwords, API keys, or other sensitive information.

Use synthetic student records and dummy documents for development and testing. Check PDFs, spreadsheets, images, and metadata for personal information before committing.

## Source and versioning policy

- Prefer official MoTA, State Government, NSP, and other competent government sources.
- Record the source URL, document title/date, relevant page or section, and applicable academic year.
- Keep Central scheme rules separate from State-specific implementation rules.
- Do not treat an old guideline as current without verifying continuation or amendments.
- Clearly label assumptions and prototype-only thresholds.

## Prototype limitations

- No real scholarship sanction or money transfer is performed by this project.
- No live PFMS, treasury, bank, NSP, or government officer integration is implied unless separately implemented and authorized.
- OCR and AI checks do not authenticate the genuineness of government-issued certificates.
- Human officer verification is required for final decisions.

## Project identifier

SIH26239 – Ministry of Tribal Affairs (MoTA)
