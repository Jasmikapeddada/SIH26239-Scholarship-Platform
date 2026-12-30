# SIH26239 — Reference Analysis (Phase 0)

> **Status:** Phase 0 deliverable — what was actually inspected (27 December 2026), what each source contributes, and what could not be inspected. Facts marked `[Observed]` were directly verified; `[Official]` refers to government-issued material; `[Proposed]` marks design conclusions.

---

## 1. Sources inspected

| # | Source | Location | Extent inspected |
|---|---|---|---|
| R1 | Complete Project Knowledge Base (19 Dec 2026) | `C:\Users\jasmi\Downloads\SIH26239_Complete_Project_Knowledge_Base.docx` | Full text (483 paragraphs, ~46k characters) |
| R2 | GitHub repository clone | `D:\Final year project\Scholarship Project\SIH26239-Scholarship-Platform` | Full file tree (105 files), git log, README, all scheme JSON/MD/CSV summaries and key files |
| R3 | Local staging copy (`ProjectFolder`) | `D:\Final year project\Scholarship Project\ProjectFolder` | Full file tree (36 files); compared with R2 |
| R4 | Supported documents | `D:\Final year project\Scholarship Project\Supported Dcouments` | Abstract PDF, Review 0 deck PDF (11 slides), Review 0 script + HOD question bank PDF (24 pages, partially read), two architecture PNGs viewed |
| R5 | Screen recording 1 — CAP | `C:\Users\jasmi\Videos\Screen Recordings\Screen Recording 2026-12-27 112652.mp4` | Whole timeline sampled every 5 s (32 frames); key frames read at full resolution |
| R6 | Screen recording 2 — Jnanabhumi | `C:\Users\jasmi\Videos\Screen Recordings\Screen Recording 2026-12-27 113634.mp4` | Whole timeline sampled every 5 s (34 frames); key frames read at full resolution |
| R7 | NFST synthetic pilot dataset | `C:\Users\jasmi\Downloads\SIH26239_NFST_Synthetic_Pilot_100_Applicants` | README, requirements, generator source, ground-truth samples, splits, dataset summary, one document image |
| R8 | Andhra Pradesh UDISE+ 2025-26 files | `C:\Users\jasmi\Downloads\profile_data_*`, `enrolment_data_*`, `DSP_Schema_V2.pdf` | CSV headers and row counts only (quick check, not full analysis) |

**Not available / not inspected:** standalone JVD screenshots; any reference recordings other than R5/R6; official Top Class and NOS guideline documents; full page-by-page reading of every official PDF (extracted research files were used); no existing application code exists.

---

## 2. Knowledge base (R1) — key points

`[Observed]` The knowledge base is a working project memory (not an official document) and repeatedly warns to separate official facts, team decisions, proposals and unverified items. Key contents:

- **Identity:** SIH26239, MoTA; final-year B.Tech CSE project at JNTU-GV; four-member team; HOD accepted the problem statement after the earlier project (ResQ Campus) was rejected for insufficient depth.
- **Scheme scope decision:** all five MoTA schemes in scope; **priority for deeper implementation: Post-Matric, Top Class, NFST**. Pre-Matric and National Overseas Scholarship remain in scope.
- **Positioning:** independent prototype support layer; no replacement for NSP/State portals/PFMS/banks; synthetic data and simulated financial processing only.
- **AI boundaries:** rule-based validation is deterministic and not “AI”; AI covers classification, OCR-assisted extraction and similarity-assisted comparison; AI never approves/rejects; OCR cannot authenticate certificates.
- **Pipeline:** OpenCV preprocessing → TF-IDF + Linear SVM classification baseline → PaddleOCR (Tesseract optional benchmark) → regex + spaCy NER extraction → Levenshtein/Jaro-Winkler comparison → rule engine → explainable report → human review.
- **Officer mapping:** institution ID alone is insufficient; needs active officer authorisation/assignment records; Pre-Matric/Post-Matric routed using domicile State; NFST uses university authorisation (Nodal Officer + Verification Officer, multiple users allowed with valid authorisation); NOS is Ministry-managed, not a district/State chain; do not force one hierarchy on all schemes.
- **Institution eligibility:** separate scheme-specific registries with academic year and provenance; UDISE+/AISHE listing alone does not prove scholarship eligibility; non-government Post-Matric institutions need domicile-State empanelment; Top Class needs scheme-specific notified institution/course list.
- **UDISE+ AP 2025-26:** 60,843 Profile-1 and Profile-2 rows; Enrollment-1 360,101 rows; Enrollment-2 448,431 rows; 26 districts; Profile-1 contains **pseudocode**, not school name/UDISE code; 7,234 schools with positive ST Class IX enrolment and 6,554 with Class X (initial count); counts do not prove recognition/eligibility.
- **Statuses:** application statuses and payment statuses are conceptually separate (current restatement in knowledge base lists “Approved” and payment statuses; our design keeps them as separate fields).
- **Security:** RBAC, server-side validation, safe file handling, audit logs, no real Aadhaar/bank/OTP/biometrics, no secrets in Git.
- **Open items listed in R1:** Pre-Matric guideline continuation for 2026-27; Top Class list/rules; NFST/NOS details; AP State officer designations; pseudocode mapping; actual officer onboarding; repository consistency; stack/team plan finalization; labelled dataset/evaluation protocol.

