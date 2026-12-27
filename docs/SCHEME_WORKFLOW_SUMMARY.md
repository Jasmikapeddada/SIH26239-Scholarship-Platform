# SIH26239 — Scheme and Workflow Summary (Phase 0)

> **Status:** Consolidated from the repository research packages and knowledge base on 27 December 2026.
> **Legend:** `[Official]` from a cited guideline/portal; `[Decision]` team decision; `[Proposed]` design proposal; `[Pending verification]` unresolved.
> **Warning:** Research currency — Pre-Matric guideline covers 2021-22 to 2025-26; Post-Matric guideline dated 15-03-2023; NFST based on Revised Guidelines for selection year 2026-27 onwards. Re-verify before treating any value as current for 2026-27. Top Class and NOS research is **missing** and must not be invented.

---

## 1. Cross-scheme comparison

| Aspect | Pre-Matric | Post-Matric | Top Class | NFST | NOS |
|---|---|---|---|---|---|
| Scheme ID in repo | `MOTA_PRE_MATRIC_ST` | `MOTA_POST_MATRIC_ST` | — (not defined) | `MOTA_NFST_ST` | — (not defined) |
| Level | Classes IX–X | Class XI to Post-Graduation | Higher education at notified institutes | M.Phil / Ph.D. | Overseas Master’s / Ph.D. `[Pending verification]` |
| Nature | Centrally Sponsored (Centre–State share) | Centrally Sponsored | Central Scheme applied on NSP `[Pending verification: exact guideline]` | Central Sector (100% Centre) | Central, Ministry-managed |
| Research status | Complete structured package | Compact/prose-level package | **Absent** | Structured package (2026-27 revised) | **Absent** |
| Income ceiling | ₹2,50,000/yr gross (orphan exception) | ₹2,50,000/yr gross (orphan exception) | `[Pending verification]` | No income ceiling | `[Pending verification]` |
| Primary workflow | Institution → District → State → sanction/DBT | Institution → District → State → sanction/DBT | Institution/NSP → Ministry `[Pending verification]` | University Nodal/Verification Officer → Ministry scrutiny → Selection Committee → award → DBT | Ministry scrutiny → selection committee → award `[Pending verification]` |
| Payment | DBT (simulated in prototype) | DBT/fee reimbursement (simulated) | `[Pending verification]` | Monthly DBT (simulated) | `[Pending verification]` |
| Tests in repo | 30 cases | 21 informal cases | 0 | 27 cases | 0 |

---

## 2. Pre-Matric Scholarship for ST Students

### 2.1 Basis

- `[Official]` “Guidelines for Centrally Sponsored Pre-Matric Scholarship Scheme for Scheduled Tribe Students” (Classes IX and X), dated **17 October 2022**; printed coverage **2021-22 to 2025-26** (`guidelines-Pre-matric-17-Oct-2022.pdf`). Source extraction in `01_Scheme_Data/01_Pre_Matric/02_Extracted_Data/`.
- `[Official]` Amendments: income ceiling raised to ₹2,50,000 (29 Apr 2020, effective 2020-21, `Income_Emendment.pdf`); monthly rates revised (20 Dec 2019, `AMountAmmendement2019.pdf`); both reflected in 2022 guideline.
- `[Pending verification]` continuation/revised guideline for 2026-27.

### 2.2 Eligibility `[Official]` (guideline §3.2)

1. Student belongs to a Scheduled Tribe **notified in relation to the domicile State/UT**.
2. Studies in a **Government school, Government-recognised school, or school recognised by a Central/State Board**.
3. **Gross annual family income ≤ ₹2,50,000**.
4. Valid **scheduled bank account linked with Aadhaar and mobile**, active/non-dormant; may be student’s or parent’s account.
5. Not receiving another scholarship.
6. Scholarship available for one year per class; repeating the same class is not eligible; renewal after promotion.

**Income rules `[Official]` (§3.3):** gross income from all sources, no tax exemptions; both working parents’ incomes combined; surviving parent only if one parent alive; earning siblings/other members excluded; **orphan supported by a guardian: income criterion does not apply** (must verify circumstances); income certificate obtained once at Class IX admission and valid for Class X; certificate issued in same year as admission; salaried parents — previous financial year; self-declaration/affidavit not accepted.

**Renewal `[Official]`:** Class X renewal after passing Class IX, subject to good conduct and regular attendance (no numeric attendance percentage is specified centrally).

