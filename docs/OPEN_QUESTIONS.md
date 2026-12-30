# SIH26239 — Open Questions and Unverified Items (Phase 0)

> **Status:** Living register opened in Phase 0 (27 December 2026); updated at the end of Phase 3 (28 December 2026: OQ-22 resolved, OQ-26 opened).
> **Rule:** Nothing marked `[Pending verification]` may be filled with assumed policy values. Where the project needs a value before verification, the document says what the platform will do in the meantime (usually: do not offer that scheme/rule for application, or route the case to manual review).
> **Owners:** `Team` = project team; `Guide` = Dr. D. Rajya Lakshmi; `Team+Guide` = needs a decision confirmed in a review.

---

> **Phase 4 update, 29 December 2026:**
> - **OQ-03/04:** on hold by the owner's decision until the team supplies the Top Class and NOS data.
> - **OQ-05: NEEDS OFFICIAL MoTA CLARIFICATION.** Owner's decision, 29 December 2026: 55% is recorded as a portal-reported condition (UMANG, as reported by the owner; not opened by us) and the revised guideline (sections 3.2 and 4.3) as not specifying one. NF003 never rejects: marks below the threshold go to an officer. The threshold is editable in a draft version. The 50/50 weighting in the MoTA notice of 04-08-2026 (also reported by the owner) is for ranking, not eligibility.
> - **OQ-27 (new):** the guidelines we hold say nothing about a student withdrawing. The platform allows it before review starts, through the workflow setting `student_withdrawal`. This is a platform choice, not a scheme rule.
> - **OQ-28 (new, 29 Dec 2026):** signature verification. (a) Which page does the student sign? Proposed: a printed declaration page, as a platform document, because the scheme documents are not known to carry the student's signature. (b) How is a parent's consent confirmed for students under 18? (c) How long are samples kept? Proposed: until the application is closed. Owner and Guide decide before Phase 8. See `docs/design/10-signature-verification-design.md`.
> - **OQ-12:** the Post-Matric rules were compared with the full 2023 guideline and corrected in `v2`. A team member should still confirm them.
> - **OQ-26:** the development reset token now also needs `DEV_EXPOSE_RESET_TOKEN=true` and never covers staff accounts.
>
> **Audit update, 29 December 2026** (nothing below is resolved yet):
> - **OQ-01/02:** no approved 2026-27 change was found. A higher income limit has been reported only as a proposal; keep ₹2,50,000.
> - **OQ-03:** a Top Class guideline for 2021-22 to 2025-26 was located on a college website. Verify it against the ministry original and check 2026-27.
> - **OQ-04:** a PIB release on NOS dated 27 November 2026 was located. The full guideline is still needed.
> - **OQ-11:** superseded. The local folder is the working copy and now holds the research for all three configured schemes.
> - **OQ-15:** closed on 29 Dec 2026. The new set in `05_Test_Data/synthetic_documents/` replaces the pilot, and its checker fails if a planned problem is only a label.
>
> Links: `docs/CLAUDE_TAKEOVER_AUDIT.md` §12.

---

## A. Policy and scheme research gaps