---

## 3. Repository and staging copy (R2, R3)

### 3.1 GitHub clone (R2)

`[Observed]` Branch `main`, clean working tree, 105 files (excluding `.git`), most recent commit `6753e88 Add files via upload`; remote `origin` points to the GitHub repository.

| Folder | Files | Status |
|---|---|---|
| `README.md` | 1 | Describes intended structure for five schemes + common folders + `DATA_DICTIONARY.xlsx` |
| `01_Scheme_Data/01_Pre_Matric/` | 36 | Full package: 9 official PDFs/XLSX; `scheme_profile.json`, `scheme_summary.md`, `source_reference.csv`; `eligibility_rules.json` (16 rules PM001–PM016 + conditional disability benefit + decision logic), `renewal_rules.json` (10 rules PMR001–PMR010), `exceptions.md`; `required_documents.json`, `document_extraction_fields.json`, `document_validation_rules.json`; `fresh_application.md`, `renewal_process.md`, `officer_responsibilities.csv`, `application_flowchart.mmd`; financial files (`scholarship_amounts.csv`, `payment_rules.json`, `funding_pattern.json`); 4 test-case JSONs (30 cases total); `08_Institution_Eligibility` (rules, header-only `school_registry.csv`, sources, workflow) |
| `01_Scheme_Data/02_Post_Matric/` | 33 | 5 official PDFs/XLSX; compact `scheme_profile.json`/`scheme_summary.md`; prose-level `eligibility_rules.json` (10 condition strings, not machine rules), `renewal_rules.json` (9 condition strings); 4 document requirement files; workflow files (short MDs, 5-row CSV, Mermaid); financial JSON/CSV; 4 test-case JSONs (21 cases); institution eligibility rules + header-only institution/course/empanelment CSVs + sources |
| `01_Scheme_Data/05_NFST/` | 32 | 8 official PDFs incl. `Revised_Scheme_Guidelines_NFST.pdf`; structured `scheme_profile.json`; `eligibility_rules.json` (16 rules NF001–NF016), `renewal_rules.json` (10 rules NFR001–NFR010); 3 document requirement JSONs; workflow files (fresh, renewal, officer CSV, flowchart); financial files; 4 test-case JSONs (27 cases); institution eligibility rules + source CSV |

**Absent from the clone (but described in README or required by the project brief):**

- `01_Scheme_Data/03_Top_Class/` — no research at all.
- `01_Scheme_Data/04_National_Fellowship_ST/` — NFST exists under `05_NFST/`, so folder naming differs from README.
- `01_Scheme_Data/05_Other_Assigned_Scheme/` — NOS research absent.
- `02_Common_Data/`, `03_AI_Dataset/`, `04_Rules_Engine/`, `05_Test_Data/`, `DATA_DICTIONARY.xlsx`.

**Data-quality observations in R2:**