### 2.3 Benefits `[Official]` (§3.4)

| Component | Day scholar | Hosteller | Months |
|---|---:|---:|---:|
| Monthly scholarship | ₹225 | ₹525 | 10 |
| Books/ad-hoc grant (annual) | ₹750 | ₹1,000 | — |
| **Base annual total** | **₹3,000** | **₹6,250** | — |
| Disability allowance (conditional) | ₹600/month (₹7,200/yr) | ₹800/month (₹9,600/yr) | 12 |

Disability allowance applies to students with qualifying disability certified by competent State/UT medical authority; guideline also mentions leprosy-cured students and students with sickle cell anaemia/thalassemia with required certificate. It is an **additional conditional benefit**, not a general eligibility condition.

Funding: 75:25 Centre:State; 90:10 for North-Eastern/hilly States; 100% Centre for UTs without legislature/own grants. These are fund-administration rules, not student eligibility fields.

### 2.4 Documents `[Official]` (§5) and repository notes

Central guideline list: Aadhaar number, domicile certificate, ST certificate (competent State authority), family income certificate, disability certificate (where applicable), passport-size photograph. State/UT may specify additional process/documents. Repository flags marksheet/admission certificate as not universally mandated centrally; State/portal extras should be configured separately.

### 2.5 Workflow `[Official]` (§4, §6, §8–11) and repository participant model

- Student applies online on State/UT platform (may use NSP) to **domicile State/UT**, even if studying elsewhere.
- **Institute Nodal Officer** — first-level verification (registered with valid institutional documents, valid AISHE/UDISE/NCVT/SCVT code as applicable); checks details/documents; can verify, reject or mark defective with reasons; maintains physical copies.
- **District/State Nodal Officer** — second/third-level verification; can verify, reject or mark defective with reasons; monitors pendency.
- **State/UT** implements, disburses via DBT (preferably Aadhaar-enabled payment); **MoTA** provides Central share and monitors.
- Suggested (not mandatory) timeline: registration 1 Apr–31 Jul; institute verification by 31 Aug; institute/State verification by 30 Sep; disbursement by 31 Oct.

**Repository rule set** `[Decision/Proposed as machine rules]`: `eligibility_rules.json` contains **16 rules PM001–PM016** (category ST, tribe recognised in domicile, class IX/X, recognised school, income ≤ 250000, both-parents sum, surviving parent, orphan exception, income certificate validity, scheduled bank account, Aadhaar/mobile linkage, no other scholarship, one award per class, domicile State processes, good conduct, regular attendance) + conditional benefit PMB001 + decision logic. `renewal_rules.json` has **10 rules PMR001–PMR010**. `exceptions.md` explains manual-review treatment (orphan, both parents, one parent, etc.).

**Test cases in repo:** eligible 6, ineligible 8, incomplete 8, document mismatch 8 (30 total).

**Institution eligibility (AP):** rules require verified school identity (UDISE code + name), management type, current recognition, class IX/X availability, student’s class; statuses verified/pending/not_verified; `school_registry.csv` is header-only (no verified AP school list yet). UDISE+ AP data is not mapped to names/codes.

---

## 3. Post-Matric Scholarship for ST Students

### 3.1 Basis

- `[Official]` MoTA guideline dated **15 March 2023**, effective **1 April 2022** (`Post-matric-guidelines-15032023.pdf`). Coverage: ST students in recognised post-matric/post-secondary courses in India from **Class XI to Post-Graduation**.
- `[Pending verification]` later amendments; State/UT dates and instructions for 2026-27.
- Repository package is **compact**: profile JSON and summary exist, but rules are recorded as prose conditions (not structured rule objects). Phase 4 must normalise them without inventing values.

### 3.2 Eligibility `[Official / repository summary]`

- ST student recognised in relation to domicile State/UT.
- Passed Matriculation/Class X or higher recognised examination.
- Admitted to a **recognised post-matric course and institution**.
- Gross annual family income **≤ ₹2,50,000** with same income-method rules and orphan-supported-by-guardian exception as Pre-Matric; income certificate obtained once at course admission (valid for course duration; self-declaration not accepted).
- Active scheduled-bank account **in the student’s name** linked with Aadhaar and mobile.
- Only one scholarship/stipend at a time; student may choose one and inform authority through Head of Institution.
- Restrictions on repeated courses / switching streams (guideline §3.2.1 as cited by repository).
- **Top Class exclusion/transition** requires academic-year-specific check.
- **Non-government institution must be empanelled by the domicile State**.
- Domicile State/UT awards the scholarship even if the student studies elsewhere.