| ID | Question | Evidence / context | Why it matters | Interim handling | What is needed | Owner |
|---|---|---|---|---|---|---|
| **OQ-01** | Does the Pre-Matric Scholarship for ST Students continue in **2026-27** under the same 2022 guidelines? | Repository `guidelines-Pre-matric-17-Oct-2022.pdf` prints coverage **2021-22 to 2025-26** only. Knowledge base lists this as open. | Applications for 2026-27 could be shown under rules that have lapsed or changed. | Treat Pre-Matric rules as applicable to the academic years named in the guideline; do not label them current for 2026-27 until confirmed. | Current MoTA guideline/extension order for 2026-27 (PDF + URL + date). | Team |
| **OQ-02** | Are there amendments after **15 March 2023** to the Post-Matric guideline (effective 1 April 2022)? What are the State-specific dates/instructions for 2026-27? | Repository has only the 2023 PDF and a compact summary. | Rates, income ceiling, caps and empanelment conditions may have changed. | Rules normalised only from the 2023 PDF; mark version source and effective date. | Latest official Post-Matric guideline/amendments. | Team |
| **OQ-03** | What are the **Top Class** official rules: eligible institutions/courses, eligibility conditions, income ceiling (if any), benefits, duration, documents, workflow/roles, selection? | **No research exists** in the GitHub clone (`03_Top_Class/` absent; empty in staging). Knowledge base confirms the consolidated notes lack a verified institution list, benefit table, seats/selection and full document checklist. Top Class is a **priority** scheme. | This is the largest content gap. A priority scheme cannot be built from invented values. | Scheme catalogue may show only verified general description with “research pending — not open for applications”. Rules engine stays generic. | Official Top Class guideline + notified institution/course list for the target academic year, with source URLs. | Team |
| **OQ-04** | What are the **NOS** official rules: study level/countries/courses, eligibility, income/selection criteria, award amounts, documents, committee/officer stages, timelines? | **No research exists** in the clone. KB says NOS is Ministry-managed and is **not** a priority deep build, but is in scope. | Same as OQ-03, lower urgency. | Same as OQ-03. | Official NOS guideline/advertisement. | Team |
| **OQ-05** | **[NEEDS OFFICIAL MoTA CLARIFICATION]** **NFST portal vs guideline conflicts:** portal mentions **PG ≥ 55%**; older portal/PIB notice gives DOB on/after **1 July 1990**, whereas revised guidelines state **age ≤ 36 as on 1 August** and no PG percentage minimum. Which applies for 2026-27? | `05_NFST/02_Extracted_Data/scheme_profile.json` records the discrepancy. Rule NF003 is `conditional` → `manual_review`; NF005 uses ≤36 as on 1 Aug. | Wrong resolution either rejects eligible applicants or accepts ineligible ones. | Keep NF003 `manual_review`; NF005 as guideline. | Latest official NFST advertisement/portal notice or MoTA clarification. | Team |
| **OQ-06** | NFST **contingency amounts** and HRA details are referenced to UGC rates, not printed in the revised guidelines. Can the exact values be published in the platform? | Repository `scheme_profile.json` notes contingency (₹10,000/₹20,500 humanities; ₹12,000/₹25,000 science) is a UGC reference; guideline states HRA 10/20/30% with hostel-fee cap from 1 Apr 2026. | Simulated benefit calculator needs an explicit, sourced value or must omit the amount. | Show contingency as “As per UGC norms (not printed in guideline) — amount not computed” unless verified. | UGC rate order referenced by the NFST guideline. | Team |
| **OQ-07** | Which portal/route applies for NFST applications in 2026-27 (dedicated NFST portal vs NSP) and are there changed annexure numbers/timelines (joining report 30 days, continuation certificates 10 Jul/10 Oct/10 Jan/10 Apr)? | Repository records body vs heading annexure numbering differences and an older portal description. | Affects form fields, workflow stage names and notifications. | Configure from revised guideline text; label simulation. | Updated portal instructions/advertisement. | Team |
| **OQ-08** | What are the **Andhra Pradesh** (and other relevant State/UT) officer designations and actual verification stages? Are both District and State stages active for AP Pre-Matric/Post-Matric? | KB: designation names/stages not confirmed. Repository uses generic Institution/District/State roles. | Routing chains and queue labels depend on it. | Generic configurable stages (`INSTITUTION_REVIEW`, `DISTRICT_REVIEW`, `STATE_REVIEW`); fictional synthetic officers only. | AP State guidelines / departmental orders or confirmation from Guide. | Team+Guide |
| **OQ-09** | How can UDISE+ **pseudocode** be mapped to real school names/UDISE codes? Can an AP school directory be built and used? | AP UDISE+ 2025-26 profile files contain `pseudocode`, **not** school name/UDISE code (KB: 7,234 schools with ST Class IX and 6,554 with Class X enrolment — not re-verified in Phase 0). | Institution eligibility cannot be pre-filled from UDISE+ alone; UDISE listing also does not prove eligibility. | `school_registry.csv` remains header-only/unpopulated; institutions are configured with provenance and marked `pending_verification`. | Authorised mapping source (e.g., official UDISE+ school directory) + verification policy. | Team |
| **OQ-10** | What verified institution/course/empanelment data will be loaded for Post-Matric, Top Class, NFST? | All institution registries in the clone are header-only; NFST requires UGC 2(f)/12(B)/Section 3/Government-funded/Institutes of National Importance; Post-Matric requires current course approval and domicile-State empanelment for non-government institutions. | Without data, only synthetic institutions can be used in demonstration. | Use clearly synthetic institutions (e.g., `SYNTHETIC` prefixed) with correct status fields; no real institution claimed eligible. | Verified data extracts with source URLs and retrieval dates, or explicit decision to use synthetic registry only for the prototype. | Team+Guide |

---

## B. Repository and data consistency

