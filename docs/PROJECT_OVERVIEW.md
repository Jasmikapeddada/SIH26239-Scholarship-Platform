# SIH26239 — Project Overview (Phase 0 Knowledge Ingestion)

> **Status:** Phase 0 deliverable — consolidated understanding after inspecting the available project material on **27 December 2026**.
> **Scope of this document:** What the project is, what problem it solves, who uses it, how it works end to end, and what currently exists versus what is still missing. It does **not** claim that any application code, AI model, or integration has been implemented.
> **Evidence labels used across project documents:**
> - `[Official]` — traceable to an official guideline / portal / document read by the team.
> - `[Decision]` — explicitly chosen by the project team (source: knowledge base, Review 0 material).
> - `[Proposed]` — recommended design in this document; not built and not an official rule.
> - `[Pending verification]` — not yet confirmed against a current authoritative source.
> - `[Observed]` — directly verified by inspection during Phase 0 (file counts, dataset statistics, recordings).

---

## 1. Project identity

| Item | Value |
|---|---|
| Problem statement | **SIH26239**, Smart India Hackathon 2026 — Ministry of Tribal Affairs (MoTA) |
| Working title | **AI-Enabled Scholarship and Fellowship Management System for Scheduled Tribes** (Review 0 / Abstract title) |
| Earlier / alternative titles in project material | “AI-Powered Scholarship Document Intelligence and Fellowship Management System”; “AI-Assisted MoTA Scholarship Management and Verification Platform” (used in project instructions) |
| Academic context | Final-year B.Tech Computer Science and Engineering project, JNTU-GV College of Engineering Vizianagaram (A), Department of CSE |
| Team | Peddada Jasmika Satya Sri (23VV1A0544, Team Leader), Kanda Kavya (23VV1A0520), Garlapati Satya Durga Prasad (23VV1A0515), Shaik Mohammed Thohid (23VV1A0555) |
| Guide | Dr. D. Rajya Lakshmi |
| Repository | `https://github.com/Jasmikapeddada/SIH26239-Scholarship-Platform` (branch `main`) |
| Status of build | **No application code exists yet.** Repository contains research/documentation data only (three schemes). Review 0 has been presented/prepared. |

`[Decision]` The title in the Review 0 deck was deliberately chosen to emphasise the **complete scholarship and fellowship management process**, with AI as an enabler rather than the whole product.

---

## 2. Problem context

MoTA runs multiple scholarship and fellowship schemes for Scheduled Tribe (ST) students. Each scheme has different:

- academic levels (Classes IX–X, Class XI to postgraduate, higher education at notified institutes, M.Phil/Ph.D., overseas study);
- eligibility conditions (community, domicile, income, age, qualifying examination, institution/course recognition);
- document requirements (some mandatory, some conditional, some State/portal-specific);
- application routes (State portal or NSP; dedicated NFST portal; dedicated NOS portal);
- verification authorities (institution nodal officer, district/state officers, Ministry, selection committee);
- financial benefits and payment rules.

The operational problem the project addresses `[Proposed / motivation]`:

1. Students are unsure which scheme, documents and conditions apply; wrong, blurred, incomplete or mismatched uploads are common.
2. Institution and government officers repeat manual checks across documents and applicants.
3. Scheme rules and officer chains differ, so one hard-coded workflow does not fit all.
4. Students lack clear, timely visibility of application status, correction requests and decisions.
5. Existing systems (NSP, State portals, dedicated portals, PFMS) are separate and not integrated with each other.

**Core research question (from Review 0):** How can document verification and scholarship application processing be made more organised, efficient and transparent while retaining human authority for final decisions?

---

## 3. Objectives

From the project material, the platform should:

1. Support **all five MoTA schemes** in scope, with scheme-specific configuration for rules, documents, benefits and workflows.
2. Provide role-based portals for **Students**, **Institution Nodal Officers**, **District/State Officers**, **Central/Scheme Officers**, and **Administrators**.
3. Let students register, maintain a profile, check preliminary eligibility, create fresh/renewal applications, upload documents as drafts, submit, track status and respond to corrections.
4. Provide a **configurable rules engine** that evaluates scheme eligibility, document completeness and renewal conditions, and distinguishes eligible / ineligible / incomplete / manual review / conflicting cases.
5. Provide an **AI-assisted document intelligence pipeline**: file validation, OpenCV preprocessing, document-type classification, OCR, field extraction and cross-document comparison.
6. Generate an **explainable verification report** for officers (evidence, confidence, reasons, manual-review flags).
7. Route applications through **scheme-specific officer workflows** with assignment/jurisdiction checks, remarks, correction requests, forward/verify/approve/reject actions and complete status history.
8. Maintain **audit logs** of sensitive actions and preserve application history.
9. Demonstrate **sanction and payment processing through a clearly labelled simulation**, with payment status tracked separately from application status.
10. Use **synthetic data** for development and evaluation, and design interfaces for future authorised integrations (e.g., DigiLocker, NSP, PFMS) without claiming they exist today.