### 3.3 Course groups and benefits `[Official]`

| Course group | Typical courses (repository summary) | Hosteller/month | Day scholar/month |
|---|---|---:|---:|
| Group I | Professional graduate/PG/M.Phil/Ph.D | ₹1,200 | ₹550 |
| Group II | Non-professional graduate/PG (Arts/Science/Commerce) | ₹820 | ₹530 |
| Group III | Vocational/ITI/3-year Polytechnic | ₹570 | ₹300 |
| Group IV | Post-matric non-degree after Class X (e.g., XI–XII) | ₹380 | ₹230 |

- Stipend paid for up to **10 months**.
- **Disability allowance** (conditional): ₹800/month hosteller, ₹600/month day scholar, up to 12 months, with competent medical certificate.
- Compulsory non-refundable fees as fixed by State Fee Fixation Committee, subject to State limits; private-institution Central fee ceilings per year: **Engineering ₹2.5 lakh; MBBS/MS/MD ₹6 lakh; other courses ₹1 lakh**.
- Funding pattern: 75:25, 90:10 NE/hilly, 100% Centre for specified UTs; DBT through PFMS/State processes.

### 3.4 Documents `[Official]` (repository `required_documents.json`)

Aadhaar number; domicile certificate; certificates/diplomas/degrees for examinations passed; last qualified marks or CGPA/OGPA percentage; ST certificate; family income certificate; disability certificate (conditional for allowance); passport-size photograph; bank details (needed for DBT but not listed as universal scanned document). State/portal extras and empanelment evidence to be configured separately.

### 3.5 Renewal `[Official / repository renewal_rules.json]`

- Pass previous class and be promoted; renewal normally allowed subject to continuing eligibility.
- Fail previous year → scholarship paused until class cleared and promoted.
- Illness/unforeseen event preventing exam → possible exception with proof and Head of Institution certification.
- University promotes despite pending junior exam → may qualify in promoted class if otherwise eligible.
- Continuous course → renewal stipend begins month after previous paid period.
- Course/institution change without prior State approval → may lead to cancellation/recovery; course discontinued → refund at State discretion; false statement → cancellation; remunerated internship/practical training → stipend not payable for that period.

### 3.6 Workflow `[Official]`

State portal or NSP → **Institute Nodal Officer** first-level verification → **District/State Nodal Officers** second/third-level (as applicable) → State/UT sanction → simulated payment in prototype. Institute/State can verify, mark defective or reject with reasons. Non-government institution requires domicile-State empanelment and current course approval.

**Institution checks in repo** (`08_Institution_Eligibility`): identity (AISHE/institute code/name/address), institution type, recognition by competent regulator/affiliating university, course identity (exact course, level, mode, campus, academic year), course approval/affiliation, State empanelment. Registries (`institution_registry.csv`, `course_approval_registry.csv`, `state_empanelment_registry.csv`) contain headers only — no data yet.

**Test cases in repo:** 21 informal input/expected-flag cases across eligible (4), ineligible (6), incomplete (6), mismatch (5), using short keys like `st`, `income`, `passed`, `otherScholarship`, `privateInstitution`, `empanelled`.

---

## 4. National Scholarship Scheme for Higher Education of ST Students (Top Class)

**Research status: NOT PRESENT in the repository.** `03_Top_Class/` does not exist in the GitHub clone; the folder exists empty in the staging copy.

What project material currently states `[Official-ish, to verify]`:

- Priority scheme for deeper implementation `[Decision]`.
- Purpose: support ST students in higher education at notified/eligible institutes; **institution and course eligibility is central** — the scheme has a notified institution/course list, and a general institution directory listing does not prove eligibility.
- Review 0 script lists “applied on NSP” for Top Class `[Pending verification]`.
- Knowledge base explicitly says the consolidated notes do **not** contain a complete verified current Top Class institution list, benefit table, seat/selection details or full document checklist.

**Missing and required before configuration (do not invent):**

1. Current official guideline (eligibility, income ceiling if any, courses/institutions, benefits, duration, renewal, selection).
2. Notified institution/course list for the relevant academic year with source URL and retrieval date.
3. Document checklist and conditional documents.
4. Verification workflow/officer roles (NSP institute → district/state → Ministry or as prescribed).
5. Financial benefit components and rates.
6. Test scenarios.