| ID | Question / action | Evidence | Impact | Interim handling | Owner |
|---|---|---|---|---|---|
| **OQ-11** | Repo tree does not match its `README.md`: missing `03_Top_Class/`, `04_National_Fellowship_ST/` (NFST is under `05_NFST/`), `05_Other_Assigned_Scheme/` (NOS naming), `02_Common_Data/`, `03_AI_Dataset/`, `04_Rules_Engine/`, `05_Test_Data/`, `DATA_DICTIONARY.xlsx`. Local `ProjectFolder/` is an older partial copy (36 files; empty folders; 0-byte Pre-Matric Mermaid flowchart). How should the canonical layout be defined? | Phase 0 file inventory (`docs/REFERENCE_ANALYSIS.md` §3). | Contributors may push to the wrong copy or lose the newer NFST material. | **GitHub clone is canonical** for now; `docs/` written in clone and mirrored to `ProjectFolder/docs/`. No scheme files moved or deleted. | Team agrees on final folder naming and syncs `ProjectFolder` from GitHub before adding work there. | Team |
| **OQ-12** | Post-Matric rules exist only as **prose condition strings** (10 eligibility, 9 renewal) with no operators/messages/sources. How are they normalised? | `02_Post_Matric/03_Eligibility_and_Rules/eligibility_rules.json` etc. | Needed as machine-evaluable rules for a priority scheme. | Normalise into the same schema as Pre-Matric/NFST, citing guideline sections; unresolved conditions (stream restriction, Top Class exclusion) become `manual_review`. | Team research pass against the 2023 guideline PDF. | Team |
| **OQ-13** | Pre-Matric, Post-Matric and NFST test cases use different input shapes and only cover a handful of record fields. What is the canonical fixture schema? | `07_Test_Cases/` in each scheme; Post-Matric/institution cases use short keys like `st`, `income`, `passed`. | Required for shared rule-engine regression tests. | Define canonical applicant/document fixture schema in Phase 1 and adapt existing cases without changing expected meanings. | Phase 1 design decision. | Team |
| **OQ-14** | NFST `MOTA_NFST_ST` sits under `05_NFST/`; should scheme IDs/folder names be finalised for all five schemes? | README vs actual tree; only 3 scheme IDs defined. | Affects seed data and URLs. | Use existing IDs for the three researched schemes; assign Top Class/NOS IDs only after research. | Team decision. | Team |
| **OQ-15** | **Synthetic NFST pilot defect:** the “ineligible” cohort (10 applicants) has no scenario-specific value written into the data; `percentage_or_cgpa` is sampled from 55–92 for everyone and no applicant is below 55%, so “ineligible” is only a label. Also the dataset has clean PNGs only (no blur/skew/noise), no explicit expected-rule-outcome file, and is not in the repo. | Verified in Phase 0 by reading `scripts/generate_dataset.py` and computing ranges per scenario (`docs/REFERENCE_ANALYSIS.md` §7). | Evaluating ineligibility rules on this pilot would be meaningless. | Do not use the pilot’s “ineligible” label as evidence; fix generator in Phase 7. | Regenerate/patch generator with deterministic scenario-specific defects tied to documented rules; add expected outcomes; add augmentation. | Team |
| **OQ-16** | What is the evaluation protocol: dataset size, scenario proportions, augmentation policy, thresholds for OCR/classification/matching, labelled-data policy? | KB lists as open; no labelled real data exists or is sought. | Metrics must be honest and reproducible. | Evaluate on synthetic versioned datasets; publish dataset seed/version and metrics only from real runs. | Phase 7/8 protocol agreed with Guide. | Team+Guide |

---

## C. Technology, environment and delivery

| ID | Question | Evidence | Impact | Interim handling | Owner |
|---|---|---|---|---|---|
| **OQ-17** | Confirm final stack: the KB/master instruction names **React + TypeScript + Vite + Tailwind**, FastAPI, PostgreSQL, OpenCV/PaddleOCR/Tesseract/scikit-learn/spaCy; Review 0 said “React **or Next.js**”. Is Docker usable on team machines? Is local PostgreSQL installed? | Review 0 script; environment check shows Node 24, Python 3.11, Docker CLI present, **`psql` not on PATH**, no Tesseract, no PyMuPDF. | Phase 2 scaffolding depends on it. | **RESOLVED 27 Dec 2026 — user confirmed both PostgreSQL and Docker environments are available; stack locked as master-instruction stack (React+TS+Vite+Tailwind, FastAPI, PostgreSQL, SQLAlchemy+Alembic; Docker Compose for local environment).** PaddleOCR/Tesseract runtime feasibility remains covered by OQ-18. | Confirm OCR engine feasibility (OQ-18). | Team |
| **OQ-18** | OCR runtime: PaddleOCR (heavy install, model download) vs Tesseract (needs system binary) vs EasyOCR. Which engines can be installed and run in the available environment? | Only PIL/OpenCV available in the checked Python; no tesseract binary; internet access for pip/model download unverified. | Phase 8 engine choice. | Keep OCR behind an engine interface; benchmark whichever engines install successfully and document constraints. | Phase 8 spike. | Team |
| **OQ-19** | Reference recordings contain a **real student’s personal data** (names, masked Aadhaar fragment, college, etc.) and the CAP recording shows other students’ details. Where may recordings be stored, and how do we ensure they never enter the repo/datasets? | Phase 0 inspection of `Screen Recording 2026-12-27 113634.mp4`; `docs/REFERENCE_ANALYSIS.md` §6. | Privacy. | No frames, names, IDs or screenshots from the recordings are copied into repo files. Use only the written observations. | Team confirms recordings stay out of Git and out of any deliverables containing personal data. | Team+Guide |
| **OQ-20** | The prompt mentioned “reference portal screenshots (e.g., JVD portal)”; only two recordings were found (CAP and AP Jnanabhumi). Are separate JVD screenshots expected? | Not present in workspace or downloads listing. | Possible missing reference material. | Proceed with CAP + Jnanabhumi observations. | Confirm whether JVD references exist. | Team |