### 3.1 What this system is NOT

`[Decision]` The project must never be presented or implemented as:

- an official MoTA / Government of India portal;
- a replacement for NSP, State scholarship portals, the NFST/NOS portals, PFMS, treasury or bank systems;
- a system with real government approval authority;
- a system performing real DBT/benefit transfers;
- a system with live Aadhaar, DigiLocker, NSP, PFMS, bank or government officer-directory integration;
- an AI system that automatically approves or rejects applications, authenticates certificates, or detects forgery;
- a system storing real Aadhaar numbers, bank details, OTPs, biometrics or real student personal data.

All non-official parts (officers, institutions, applicants, documents, payments, integration adapters) are **prototype/simulated/synthetic**.

---

## 4. The five schemes in scope

| # | Scheme (as named in project material) | Level | Research in repository | Implementation priority `[Decision]` |
|---|---|---|---|---|
| 1 | **Pre-Matric Scholarship for ST Students** | Classes IX–X | Complete structured package (`01_Scheme_Data/01_Pre_Matric`) | In scope; supported through configuration (not priority deep build) |
| 2 | **Post-Matric Scholarship for ST Students** | Class XI to Post-Graduation | Compact structured package (`01_Scheme_Data/02_Post_Matric`) | **Priority — deeper implementation** |
| 3 | **National Scholarship Scheme for Higher Education of ST Students (Top Class)** | Higher education at notified institutes | **Not present** in repository | **Priority — deeper implementation** (research pending) |
| 4 | **National Fellowship for Higher Education of ST Students (NFST)** | M.Phil / Ph.D. | Structured package (`01_Scheme_Data/05_NFST`) | **Priority — deeper implementation** |
| 5 | **National Overseas Scholarship (NOS)** | Overseas Master’s / Ph.D. (per guideline — to verify) | **Not present** in repository | In scope; supported through configuration (not priority deep build) |

`[Pending verification]` Top Class and NOS rules, documents, benefits and workflows have **not** been researched into the repository yet. They must not be invented. See `docs/OPEN_QUESTIONS.md`.

Details per scheme are in `docs/SCHEME_WORKFLOW_SUMMARY.md`.

---

## 5. Intended users and roles

| Role | Portal | Core responsibilities |
|---|---|---|
| Student / Research Scholar | Student | Register/login, profile, scheme discovery, preliminary eligibility check, fresh/renewal application, document upload, submit, track status, respond to correction requests, view decision and simulated payment status |
| Institution Nodal Officer (and NFST Verification Officer / Maker-Checker where configured) | Officer | Review applications assigned to own institution(s), inspect documents and AI report, verify/forward, request correction, reject with reason where permitted; institution onboarding/nomination support where configured |
| District Nodal Officer | Officer | Review applications routed to assigned district/jurisdiction (only where scheme workflow configures this stage) |
| State Nodal Officer | Officer | Review applications assigned to domicile State/UT, verify State rules, record recommendation/decision permitted by config |
| Central / Scheme Officer (e.g., Ministry Officer) and Selection Committee (NFST) | Officer | Ministry-level scrutiny, merit list/selection stages where configured (NFST), final approval/sanction |
| Administrator | Admin | Manage users/roles, officers, institution registry, schemes, rules, document requirements, workflows, academic years; monitor applications/payments; view audit logs/reports; configure simulation and integrations |
| AI Processing Module (system actor) | Backend | Preprocess, classify, OCR, extract, compare, check completeness and generate report — **no approval/rejection authority** |
| Simulated Payment Module (system actor) | Backend | Create sanction/payment simulation records and update simulated statuses — **no real transfers** |

`[Proposed]` RBAC will be enforced on the backend for every protected endpoint, with ownership/assignment checks (student owns application; officer has active assignment covering scheme + institution/district/state + date). Hiding UI controls is not authorisation.

---

## 6. End-to-end workflow

The generalised lifecycle (from project instructions; exact officer stages are configured per scheme):