**Platform handling until researched:** represent Top Class in the scheme catalogue only with verified public summary and a clear “Research pending — not yet open for applications” state, or omit it from selectable schemes. Do not create fake rules or fake institution lists.

---

## 5. National Fellowship for Higher Education of ST Students (NFST)

### 5.1 Basis

- `[Official]` Revised NFST Guidelines, **selection year 2026-27 onwards**, rates effective **1 April 2026** (`Revised_Scheme_Guidelines_NFST.pdf`; extraction in `05_NFST/`). Central Sector Scheme, 100% MoTA funded; M.Phil / Ph.D.
- `[Pending verification]` portal vs guideline discrepancies (see §5.7).

### 5.2 Eligibility `[Official]` (guideline pages 2)

1. Scheduled Tribe.
2. Post-Graduation/Graduation with admission to **Ph.D / M.Phil**.
3. Qualified **UGC-NET (any category), CSIR-UGC NET, GATE, ICAR NET (ASRB), or other notified exam (e.g., GPAT)**.
4. Maximum age **36 years as on 1 August** of the application year.
5. Regular **full-time** course at a covered institution: UGC 2(f)/12(B), eligible deemed university under Section 3, Government-funded institution, or Institute of National Importance.
6. Divyangjan claims need **≥ 40% disability**.
7. No income ceiling and (per revised guidelines) **no minimum PG percentage**; no other Union/State fellowship/scholarship for the same study; Aadhaar proof/consent; Aadhaar-linked bank account; NSP One Time Registration (OTR).

### 5.3 Benefits `[Official]` (pages 3–4; effective 1 April 2026)

| Component | Rate |
|---|---|
| M.Phil fellowship | ₹37,000/month |
| Ph.D first 2 years | ₹37,000/month |
| Ph.D remaining 3 years | ₹42,000/month |
| HRA | 10% / 20% / 30% by city (hostel fee or eligible HRA whichever less; mess/electricity/water within HRA ceiling from 1 Apr 2026) |
| Contingency | As per UGC rates (repository references: Humanities ₹10,000 first 2 years / ₹20,500 remaining; Science/Engg/Tech ₹12,000 / ₹25,000) — not printed in guideline |
| Escort/reader allowance (Divyangjan) | ₹2,000/month |

Monthly DBT; 12 months/year. Tenure maximum 5 years (Ph.D), 2 years (M.Phil); ends at dissertation submission if earlier.

### 5.4 Slots and selection `[Official]`

- **750 fresh fellowships/year** by qualifying exam: UGC-NET 525, CSIR-NET 150, GATE 30, ICAR 30, other 15.
- Horizontal distribution: Divyangjan 38, PVTG 25, Women 225, others 462.
- Merit based on qualifying examination marks; ties → older candidate, then higher marks.
- Waiting list of 100.

### 5.5 Documents `[Official]` (pages 4–5)

Latest coloured passport photo (mandatory); ST/PVTG certificate (community name must match notified list); Class 10/Matriculation/Birth certificate (DOB proof); Divyangjan certificate (if applicable, ≥40%); Post-Graduation/Graduation marksheet (or Graduation marksheet for direct Ph.D after graduation); CGPA/OGPA conversion formula/certificate if applicable; qualifying examination marksheet and certificate; admission/joining certificate and bonafide certificate from university; NSP OTR (mandatory); Aadhaar proof/authentication (per 2017 notification, handle securely).

Repository document-type keys align with the synthetic pilot: `identity_document`, `date_of_birth_proof`, `st_caste_certificate`, `pg_marksheet`, `admission_certificate`, `qualifying_test_certificate`, `photograph`, `nsp_otr` (plus conditional Divyangjan certificate and CGPA conversion).

### 5.6 Workflow `[Official / repository]`

