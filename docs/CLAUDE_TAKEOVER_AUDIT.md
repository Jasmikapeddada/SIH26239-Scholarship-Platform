# SIH26239 — Claude Takeover Audit

> **Date:** 29 December 2026. **Scope:** Phase A (Recover). No application code was changed.
> **Method:** source reading, plus runs in a scratch copy: pytest, ruff, ESLint, Vitest, Vite build, Alembic and the live API on PostgreSQL 16, and dependency audits.
> **Working rule from the project owner:** all work stays in this local project folder. Nothing is pushed to GitHub without the owner's explicit approval.

**Labels:** VERIFIED COMPLETE · IMPLEMENTED BUT NOT VERIFIED · PARTIALLY IMPLEMENTED · NOT IMPLEMENTED · BLOCKED · NEEDS POLICY VERIFICATION

> **Update, end of Phase 6:** no change to the open items.
> 
> **Update, end of Phase 5:** D7 is fixed.
> 
> **Update, end of Phase 4 (29 December 2026):** fixed: D1–D6, D8, D9, D11, S1–S4. Open: D7 (Phase 5), D10 (Phase 9), S5–S7 (Phase 12). Top Class and NOS are on hold by the owner's decision. The text below is the audit as first written.

---

## 1. Summary

- Phases 0–3 are real and mostly sound. Phase 4 is substantially built but **not complete**, although earlier documents say it is. Phases 5–13 have no working feature yet.
- The folder was incomplete. 79 missing files (scheme research and project settings) were restored and one empty file was refilled, so the test suite now runs from this folder alone.
- Results on the completed folder: **184 backend tests and 43 frontend tests pass**; lint and production build are clean.
- The tests do not catch several real defects. The most serious are a crash on the Post-Matric fresh application configuration, shared rate limits, and sign-out when two tabs are open (section 7).

## 2. Actual repository structure

| Path | Contents |
|---|---|
| `01_Scheme_Data/01_Pre_Matric` | Full research package |
| `01_Scheme_Data/02_Post_Matric` | Research package; eligibility and renewal rules are prose only |
| `01_Scheme_Data/05_NFST` | Full research package. The README calls this `04_National_Fellowship_ST`; tests and scripts use `05_NFST` |
| `backend/` | FastAPI, SQLAlchemy 2, two Alembic migrations (26 tables), rules/benefit/document/institution engines, seed, tests |
| `frontend/` | React 18, strict TypeScript, Vite, Tailwind; public, auth, student, officer and admin pages |
| `docs/` | 11 documents, `design/` (10 files), and this audit |
| `scripts/` | A README only |
| `.github/workflows/ci.yml` | Lint, test and build jobs |

**Absent:** `03_Top_Class`, NOS research, `02_Common_Data`, `03_AI_Dataset`, `04_Rules_Engine`, `05_Test_Data`, `DATA_DICTIONARY.xlsx`. The README lists them. The rules engine lives in `backend/app/engines/`, so a second one must not be created.

## 3. What Phase A changed

1. Saved a full backup of the folder as it was received, outside this folder: `backups/ProjectFolder_before_PhaseA_2026-12-29.zip`.
2. Restored 79 files from the project's own Git history (commit `dc9ec4a`), each compared byte for byte: Post-Matric research, NFST research, Pre-Matric institution eligibility, `.gitignore`, `.env.example`, `.editorconfig`, both `.dockerignore` files and the CI workflow.
3. Refilled `01_Pre_Matric/05_Application_Workflow/application_flowchart.mmd`, which was 0 bytes.
4. Added this audit and corrected the status documents.

No existing source file was overwritten. The folder received has no `.git` directory, so `git status`, `git diff` and a checkpoint commit were not possible here; the backup is the checkpoint.

## 4. Phase-by-phase status