- Post-Matric research is much thinner than Pre-Matric/NFST: no rule IDs, operators, expected values, severity/source fields in the eligibility JSON; institution registries are header-only; test cases are informal inputs without full ground-truth records. It must be normalized against the official guideline before seeding the rules engine (no invented values).
- `01_Pre_Matric/05_Application_Workflow/application_flowchart.mmd` and the `README.txt`/JSON files of Pre-Matric contain escaped Markdown (`\#`, `\-`) from text extraction; content is readable but cleanup is advisable when converting to app data.
- Mermaid flowchart for Pre-Matric uses `Class X` renewal loop, includes AI processing and institute/district/state/authority stages; Post-Matric and NFST flowcharts exist.
- NFST profile records a real discrepancy `[Pending verification]`: portal mentions 55% PG marks and a DOB cut-off (on/after 1 July 1990), while the revised guidelines state no minimum PG percentage and max age 36 as on 1 August; contingency amounts are UGC reference amounts, not printed in the guidelines. NFST rules encode NF003 (PG ≥ 55) as `conditional`/`manual_review` and NF016 (income) as `not_evaluated`.
- Scheme IDs in research: `MOTA_PRE_MATRIC_ST`, `MOTA_POST_MATRIC_ST`, `MOTA_NFST_ST`.

### 3.2 Staging copy (R3)

`[Observed]` `ProjectFolder/` is a partial, older local copy: **36 files only** — the complete Pre-Matric package and only the official-document PDFs/XLSX of Post-Matric. All other scheme folders and `02_Common_Data`, `03_AI_Dataset`, `04_Rules_Engine`, `05_Test_Data` directories exist but are empty; `01_Pre_Matric/05_Application_Workflow/application_flowchart.mmd` is 0 bytes. The canonical complete repository is therefore the GitHub clone (R2). Phase 0 docs are being created in R2 and mirrored into `ProjectFolder/docs/`.

---

## 4. Supported documents (R4)

- **Abstract** `[Observed]`: title “AI-Enabled Scholarship and Fellowship Management System for Scheduled Tribes”; lists the five schemes (Pre-Matric, Post-Matric, Top Class as “National Scholarship Scheme for Higher Education of ST Students (Top Class)”, NFST, NOS); describes document intelligence, rules engine, explainable report, officer workflow, tracking, simulated payments; team and guide names.
- **Review 0 presentation (11 slides)** `[Observed]`: motivation, problem identification, abstract, objectives, 5-stage architecture (Student → AI processing → Rules/validation/report → Officers → Outcome/tracking), five modules, scope/outcomes, challenges/next steps, conclusion with “AI assists verification; authorised officers retain final decision-making responsibility”.
- **Review 0 script + HOD question bank (24 pages)** `[Observed — partially read]`: rehearsal script and answers; confirms current snapshot (research files for Pre-Matric/Post-Matric, UDISE+ inspected, pipeline not built), priority schemes, config-driven officer chains and fictional officer accounts, proposed stack (React or Next.js, FastAPI, PostgreSQL, AI worker queue, Docker, GitHub).
- **Architecture diagrams** `[Observed]`: `Complete System Architecture.png` shows modules (Student Management, Document Intelligence AI pipeline, Rule-Based Validation, Officer Verification, Administration & Monitoring, Security & Controls) and data/storage; `Simplified Architecture.png` shows student → form → upload → AI verification → completeness/eligibility → officer review → correction loop → selection/sanction → simulated payment → tracking.

---

## 5. Screen recording 1 — CAP (seniors’ project) `[Observed]`

**What it is:** A screen recording of the **Centralized Academic Platform (CAP)** website built by college seniors (JNTU-GV College of Engineering Vizianagaram portal). Duration ~156 s, 1848×928, 30 fps; sampled every 5 s.

**Timeline observed:**

- **0–45 s — landing page:** warm cream/parchment background; top navigation with institutional logo, links (Departments, Administration, Academics, Campus Life, Verify, More), “Download App” and dark “Log In” pill; large serif display title “Centralized Academic Platform” with decorative italic emphasis in the second word; pill CTA buttons “Access Portal” / “View Results”; hero collage of campus-related cards; “System Overview” dark section; feature blocks (“Automatic Every Approval” [sic], “See Everything, Instantly”, stats, events cards); “Secure from the start.” and “...and so much more!”.
- **50–70 s — account type selection:** “Choose Your Account Type” with three role cards (Student / Faculty / HOD), each with icon, short description, and muted visual state; “Choose Your Role” header remains consistent.
- **75–85 s — student login:** centred white card with roll number field, password field with visibility toggle, remember-me, “Forgot Password?”, dark blue “Sign In” pill button, “Back to role page” link, footer with copyright.
- **90–105 s — student dashboard:** top bar with logo, global search, notification bell, user avatar/name; left sidebar (Dashboard, Profile, Academic, Attendance, Subjects, Courses, Exams, Marks, Results, Hot Topics, No Dues/Clearance, Clubs, Clubs & Organizations, Certificates, Letters, Payments, Condonation, Detention/Re-reg, Applications, Chats, Announcements, Feedback, Settings); content shows profile header card (photo, name, branch, degree, academic year, CGPA/marks/credits stat tiles), ID card panel, quick actions, personal info grid; later frames show tabs/sections (Dashboard/Attendance/Marks/Results), attendance donut, marks table with status badges (e.g., “Approved” in green), events/clubs and organisations cards, letters/payments panels.
- **110–155 s — more sections:** attendance table with progress bars and per-subject badges; results table (subjects, credits, marks, percentage, status); clubs cards; “No Dues / Clearance”, certificates, letters, payments/payment history, condonation, chats/helpdesk, announcements, feedback, settings; consistent sidebar and top bar throughout.