1. **Registration/application** on the portal named in the advertisement (dedicated NFST portal/NSP as advertised), with OTR and simulated Aadhaar consent.
2. **University/Institute Nodal Officer and Verification Officer** — authorised on official institutional letterhead; first-level verification of originals vs uploads; verify, mark defective or reject with reasons; upload continuation certificates; Maker/Checker linking of scholar details.
3. **Ministry of Tribal Affairs** — scrutiny; prepare merit and waiting lists; approve linking/certificates; release fellowship.
4. **Selection Committee** (chaired by Secretary, MoTA) — selects research scholars / provisional list.
5. **Post-selection:** Joining Report (Annexure II) and Undertaking (Annexure III) within **30 days** of Provisional Award Letter; university links details (Maker/Checker); Ministry approves and issues Final Award Letter; if missed, waiting list used.
6. **Payment:** monthly/quarterly DBT (simulated in prototype).
7. **Continuation:** quarterly continuation certificates due **10 July, 10 October, 10 January, 10 April**; scholar submits to university by 5th of following month; yearly progress report; two consecutive missed certificates withhold Student ID; claims lapse after 2 years; leave/transfer/change provisions per guideline.

**Repository roles:** `ROLE_STUDENT`, `ROLE_AI`, `ROLE_ADMIN`, `ROLE_INST` (University/Institute Nodal Officer), `ROLE_MOTA` (Ministry Scrutiny), `ROLE_COMMITTEE` (Selection Committee), `ROLE_PAYMENT` (simulated payment).

**Repository rule set:** **16 rules NF001–NF016** (category, notified list, PG ≥55% conditional, qualifying exam, age ≤36, course PhD/M.Phil, regular full-time, eligible institution, tenure <5 years, qualifying marksheet valid, no other fellowship, Aadhaar consent, bank Aadhaar link, NSP OTR, Divyangjan ≥40% conditional, income `not_evaluated`), plus conditional benefits and decision logic. **Renewal rules NFR001–NFR010.** **Test cases:** eligible 6, ineligible 7, incomplete 6, mismatch 8 (27).

### 5.7 Known discrepancies `[Pending verification]`

- **PG marks:** portal/PIB mention 55% PG marks; revised guidelines do not. Rule NF003 is currently `conditional` → `manual_review` rather than a hard fail.
- **Age:** portal states DOB on or after 1 July 1990 (older notice); guidelines state max 36 as on 1 August — rule NF005 uses ≤36 as on 1 August.
- Annexure numbering differs between body text and headings; contingency figures are reference amounts not printed in the guideline.
- Portal/manual workflow steps beyond guideline summaries must be confirmed before final workflow configuration.

---

## 6. National Overseas Scholarship (NOS)

**Research status: NOT PRESENT in the repository.** No scheme folder, rules, documents or workflow files exist. README calls the fifth folder `05_Other_Assigned_Scheme`; knowledge base says reconcile naming with NOS.

What project material currently states `[Pending verification]`:

- Included in project scope but not a priority for deep implementation `[Decision]`.
- A distinct Ministry-managed overseas scholarship for ST students with a dedicated MoTA NOS portal, Ministry verification and selection committee process; do not force it into the domestic school/college → district → State hierarchy.
- Study level overseas Master’s / Ph.D. (per Review 0 script); exact eligibility, income/selection criteria, eligible courses/countries, award amounts, documents, committee stages and timelines are **not yet researched**.

**Platform handling until researched:** same as Top Class — catalogue entry with verified public summary and clear pending-research state, no invented rules, no selectable application until configured from official sources.

---

## 7. Platform workflow and status model [Proposed — to finalise in Phase 1]

### 7.1 Configurable stage catalogue

Stages are data rows bound to a scheme workflow version, not hard-coded conditionals. Proposed stage keys:

| Stage key | Meaning | Applies to (current understanding) |
|---|---|---|
| `DRAFT` | Created, not submitted | All |
| `SUBMITTED` | Submitted, awaiting processing A proper | All |
| `AI_PROCESSING` | Document processing job running | All |
| `CORRECTION_REQUIRED` | Student must fix fields/documents (AI or officer initiated) | All |
| `INSTITUTION_REVIEW` | Institution Nodal/Verification Officer queue | Pre-Matric, Post-Matric, Top Class (verify), NFST, NOS (verify) |
| `DISTRICT_REVIEW` | District Nodal Officer (only if configured) | Pre-Matric/Post-Matric as applicable `[Pending verification for AP]` |
| `STATE_REVIEW` | State/UT Nodal Officer for domicile State | Pre-Matric/Post-Matric as applicable |
| `MINISTRY_REVIEW` | Ministry/scheme officer scrutiny / merit list | NFST, NOS, Top Class `[Pending verification]` |
| `COMMITTEE_REVIEW` | Selection committee stage | NFST, NOS `[Pending verification]` |
| `APPROVED` | Final approval/sanction decision recorded | All |
| `REJECTED` | Final rejection with recorded reason | All |
| `WITHDRAWN` | Withdrawn per policy | All |