| Phase | Reported | Finding | Evidence |
|---|---|---|---|
| 0 Knowledge | Complete | VERIFIED COMPLETE | Documents present and consistent with the abstract |
| 1 Design | Complete | VERIFIED COMPLETE | 10 design files, detailed enough to build from |
| 2 Foundation | Complete | VERIFIED COMPLETE, except Docker | Lint, tests and build pass. Docker Compose is IMPLEMENTED BUT NOT VERIFIED: no Docker engine was available |
| 3 Database and auth | Complete | PARTIALLY IMPLEMENTED | Migrations, seed, login and role checks work. D2, D3, S1–S3 need correction |
| 4 Schemes | Complete | PARTIALLY IMPLEMENTED | Three of five schemes configured; D1 breaks one; no 2026-27 version for two |
| 5–6, 8–13 | Pending | NOT IMPLEMENTED | No application, document, AI, officer or payment code. Rules, benefit and completeness engines exist but no API calls them |
| 7 Synthetic data | Pending | NOT IMPLEMENTED | The NFST pilot described in the docs was not supplied |

## 5. Verified features

- Migration upgrade, `alembic check`, full downgrade and re-upgrade on PostgreSQL 16.
- Seed is idempotent: 36 States/UTs, 7 roles, 29 permissions, 5 catalogue entries, 3 scheme versions.
- Argon2id passwords, short-lived in-memory access token, rotating hashed refresh cookie, reuse detection.
- Backend enforcement on the admin scheme list: anonymous 401, student 403, officer 403, admin 200.
- Scheme versions move draft → active → retired; only drafts are editable; changes are audited.
- The rules engine never auto-fails on missing data and separates PASS, FAIL, MISSING_INFORMATION, MANUAL_REVIEW and NOT_APPLICABLE.
- Regenerating the three scheme configurations from the research gives the same content as the committed files.
- No scheme data is hardcoded in frontend pages; sample data is confined to test files.

## 6. Tests

| Check | Result |
|---|---|
| Backend pytest | 184 passed (123 engine, 61 API/auth/seed/migration) |
| Ruff | Clean |
| Frontend ESLint, Vitest, build | Clean, 43 passed, success |
| Python dependency audit | No known vulnerabilities |
| npm audit | 10 (4 moderate, 3 high, 3 critical) when development tools are included |
| Docker Compose | Not run: no Docker engine available |

Runs used Python 3.13 and Node 22; the project targets Python 3.11.

**Gaps:** API tests use SQLite, not PostgreSQL. No test requests the Post-Matric student configuration, which is why D1 was missed. Limiter tests do not use two client addresses. There are no browser end-to-end tests. CI does not lint `alembic` or `scripts`.

## 7. Defects confirmed by running the code

| ID | Priority | Defect | Where |
|---|---|---|---|
| D1 | High | Post-Matric **fresh** configuration returns HTTP 500. The options of `form.top_class_transition` are a sentence instead of a list. The shared validator accepts it | `post_matric_2025_26.json`, `build_scheme_configs.py`, `app/seed/scheme_config.py` |
| D2 | High | Login, registration, refresh and reset limits use one fixed key instead of the visitor's address. After 5 registrations in an hour, a different address was refused | `app/api/v1/auth.py` |
| D3 | High | Two tabs refreshing together: the second is treated as token theft and every session is revoked. Reproduced: one 200, one 401, then the surviving tab also got 401 | `auth_service.refresh_session` |
| D4 | High | With both parents declared and one income missing, the total silently uses the one given. The ₹2.5 lakh check could pass on incomplete data | `app/engines/rules/derived.py` |

### Found by reading; to be corrected in the phase shown

| ID | Priority | Issue | Phase |
|---|---|---|---|
| D5 | High | The portal sidebar is hidden on small screens with no replacement menu, so phone users cannot navigate | 4 |
| D6 | Medium | NFST tenure rules use 5 years for everyone, but the guideline gives M.Phil 2 years | 4 |
| D7 | Medium | Some rule inputs have no matching profile column, e.g. `profile.bank_account_type`, `profile.bank_linkage_status`. They would stay "missing" for every student | 5 |
| D8 | Medium | A scheme can be marked active with no active version | 4 |
| D9 | Medium | nginx has no upload size setting. Its 1 MB default would block the planned 10 MB uploads | 6 |
| D10 | Medium | Demo officers are assigned to NFST only, although District and State stages belong to Pre-Matric and Post-Matric | 9 |
| D11 | Low | Public pages show internal notes such as "OQ-12" and "ADR-021" | 4 |