---

## D. Product/design decisions to confirm (not blockers)

| ID | Decision needed | Proposal |
|---|---|---|
| **OQ-21** | Which Top Class/NOS handling for the demo if research is not completed in time? | **RESOLVED 27 Dec 2026 (user, option a):** proceed with Phase 1 generic design; Top Class and NOS appear in the scheme catalogue only as **“research pending — not open for applications”** entries until official guidelines are sourced. Priority deep build proceeds with **Post-Matric + NFST** (and Pre-Matric already researched) while Top Class/NOS research is completed before enabling those schemes. |
| **OQ-22** | Initial authentication mechanism | **RESOLVED 28 Dec 2026:** implemented per ADR-014/ADR-022 — HS256 access JWT (20 min, memory-held in frontend) + rotating opaque refresh cookie (SHA-256 hashed server-side, 7 days, `HttpOnly; SameSite=Strict; Path=/api/v1/auth`), CSRF header on refresh/logout, reuse revokes family. Revisit in Phase 12 security review. |
| **OQ-23** | Async AI processing mechanism for prototype | Database-backed job queue with a worker process (simple, Docker/DB-only); swap to Redis/Celery only if proven necessary. |
| **OQ-24** | Colour/typography direction | Cream/paper background, deep ink/navy, indigo or forest-green accent, serif display + sans UI, distinct from CAP and AP government identity (`docs/REFERENCE_ANALYSIS.md` §9). |
| **OQ-25** | Should a scheme with unverified rules be selectable for application at all? | No: only schemes with a configured verified rule/workflow version for the active academic year can accept applications. |

### D.1 New items opened during Phase 3 (not blockers)

| ID | Question | Evidence / context | Why it matters | Interim handling | What is needed | Owner |
|---|---|---|---|---|---|---|
| **OQ-26** | How are password-reset tokens delivered outside local development? | Phase 3 implements `POST /auth/forgot-password` returning 202 generically; `dev_token` is returned only when `ENV=development` and omitted otherwise. No SMTP/email provider is configured and no credentials exist in the repo. | Without a delivery channel, real users (and the production-like demo) cannot complete forgot-password unless the development token is shown or an admin resets the account. | In `ENV=development` the reset link/token is shown on the page with an explicit “development only” notice; `ENV=production` returns only the generic message. Admin-mediated reset flow can be added in a later phase if agreed. | Team+Guide decision: either keep development-only token display for the academic demo and document it, or approve a simulated/mock mail adapter labelled clearly (no real credentials). | Team |

---

## E. Resolved during Phase 0 (recorded for traceability)

| Item | Resolution | Basis |
|---|---|---|
| Application status vs payment status | Kept as **separate** fields/entities/histories. | KB restatement mixes labels; Jnanabhumi shows scholarship history separately from payment; project instructions require separation. |
| AI authority | Advisory only; no auto-approval/rejection; OCR findings never treated as authenticity proof. | Review 0, KB, abstract. |
| Financial processing | Simulated only; no real bank/DBT/PFMS calls. | KB, project instructions. |
| Synthetic data | Only synthetic data with visible watermark; no real Aadhaar/bank/OTP/biometric values. | KB, pilot dataset. |
| Top Class/NOS data | Must not be invented; research pending. | KB explicit warning. |
| Canonical repo copy | GitHub clone is ahead of `ProjectFolder` staging copy. | File comparison. |
| Stack & environment (OQ-17) | React + TS + Vite + Tailwind, FastAPI, PostgreSQL, SQLAlchemy + Alembic, Docker Compose. User confirmed PostgreSQL + Docker available. | User confirmation 27 Dec 2026; master instruction. |
| Top Class / NOS handling (OQ-21) | Phase 1 generic design; catalogue entries marked research pending; not selectable for applications until official rules sourced. Priority build: Post-Matric + NFST (Pre-Matric already researched). | User confirmation 27 Dec 2026. |
| Canonical test-fixture / rule schema (OQ-13) | Resolved by `docs/design/04-rules-engine-design.md` §10; existing legacy test cases adapted without changing expected meaning. | Phase 1 design 27 Dec 2026. |