1. **Student registration** — account creation, unique Student ID, secure password hashing.
2. **Student profile** — personal, academic, institution, family/income, category, bank eligibility (masked/synthetic) information.
3. **Scheme selection** — view schemes, eligibility criteria and required documents.
4. **Eligibility pre-check** — rules engine on profile data: potentially eligible / missing information / clearly unmet / manual review. Clearly labelled preliminary, not government approval.
5. **Application creation** — unique Application ID; fresh or renewal; draft saving; scheme-specific fields.
6. **Document upload** — scheme-specific slots; validate extension, MIME/type, size, readability, duplicates, required completeness.
7. **AI-assisted document processing** — asynchronous job; preprocessing, classification, OCR, extraction, matching, report.
8. **Eligibility and consistency evaluation** — combine extracted information with scheme rules and student declarations.
9. **AI verification report** — structured, explainable, attached to application for authorised officers.
10. **Officer verification** — route through configured stages; officers see originals + AI report; verify / forward / request correction / query / recommend / reject-with-reason as permitted.
11. **Final approval / sanction** — recorded by authorised role for that scheme.
12. **Simulated financial processing** — sanction record, fictional transaction reference, pending → processing → success/failed/returned (simulation only).
13. **Student tracking** — timeline with stage labels and timestamps; **application status and payment status are separate**; complete status history preserved.

**Correction loop:** If AI checks flag missing/unclear/mismatched items (or an officer requests correction), the student updates details/documents, the changed documents are reprocessed, and the application returns to the configured verification stage. Original submissions and correction history are retained.

---

## 7. Role of AI/ML

`[Decision]` AI is **advisory document intelligence**, never the decision maker.

| Stage | Candidate technology (from project material) | Output |
|---|---|---|
| File validation | Backend checks | accepted/rejected upload with reason |
| Image preprocessing | OpenCV | cleaned image + quality metadata; original always retained |
| Classification | TF-IDF + Linear SVM baseline; compare alternatives | predicted document type + confidence |
| OCR | PaddleOCR primary; Tesseract/EasyOCR evaluated | raw text, confidence, positions where available |
| Field extraction | Regex, label-based parsing, normalisation, spaCy NER where useful | field name, value, source region, confidence, method, status |
| Cross-document comparison | Normalised matching, Levenshtein, Jaro-Winkler, token similarity | match/possible mismatch/ambiguous flag with explanation |
| Completeness & eligibility checks | **Deterministic rule-based engine** (not ML) | rule results + messages + evidence |
| Report | Backend reporting module | explainable report with findings, confidence, evidence, manual-review recommendations |

The AI layer will be a modular Python package (independent of the web frontend and callable from backend services), with swappable interfaces for OCR, classifier and storage. Model/pipeline versions are recorded. Metrics will come only from real evaluation runs on the synthetic (and later permissioned) dataset. OCR/classification confidence thresholds are calibrated on validation data and are never treated as official eligibility or authenticity findings.

**Explicit non-claims:** OCR cannot authenticate government certificates; similarity scores do not prove identity; no unexplained “fraud score”; no auto-approval/rejection.

---

## 8. Role of the synthetic dataset

`[Decision]` The project uses **fictional synthetic data only** for development, training, testing and demonstration.

- A separate synthetic-data subsystem generates fictional applicants, realistic-looking but clearly fictional document images, ground-truth annotations, scenario cohorts and applicant-level splits.
- Every synthetic document carries the watermark **“SYNTHETIC – NOT VALID”** (the current NFST pilot uses `SYNTHETIC — NOT VALID`).
- No real Aadhaar numbers, bank accounts, official seals, logos, signatures or QR codes; identifiers are non-valid tokens such as `SIM-ID-000001`.
- Splits are by applicant, never by document, to prevent leakage.
- Image-quality variations (blur, noise, skew, brightness, JPEG, rotation, etc.) are planned; ground truth must survive transformations.
- Current pilot `[Observed]`: NFST synthetic pilot of 100 applicants in Downloads; see `docs/REFERENCE_ANALYSIS.md` §6 and `docs/DEVELOPMENT_STATUS.md` for the verified defect in the “ineligible” cohort.

The synthetic dataset is **development/testing only** and cannot establish real-world accuracy, authenticity checking or deployment readiness.

---

## 9. Backend, database and storage responsibilities

`[Proposed]` Modular monolith (Python/FastAPI) exposing a versioned REST API (`/api/v1/`) with OpenAPI docs.

Backend modules/services: Authentication & RBAC, Users/Profiles, Institutions & Officer Assignments, Schemes & Rules Engine, Applications & Workflow, Documents, AI Processing Jobs, Verification Reports, Officer Reviews, Sanctions & Simulated Payments, Notifications, Audit Logging, Reports/Analytics, Integrations (mock adapters).