## 8. Security

| ID | Priority | Issue |
|---|---|---|
| S1 | High before deployment | Docker Compose defaults to development mode, where forgot-password returns the reset token to whoever asks, **including for the administrator**. Safe on one laptop, unsafe on any shared server |
| S2 | High before deployment | Production mode accepts the sample `JWT_SECRET` from `.env.example` |
| S3 | High before deployment | Compose forces `COOKIE_SECURE=false`, even with `ENV=production` |
| S4 | Medium | Behind nginx the API sees only the proxy's address, which affects both limits and audit records. Fix together with D2, trusting only the known proxy |
| S5 | Medium | No Content-Security-Policy header |
| S6 | Medium | Audit records are append-only by convention, not enforced by the database |
| S7 | Medium | Vulnerable development-only npm packages need upgrading |

**In order:** database access goes through SQLAlchemy, no unsafe HTML rendering was found, tokens are not kept in browser storage, no full Aadhaar or bank account columns exist, and the restored settings files hold only sample development values.

**Privacy:** the reference portal recordings show a real student's personal details. They must stay out of the repository, datasets, screenshots and documents.

## 9. Architecture

- The modular design is good and is kept. No rewrite is needed.
- `scheme_service.py` has 1,903 lines and mixes public reads, admin writes and cloning. Split it only when it is next changed.
- React Hook Form, Zod and TanStack Query are in the brief but not installed. Phase 5 forms are the right point to add them.
- Backend dependencies are version ranges without a lock file, so installs can differ over time.

## 10. Documentation inconsistencies

- Phase 4 was marked complete; the changelog had no Phase 4 entry; the README still describes Phase 3.
- Documents say GitHub is the master copy and work is pushed there. The owner's current rule replaces this: the local folder is the working copy.
- The README folder tree does not match the real folders (section 2).

## 11. Local versus GitHub

| | Local folder | GitHub `main` (`9d193a1`) |
|---|---|---|
| Application code | Phases 2–4 | Removed intentionally by the owner; Phases 2–3 remain in Git history |
| Phase 4 | **Only copy found** | Never committed |
| Scheme research | Complete for three schemes after Phase A | Complete for three schemes, except the Post-Matric official PDFs |

GitHub was only read. Nothing was changed there.

## 12. Policy items — NEEDS POLICY VERIFICATION

| Item | Position |
|---|---|
| Pre-Matric, Post-Matric 2026-27 | No version exists for 2026-27. News reports mention a proposed income limit of ₹4.5 lakh; no approval was found. Keep ₹2.5 lakh until an official order is supplied |
| Top Class | BLOCKED on rules in this project. A guideline for 2021-22 to 2025-26 was located on a college website; it needs checking against the ministry original and its 2026-27 status |
| NOS (fifth scheme) | BLOCKED on rules in this project. A PIB release of 27 November 2026 was located; the full guideline is still needed |
| Post-Matric rules | Converted from prose; still to be checked line by line against the 2023 guideline |
| NFST | Portal and guideline differ on 55% marks; contingency and HRA amounts are reference only |

Located sources: [Top Class guideline copy](https://www.ihmctkovalam.ac.in/wp-content/uploads/2025/07/National-ST-Scholarship-Scheme-Guidelines-with-265-Institution-List.pdf) · [NOS PIB release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2342523&reg=3&lang=2) · [Income limit proposal](https://vajiramandravi.com/current-affairs/expansion-of-sc-st-scholarships/)

## 13. Recommended next phase: finish Phase 4

1. Fix D1 and make the validator reject it; test every scheme for fresh and renewal.
2. Fix D2 with S4, then D3, each with a test that fails before the fix.
3. Fix D4, D5, D6, D8 and D11.
4. Fix S1–S3.
5. Verify Top Class and NOS rules from official sources, then configure them. Anything unconfirmed stays marked for manual review.
6. Decide the 2026-27 position for Pre-Matric and Post-Matric.
7. Re-run all checks on PostgreSQL and update the documents.

Phase 5 (applications) starts only after this and the owner's go-ahead.