**UI/UX patterns worth adopting `[Proposed]`:**

1. Strong, calm visual identity with a distinctive serif display face for public hero moments paired with a clean sans-serif for app UI.
2. Role-card selection pattern on the login entry page; clearly separated student vs officer entry points.
3. App shell = persistent left sidebar + top bar (breadcrumbs, search, notifications, user menu) + scrollable content; works for officer/admin dense workflows.
4. Rounded cards, soft neutral surfaces, dark navy/ink accents, restrained green/amber/red status badges.
5. Dashboard summary tiles (stat + label + icon), quick-action cards, clear section headings, and tables with inline progress bars/badges.
6. Consistent empty/placeholder and section hierarchy; “letters/certificates/payments” style grouped sub-navigation can inspire the student’s application/sanction/document sections.

**What not to do:** do not copy CAP branding, name, logo, layout pixel-for-pixel, student photographs/personal data shown in the video, or unrelated features (attendance, marks, clubs, chats, condonation) that do not belong to a scholarship platform. Do not use huge hero images that push core tasks below the fold on portal pages.

---

## 6. Screen recording 2 — Andhra Pradesh Jnanabhumi portal `[Observed]` `[Official]`

**What it is:** A screen recording of the Government of Andhra Pradesh **Jnanabhumi** scholarship portal (post-matric RTF/MTF services), duration ~169 s, 1852×928, 30 fps; sampled every 5 s. The recording contains a real student’s personal details and, in some frames, an unrelated WhatsApp window; **none of that personal content is copied into this project or its datasets.**

**Timeline observed:**

- **0–15 s — public landing page:** green/white Government of Andhra Pradesh header with emblem; top navigation (Home, Registration Forms, Downloads, Contact Us, English/తెలుగు); hero carousel with quotes, “Other State Student Registration”, “Login for Nivas”; “Latest Notifications” list.
- **20–35 s — service tabs/accordion:** tabs for “Post Matric Scholarships (RTF/MTF)”, “Ambedkar Overseas Vidya Nidhi (AOVN)”, “Residential Schools & Hostels”, “University/Board Online Affiliations”; side buttons “About Scheme / About Eligibility / How to Apply / Government Orders” with scrollable explanatory panel; footer “Related Links”, “Get in Touch” contact block, embedded map.
- **40–45 s — login dialog:** modal with “Login” title, user name, password, captcha (the recording shows a failed/invalid login state), green “Sign In” button.
- **45–75 s — student dashboard:** year tabs (e.g., 2024-25, 2023-24); “Services Request” cards with icon + title + Completed/Pending/Count/Amount sub-labels: Total Students Registered, Principal OTA, DD Verification, RTF Released Students, MTF Released Students, Renewals Admissions, etc.; “Scholarship Details” section with two action cards (know your student kit using Aadhaar; view/print scholarship details).
- **90–125 s — “View / Print Scholarship Application Status”:** “Government of Andhra Pradesh · JnanaBhumi Portal · Status of Application for RTF Scheme”; **Scholarship History** table (columns: Application ID, Status & College, Course & Year, Amount Released (MTF/RTF); multiple years/rows, e.g., released, OTA completed at district officer); **Personal Details** (applicant ID, name, father/mother/guardian name, masked Aadhaar (only last digits visible; not reproduced here), DOB, gender, religion, caste/sub-caste, mother tongue/nationality, mobile, SSC details); **Admission Details** (college code/name/address, university, admission number, date of admission, admission category, course/group, year of study, section, second language, physically challenged status, CET details); **Scholarship Details** (secretariat, department, scholarship type, fresh/renewal, district officer, ward/village secretariat); **Caste Certificate Details** (Mee Seva number, caste, approved date, mandal, district, MRO name); **Ration/Income Certificate Details** (Mee Seva number, total income, approved date, etc.); **Bank Account Details** and payment status “Credit to student account / Transaction is successful …” with receipt link.
- **130–160 s — guidance modals:** “Instructions” popup with navy section headers and rules on types of scholarships, general instructions (complete information, correct details, valid mobile number, required characters, declaration), required documents (fee receipts, certificates, Aadhaar, bank passbook, passport photo, etc.), formats/affidavits, “Fresh & Renewal Conditions” and “Rules for Renewal of Scholarship”, bank details, checklist, final conditions. Some sections are accordions with warning icons.
- **165 s — return to landing page.**