Database (PostgreSQL, SQLAlchemy + Alembic) will normalize at least: users, roles/permissions, student profiles, officer profiles, institutions, jurisdictions/assignments, schemes (with academic-year/version), scheme rules, document requirements, workflow configurations, applications, status history, form responses, documents, processing jobs, extracted fields, verification reports/findings, officer reviews/remarks, correction requests, sanctions, simulated transactions, notifications, audit logs, integration records, model versions, dataset versions.

Storage abstraction: local development storage behind an interface so cloud object storage can replace it later. Uploaded files are never publicly served; downloads are authorised per application/role.

Security/privacy: password hashing, JWT/session handling, backend authorisation + ownership/assignment checks, file type/size/readability validation, path-traversal protection, ORM query safety, input validation, rate limiting on sensitive endpoints, secure CORS, secrets only in env vars, no sensitive values in logs, audit logs for sensitive actions.

---

## 10. Frontend portals

`[Proposed]` A single React + TypeScript + Vite + Tailwind CSS SPA with a shared design system and role-specific areas:

- **Public site:** landing, about platform, scholarship schemes, scheme details/eligibility, how to apply, FAQ, help/contact, student login/register, officer login.
- **Student portal:** dashboard, profile, scheme discovery, eligibility pre-check, new/renewal application form, document upload, preview/submission confirmation, tracking/timeline, correction response, payment status, notifications.
- **Officer portal:** dashboard/queue, application details (student info, documents, AI report, eligibility results, comparison), review remarks, correction request, forward/verify/recommend/decision actions, processing history, reports.
- **Admin portal:** dashboards, users/officers/institutions, scheme & academic-year configuration, rules & document requirements, workflow stages/assignments, application & payment monitoring, audit logs, analytics, settings.

UI/UX direction derived from reference recordings is recorded in `docs/REFERENCE_ANALYSIS.md` §7 (distinct branding; no copying of CAP/Jnanabhumi code, logos, personal data or official look). Every page must be connected to real backend services; no fake data in finished features.

---

## 11. Simulated financial processing

- A separate simulated financial service behind an interface (future real provider must be replaceable).
- Flow: approved application → sanction record → beneficiary details validated with fictional test values → simulated transaction initiated → status pending/processing/success/failed/returned → fictional transaction reference → student dashboard and officer/admin views updated.
- Application status and payment status are independent; approval does not imply payment.
- No bank/PFMS/DBT endpoint is contacted, ever, in this project unless a legitimate authorised integration is explicitly configured later.

---

## 12. Future integration strategy

`[Proposed]` Integration-ready architecture using interfaces and adapters, disabled by default:

- `DocumentProvider` — manual upload adapter (implemented first) and a clearly labelled mock DigiLocker adapter for demonstration; real DigiLocker adapter only if authorised credentials/consent flow exist.
- `PaymentProvider` — simulated provider now; future authorised provider later.
- Institution/registry and identity providers — data imported from official sources with provenance; mock adapters for development only.
- Configuration flags per integration, secrets via environment variables, explicit “simulated/unavailable” states in UI, clear error handling.

No live government integration is claimed in this prototype.

---

## 13. Logical architecture (proposed)

```
Public site | Student Portal | Officer Portal | Admin Portal        (React SPA)
                              |
                      REST API  /api/v1/   (FastAPI)
                              |
  Auth/RBAC | Schemes & Rules | Applications & Workflow | Documents
  AI Jobs & Reports | Officer Reviews | Financial Simulation
  Notifications | Audit Logs | Reports | Integrations (mock adapters)
                              |
        PostgreSQL  +  Secure Document Storage  +  AI/ML pipeline
                              |
        Synthetic dataset generators / evaluation (offline)
```

Deployment: Docker Compose for local/prototype environment; environment-based configuration; migrations via Alembic.

---

## 14. Development phases (summary)

| Phase | Title | Status |
|---|---|---|
| 0 | Project knowledge ingestion | **Complete (this document set)** |
| 1 | System design and architecture | Next |
| 2 | Repository and development foundation | Pending |
| 3 | Database and authentication | Pending |
| 4 | Scholarship scheme management | Pending |
| 5 | Application management | Pending |
| 6 | Document management | Pending |
| 7 | Synthetic data generation | Pending |
| 8 | AI/ML experimentation and implementation | Pending |
| 9 | Officer workflow | Pending |
| 10 | Simulated financial processing | Pending |
| 11 | Complete frontend integration | Pending |
| 12 | Testing and quality assurance | Pending |
| 13 | Deployment and final demonstration | Pending |

Detailed tasks and acceptance criteria: `docs/DEVELOPMENT_ROADMAP.md`. Session-to-session memory: `docs/PROJECT_MASTER_CONTEXT.md`, `docs/DEVELOPMENT_STATUS.md`.