Exact role permissions and transitions per scheme will be configured in Phase 1/4 from the scheme research and verification outcomes.

### 7.2 Application status vs payment status

- **Application workflow status** (single current stage + append-only history): e.g., `DRAFT`, `SUBMITTED`, `AI_PROCESSING`, `CORRECTION_REQUIRED`, `UNDER_REVIEW` (with stage detail), `APPROVED`, `REJECTED`, `WITHDRAWN`.
- **Document/AI verification status** (per document and per application): e.g., `NOT_STARTED`, `QUEUED`, `PROCESSING`, `PROCESSED`, `NEEDS_REUPLOAD`, `FAILED`, `MANUAL_REVIEW`.
- **Payment status** (separate entity/history): `NOT_APPLICABLE`, `PENDING`, `PROCESSING`, `SUCCESS` (simulated), `FAILED` (simulated), `RETURNED` (simulated).
- Knowledge base's earlier single status list included payment labels in application status; the implementation must keep them separate because approval does not mean payment occurred (and the Jnanabhumi reference also displays history/payment separately).

### 7.3 Routing keys

Routing uses: `scheme_id` + `scheme_version` + `institution_id` + institution district/State + **student domicile State/UT** + course/programme + academic year + institution/course approval status + active officer assignment (role, scope, scheme, effective dates) + workflow configuration.

Rules:

- Pre-Matric/Post-Matric institution stage → officer assigned to the institution; State authority → **domicile State** officer, not the institution’s State (e.g., AP-domiciled student studying in Telangana routes State-level review to AP).
- NFST → authorised university/institute Nodal Officer/Verification Officer (multiple users allowed with valid authorisation) → Ministry/Committee.
- NOS → Ministry/NOS process only (pending verified guideline).
- If no active assignment exists, route to an **unassigned/admin queue** with a visible alert; never silently pick an officer or drop the application.
- Transfer/deactivation of officers preserves historical assignments and routing records.

### 7.4 Institution eligibility data model (from repository)

- Each institution record: code type (UDISE/AISHE/APSCHE/other), official code, name, type/management, district, State, recognition/approval authority, validity/academic year, scheme eligibility status (`verified_eligible`, `pending_verification`, `not_eligible`, `not_enough_evidence`), source URL, retrieval/verification dates, notes.
- Separate course-approval and State-empanelment records where the scheme requires them (Post-Matric).
- No auto-rejection because a directory search finds nothing; no treating AISHE/UDISE listing as scholarship approval; never treat pseudocode as a UDISE code.

---

## 8. Non-negotiable rules engine behaviours (from research)

1. Missing information → `MISSING_INFORMATION`/`MANUAL_REVIEW`, not automatic ineligibility.
2. Conflicting declarations vs extracted documents → `MANUAL_REVIEW`, not auto-reject.
3. Orphan supported by guardian → income rule exception applies only when verified; do not auto-apply to every guardian-raised student.
4. Disability certificate → conditional for disability allowance; absence must not invalidate a regular award application.
5. Income calculation: both parents combined; surviving parent only; exclude other family members.
6. No numeric attendance percentage is centrally specified for Pre-Matric; do not invent one.
7. NFST income criterion → `not_evaluated`/not applicable (no income ceiling); PG 55% → manual review pending conflict resolution.
8. AI/OCR findings never produce a final eligibility/fraud decision; officer decides with recorded reasons.

---

## 9. Source files for each scheme

- Pre-Matric: `01_Scheme_Data/01_Pre_Matric/` (all subfolders; see `02_Extracted_Data/source_reference.csv`, `03_Eligibility_and_Rules/eligibility_rules.json`, `renewal_rules.json`, `exceptions.md`, `04_Document_Requirements/*`, `05_Application_Workflow/*`, `06_Financial_Benefits/*`, `07_Test_Cases/*`, `08_Institution_Eligibility/*`).
- Post-Matric: `01_Scheme_Data/02_Post_Matric/` (compact `scheme_profile.json` / `scheme_summary.md`; prose rules; header-only registries).
- NFST: `01_Scheme_Data/05_NFST/` (structured profile/rules/docs/workflow/finance/tests/institution).
- Top Class / NOS: none.
- Cross-scheme background: `docs/PROJECT_MASTER_CONTEXT.md`, `docs/OPEN_QUESTIONS.md`.