**Functional lessons for our platform `[Proposed]`:**

1. Student tracking should present one clear page combining **application history across years/terms**, personal/academic/admission/institution details, certificate references, bank/payment status and remarks — our version should split this into readable sections with masked identifiers and explicit “simulated” labels for payments.
2. Separate clearly: **application status** (submitted/OTA/DD verification/released) and **payment status** (credited, transaction reference). Our schema must keep them independent.
3. “Check eligibility / required documents / how to apply” guidance is important to students before starting; include scheme-specific document checklists and condition explanations.
4. Show year/session tabs and a timeline of statuses with dates; support old records read-only.
5. Keep institutional capture fields (college code, university, course/group, admission date/category, CET details) aligned with the scheme rules; for our prototype, collect only what each scheme requires.
6. Avoid reproducing the official AP government visual identity, emblem, or personal data shown; our UI must be clearly an academic prototype with its own identity and disclaimer.

---

## 7. Synthetic NFST dataset (R7) — verified facts and defect

`[Observed]` Path: `C:\Users\jasmi\Downloads\SIH26239_NFST_Synthetic_Pilot_100_Applicants\SIH26239_NFST_Synthetic_Pilot` (809 files).

- `README.md`, `requirements.txt` (Pillow, pandas), `scripts/generate_dataset.py` (~10 KB), 8 template PNGs (not blank—generated sample/template images), 790 PNG documents, ground truth (`applicant_records.json`, `applicant_records.csv`, `document_manifest.json`, `field_annotations.json`), splits (`train_applicants.txt` 70, `validation_applicants.txt` 15, `test_applicants.txt` 15), `dataset/dataset_summary.json`.
- **Applicants:** 100 fictional IDs `NFST-0001`…`NFST-0100`; names built from fictional first names + words like Sample/Demo/Fiction/Test; synthetic identifiers `SIM-ID-000001`; certificate/OTR/roll numbers prefixed `SIM-`; institutions/courses/authorities explicitly fictional.
- **Document classes (8):** `identity_document`, `date_of_birth_proof`, `st_caste_certificate`, `pg_marksheet`, `admission_certificate`, `qualifying_test_certificate`, `photograph`, `nsp_otr`.
- **Images:** 850×1200 RGB PNG; generic layout; header “SCHOLARSHIP DATASET • TRAINING SAMPLE”; red box “SYNTHETIC — NOT VALID / Fictional data for software testing only. Not an official certificate.”; pale “SYNTHETIC SAMPLE” watermark; fields rendered as label/value rows; photo is a text placeholder (“NO REAL PERSON IMAGE — PLACEHOLDER ONLY”).
- **Splits:** applicant-level 70/15/15, assigned by shuffled applicant index before any augmentation. Cross-tab: train = 53 eligible, 7 mismatched, 5 ineligible, 5 incomplete; validation = 8 eligible, 2 mismatched, 3 ineligible, 2 incomplete; test = 9 eligible, 1 mismatched, 2 ineligible, 3 incomplete.
- **Scenarios:** 70 “eligible”, 10 “ineligible”, 10 “incomplete” (OTR file omitted, manifest status `missing`), 10 “mismatched” (PG marksheet `student_name` replaced by “Different Fictional Name”).
- **Generator claims vs actual data (defect):** README says the ineligible cohort has “values to test against your own documented prototype rule” using the percentage field. However, `generate_dataset.py` draws `percentage_or_cgpa = round(rng.uniform(55, 92), 2)` for **every** applicant and applies no scenario-specific change for “ineligible”.
  - Verified ranges: eligible 55.03–91.88 (mean 72.71); ineligible 56.10–90.79 (mean 71.33); incomplete 71.12–91.06; mismatched 56.02–81.73. **No applicant is below 55%** and the ineligible cohort is statistically indistinguishable from the eligible cohort on every field.
  - Only “incomplete” (missing OTR) and “mismatched” (name on PG marksheet) are actually encoded in the data. The “ineligible” scenario label is not backed by ground-truth data.
  - This must be fixed in Phase 7 (scenario-specific generated values consistent with a documented prototype rule) before using the dataset to evaluate ineligibility rules; the defect does not affect classification/OCR/extraction experiments on clean images but invalidates any ineligible-rule evaluation.