---

## 15. Repository state found in Phase 0

`[Observed]` The GitHub clone `SIH26239-Scholarship-Platform/` contains 105 tracked files (excluding `.git`), clean working tree at `main`:

- `README.md` (describes intended five-scheme structure — **not yet matched by the tree**).
- `01_Scheme_Data/01_Pre_Matric/` — 36 files across official documents, extracted data, eligibility/renewal rules, document requirements, workflow, financial benefits, test cases, institution eligibility.
- `01_Scheme_Data/02_Post_Matric/` — 33 files, but structured research is compact/prose-level; institution registries are header-only; test cases are 21 informal cases.
- `01_Scheme_Data/05_NFST/` — 32 files, structured package based on Revised NFST Guidelines (selection year 2026-27 onwards).
- **Absent:** `03_Top_Class/`, `04_National_Fellowship_ST/`, `05_Other_Assigned_Scheme/`, `02_Common_Data/`, `03_AI_Dataset/`, `04_Rules_Engine/`, `05_Test_Data/`, `DATA_DICTIONARY.xlsx` — although README lists them.
- `ProjectFolder/` (local staging copy) is **incomplete**: only 36 files (all of Pre-Matric + Post-Matric official-document PDFs) and empty directories for the other scheme/common panels; it is behind the GitHub clone.

Detailed comparison: `docs/REFERENCE_ANALYSIS.md` §3.

---

## 16. Reference material reviewed / not available

**Reviewed `[Observed]`:**

- `SIH26239_Complete_Project_Knowledge_Base.docx` (19 Dec 2026, 483 paragraphs; read in full).
- GitHub repository clone and `ProjectFolder` copy (full file listing; key JSON/MD/CSV files read).
- `Supported Dcouments/` — project abstract PDF, Review 0 presentation PDF (11 slides), Review 0 script + HOD question bank PDF (24 pages, read in part), `Simplified Architecture.png`, `Complete System Architecture.png`.
- Screen recording `Screen Recording 2026-12-27 112652.mp4` (~156 s) — seniors’ **CAP (Centralized Academic Platform)** website.
- Screen recording `Screen Recording 2026-12-27 113634.mp4` (~169 s) — **Andhra Pradesh Jnanabhumi** scholarship portal (status/login/instructions screens).
- Synthetic NFST pilot dataset `SIH26239_NFST_Synthetic_Pilot_100_Applicants/` (generator source, README, ground truth, splits, sample document image, dataset summary).
- Andhra Pradesh UDISE+ 2025-26 files in Downloads (quick header/row validation only; four CSVs and schema PDF; not fully analysed).

**Not available / not inspected:**

- No standalone “JVD portal screenshots” were attached; only the Jnanabhumi screen recording above. (No separate JVD screenshot set found.)
- No other college students’ website recordings were attached; only the CAP recording. Earlier recordings in the `Screen Recordings` folder were not part of this task and were not inspected.
- Top Class and NOS official guidelines/notified lists are not in the repository and were not inspected.
- Official guideline PDFs present in the repo were inventoried, but their page-by-page content was not re-verified in Phase 0; the team’s extracted files and knowledge base were used as the source. Source verification is scheduled before seeding rules.
- Andhra Pradesh UDISE+ data was only checked for headers and row counts in Phase 0; no cleaned dataset or pseudocode-to-school mapping exists yet.
- No application source code, tests, database, or deployment files exist to inspect.

---

## 17. Glossary (selected)

- **MoTA** — Ministry of Tribal Affairs, Government of India.
- **ST / PVTG** — Scheduled Tribe / Particularly Vulnerable Tribal Group.
- **NSP** — National Scholarship Portal.
- **NFST** — National Fellowship for Higher Education of ST Students.
- **NOS** — National Overseas Scholarship.
- **UDISE+** — Unified District Information System for Education Plus.
- **AISHE** — All India Survey on Higher Education.
- **HoI / INO / DNO / SNO** — Head of Institution / Institute Nodal Officer / District Nodal Officer / State Nodal Officer.
- **OTR** — One Time Registration (NSP).
- **OCR / NER / TF-IDF / SVM** — Optical Character Recognition / Named Entity Recognition / Term Frequency–Inverse Document Frequency / Support Vector Machine.
- **RBAC / JWT** — Role-Based Access Control / JSON Web Token.
- **DBT / PFMS / SoE / UC** — Direct Benefit Transfer / Public Financial Management System / Statement of Expenditure / Utilisation Certificate.
- **CER / WER** — Character Error Rate / Word Error Rate.