- **Other limitations:** only clean, unrotated, high-contrast PNGs are generated; no image-quality augmentation, no scanned/PDF samples, no blur/skew/noise despite the README’s future split note; no ground-truth “expected rule outcomes” file beyond applicant fields/scenario labels; the dataset is not in the repository yet.

---

## 8. AP UDISE+ 2025-26 files (R8) — quick check only

`[Observed]` In Downloads:

| File | Rows | Columns | Header highlights |
|---|---|---|---|
| `profile_data_1_ANDHRA PRADESH_2025-26/28_prof1.csv` | 60,843 | 49 | `pseudocode, state, district, block, rural_urban, school_category, school_type, lowclass, highclass, management (spelled managment), medium_instr*, aff_board_sec, aff_board_hsec, ...` — **no school name/UDISE code** |
| `profile_data_2_ANDHRA PRADESH_2025-26/28_prof2.csv` | 60,843 | 17 | `pseudocode, balavatika_located_yn, ... grants_expenditure` |
| `enrolment_data_1_ANDHRA PRADESH_2025-26/28_enr1.csv` | 360,101 | 42 | `pseudocode, item_group, item_id, cpp_b/g/t, c1_b/g/t … c12_b/g/t` |
| `enrolment_data_2_ANDHRA PRADESH_2025-26/28_enr2.csv` | 448,431 | 42 | same structure |
| `DSP_Schema_V2.pdf` | — | — | schema reference (not read in detail) |

`Pre_Matric_02_Extracted_Data/` in Downloads is empty. Per the knowledge base, `item_group = 1`, `item_id = 3` identify ST enrolment and `c9_b/c9_g/c10_b/c10_g` are Class IX/X enrolment by gender; initial counting found 7,234 and 6,554 school records with positive ST Class IX/X enrolment. Not re-computed in Phase 0. These files can support a school directory only after an authorised pseudocode-to-UDISE/name mapping and recognition verification exist (`[Pending verification]`).

---

## 9. Design implications `[Proposed]`

1. **Identity:** an academic, trustworthy “public institution” visual language distinct from CAP and from AP government portals — cream/paper background, deep ink/navy, a restrained accent (e.g., indigo or forest green), serif display headings on public pages, sans-serif UI; clear “Academic prototype — not a government portal” banner/footer.
2. **Auth entry:** role cards (“Student” / “Officer”) leading to separate login forms; no self-registration for officers; student registration with synthetic-data notice.
3. **App shell:** persistent sidebar + top bar for student/officer/admin; active-route highlighting; breadcrumbs; global notifications; role badge and context (scheme, academic year).
4. **Student dashboard:** summary tiles for active applications, corrections needed, AI verification state, payments; application cards with separate application/payment status chips; “next action” callouts.
5. **Application flow:** stepper/wizard showing Profile → Scheme → Eligibility pre-check → Form → Documents → AI verification → Review & submit, with inline status and ability to save draft.
6. **Officer workspace:** queue-first layout, filters by scheme/stage/status/AI flags; detail view with three panes (application data, document viewer, AI findings/rule results) or stacked responsive panels; sticky action bar; every action opens a confirmation dialog with reason field where required.
7. **Tables and tracking:** monospace application/transaction IDs, copy buttons, status badges with accessible text, timestamps, vertical timelines, empty states with next actions; pagination/filtering server-side.
8. **Disclaimers:** persistent “Prototype — synthetic data, simulated payments, AI advisory only” labels near decisions and payments; simulation/mock integration badges.
9. **Accessibility/responsiveness:** keyboard-operable menus, labels for every input, focus rings, colour not sole status indicator, mobile-friendly stacking of sidebar and tables.

These are design proposals to be finalised in Phase 1/11, not requirements copied from reference sites.
