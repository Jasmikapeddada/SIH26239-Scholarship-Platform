# 09 — Security and Privacy Design

> Status: Phase 1 design (27 Dec 2026). Implements AUTH-01…10, NFR-SEC-01…03, NFR-PRIV-01, AUD-01/02 and the privacy constraints from project instructions. This is a prototype threat model focused on realistic web-application risks and the specific domain risks (cross-student data access, officer scope abuse, unsafe uploads, false AI authority).

## 1. Assets and trust boundaries

| Asset | Notes |
|---|---|
| Student synthetic personal data, applications, documents | Must be visible only to owning student and correctly scoped officers/admin |
| Officer accounts/assignments and scheme configuration | Only admin (or seeded admin CLI) manages; config changes auditable/versioned |
| Verification reports/findings | Advisory; integrity matters (AI finding never silently edited; overrides recorded) |
| Audit logs | Append-only evidence of sensitive actions |
| Credentials/secrets (`DATABASE_URL`, `JWT_SECRET`, etc.) | Environment only, never committed |
| Financial simulation records | Clearly simulated; must never initiate external calls |
| Reference recordings with real personal data | Outside repo; never embedded/copied (OQ-19) |

Trust boundaries: browser (untrusted) → API (authorisation boundary) → DB/storage (trusted internal); worker shares DB/storage and writes through services; no live external integrations.

## 2. Threat model (selected, STRIDE-oriented)

| Threat | Example | Mitigation |
|---|---|---|
| Spoofing | Stolen/replayed token; credential stuffing | Short-lived access JWT (20 min), rotating refresh token in httpOnly cookie, hashed refresh storage, rate-limited login, generic errors, lockout/backoff awareness via rate limit, `token_version` bump on password change/disable |
| Tampering | Student alters another application’s form via guessed UUID; officer edits config to self-approve | Ownership/assignment checks server-side (404/403), UUID unpredictability, admin role separate, active scheme versions immutable, audit log |
| Repudiation | Officer denies action | Append-only `status_history`, `officer_reviews`, `audit_logs` with actor/timestamp/request-id |
| Information disclosure | IDOR on documents/reports; error leakage; logs with PII | Scope-checked queries; 404 for unauthorised; streamed downloads with no caching; no secrets/PII in logs; generic 500; no storage paths returned |
| Denial of service | Large uploads, many login attempts, slow AI jobs blocking requests | Size limits, pagination, rate limits, async worker, request timeouts, body limits |
| Elevation of privilege | Student calls `/admin/*`; officer acts outside stage/scope | Permission dependency + `AccessContext` scope checks; workflow transition validation (actor role + assignment match + stage) |
| Supply chain/secrets | `.env`, model artefacts, credentials pushed | `.gitignore`, `.env.example`, no secrets in repo, review before push |
| Domain: unsafe upload | Malicious file, path traversal filename, MIME spoof | Random storage keys, path containment, magic-byte sniffing, decodable check, non-executable storage, nosniff download headers, no HTML/SVG allowed |
| Domain: AI over-trust | UI showing “Approved by AI”; officer treating OCR as verified | AI outputs labelled advisory, never mutate final status; reports require officer action; no auto-decision path in code; overrides require reason |
| Domain: real data ingestion | User enters real Aadhaar/bank/OTP | UI explicitly instructs synthetic/fictional data only; masked fields only; profile accepts masked bank token; no real identity integrations; validation rejects obvious raw 12-digit Aadhaar/16-digit card patterns with warning? (Phase 3 validation: reject values matching Aadhaar-like 12-digit or long bank-like numbers in identifier fields with message “Use synthetic placeholder only”) |

## 3. Authentication design

### 3.1 Registration and login
- Password policy: min 10 chars, max 128, at least 3 of 4 character classes (letter cases/digit/symbol); checked server-side; reject common/breached-style trivial passwords list (small built-in demo list; not a real breach API). Argon2id via `argon2-cffi` preferred (memory 64 MB, time 2, parallelism 2 configurable); fallback `bcrypt` if environment lacks Argon2, recorded in code. Rehash on login if params changed. Passwords never logged/returned.
- Student registration self-service; officers/admin created only via admin/seed. Login form accepts email+password for any role; `/auth/me` determines landing portal. No user enumeration: login errors identical for unknown email/wrong password/disabled account (disabled also returns generic 401? UX: generic “Invalid email or password” plus audit reason).
- Rate limits (per IP + per email key, in-memory limiter with DB fallback optional): login 10/min/IP and 5/min/email after 5 failures with backoff message (429 Retry-After); register 5/hour/IP; forgot-password 3/15 min/email; reset-password 5/min/IP; refresh 60/min/IP. Test env disables or exposes override settings.
- Forgot password: always 202 generic message; token 32 random bytes hashed in DB with 30-min expiry single use; `dev_token` is returned only when `ENV=development`, `DEV_EXPOSE_RESET_TOKEN=true` and the account is student-only. Addresses for limits and audit come from `TRUSTED_PROXIES` handling (ADR-024).
- Reset/change password revoke all refresh tokens and increment `token_version`.

### 3.2 Tokens and sessions
- Access token: JWT HS256 (secret from env, min 32 bytes; in production required non-default), claims `sub`, `roles`, `token_version`, `iat`, `exp`, `jti`; stored in frontend memory only; sent as `Authorization: Bearer`.
- Refresh token: opaque 48-byte random URL-safe string, stored hashed (SHA-256) in `refresh_tokens`; sent in cookie `refresh_token`: `HttpOnly; SameSite=Strict; Path=/api/v1/auth; Secure` (Secure enabled in production; local http dev configurable `COOKIE_SECURE=false`).
- Rotation: on `/auth/refresh`, validate hash, not revoked/expired, user active, token_version matches; revoke old row (`revoked_at`, `replaced_by_id`), issue new refresh + access. Reuse within 10 s of rotation gets a sibling token, so parallel tabs work (ADR-024); later reuse of an already-revoked token → revoke entire active family for that user/session and return 401.
- Logout revokes the whole session family and clears cookie; admin disable bumps token_version + revokes all refresh tokens; disabled users rejected even with unexpired access token? Access JWT validated statelessly — include `token_version` check in `get_current_user` (DB lookup loads user anyway to resolve roles/permissions), so disabled/version change immediately invalidates access tokens. DB lookup per request is acceptable.
- CSRF: refresh/logout are cookie-authenticated `POST`; `SameSite=Strict` cookie + required custom header (`X-Requested-With: fetch`) check on cookie-auth endpoints; other mutating APIs use Bearer header (not cookie) → not CSRF-susceptible. CORS restricted to configured origins; credentials allowed only for those origins.

## 4. Authorisation model (RBAC + scope + workflow)

### 4.1 Permission codes (seeded)
`profile:read_own`, `profile:update_own`, `application:create_own`, `application:read_own`, `application:update_own`, `application:submit_own`, `application:resubmit_own`, `application:withdraw_own`, `document:upload_own`, `document:read_own`, `document:delete_own_draft`, `document:view_scoped`, `application:read_scoped`, `application:review_scoped`, `finding:override_scoped`, `ai:rerun_scoped`, `payment:read_own`, `notification:read_own`, `report:read_scoped`, `admin:users`, `admin:institutions`, `admin:assignments`, `admin:schemes`, `admin:applications`, `admin:finance_simulate`, `admin:audit_read`, `admin:settings`, `admin:integrations`, `admin:reports`.

Role→permission matrix (seeded defaults):

| Permission | STUDENT | INSTITUTION_OFFICER | DISTRICT_OFFICER | STATE_OFFICER | CENTRAL_OFFICER | SELECTION_COMMITTEE | ADMIN |
|---|---|---|---|---|---|---|---|
| profile/own app/doc/payment/notification perms | ✅ | – | – | – | – | – | – |
| `application:read_scoped`, `document:view_scoped`, `report:read_scoped` | – | ✅ | ✅ | ✅ | ✅ | ✅ | – (admin has admin endpoints) |
| `application:review_scoped`, `finding:override_scoped` | – | ✅ | ✅ | ✅ | ✅ | ✅ | – |
| `ai:rerun_scoped` | – | ✅ | ✅ | ✅ | ✅ | – | – |
| `admin:*` | – | – | – | – | – | – | ✅ |

Stage/action-level rights come from `workflow_transitions.allowed_role_codes` + active assignment match; holding `application:review_scoped` alone does not permit any action on any app.

### 4.2 Enforcement layers
1. **Route dependency:** `require_permission("…")` — 401/403.
2. **Service `AccessContext`:** built per request: `{user_id, roles, permissions, assignments(active)}`. Services never accept raw student ids or officer ids from request body for ownership decisions.
3. **Ownership checks:** student resources filtered by `student_user_id = ctx.user_id` in the same query that fetches by id; absent → 404. Never fetch-then-check patterns that risk omission.
4. **Officer scope query:** as workflow doc §6.1; applied as SQL EXISTS predicate on list/queue/report queries and as Python check on detail/actions. Any application not matching scope → 404.
5. **Workflow validation in service:** `WorkflowEngine.validate_action(workflow, current_stage, action, actor_roles, ctx_scope_matches)`; re-check inside transaction with row lock.
6. **Admin role exclusions:** ADMIN cannot call officer review/action endpoints (no `application:review_scoped`), so admin cannot decide applications. Admin can monitor and recover routing/AI only (audited). Reviewers cannot call `/admin/*`.

## 5. Input validation and output handling

- Pydantic schemas strict on types/enums/lengths; extra fields rejected for mutating payloads; form_data validated additionally against `form_fields` config (unknown keys rejected; required/options/ranges).
- SQL via SQLAlchemy expressions only; no string-built queries.
- Responses serialized via explicit Pydantic models (no arbitrary ORM dict dump); internal fields (`storage_key`, hashes of tokens, password hashes) excluded.
- Uploads: see 06 doc §1.2; extension allow-list per slot ∩ global (`pdf,jpg,jpeg,png`), magic bytes check, size limit enforced while streaming, non-empty, image decode via Pillow verify; SVG/HTML/JS/exe never allowed; stored files never executed; download `Content-Disposition` filename sanitised; `X-Content-Type-Options: nosniff`; image/PDF preview only inline with `Content-Type` set to detected type; PDF served as `application/pdf` (browser PDF viewer; no HTML rendering).
- Frontend renders user/AI text as text (React escaping); no `dangerouslySetInnerHTML`; links from API data validated by client where used.
- Pagination/filter params validated (page≥1, page_size 1…100, sort allow-listed).
- File/path parameters: never accept user-supplied filesystem paths.

## 6. Privacy and data protection (NFR-PRIV-01)

- Synthetic-only policy: UI onboarding/register page and README state clearly “Do not enter real personal data; use fictional/synthetic details only.” No real Aadhaar authentication, DigiLocker, bank, OTP, biometrics.
- Stored identifiers are masked/synthetic: `identity_ref`/bank fields on profile only accept synthetic placeholders (validated format e.g. `SIM-…` or masked `XXXX…` in seed/demo guidance; document images are synthetic only). Fields that look like raw Aadhaar (12 digits) or full bank account numbers in profile identifier inputs are rejected with explanatory 422.
- Logs: structured logging middleware records method, path template (not raw query strings containing filters? filters are ids only), status, duration, request id, user id if authenticated. Never log request bodies for auth/profile/documents; error logs for uploads exclude filenames? Filenames are user input → log sanitized length/hash only. AI worker logs job ids/status, not extracted text.
- Audit metadata contains before/after summaries for config changes; exclude password/hash/token/storage key values.
- Data minimisation in API projections: student detail for officer includes only fields relevant to review; student sees only own; role-specific schemas.
- Planned signature samples (Phase 8) follow `10-signature-verification-design.md` §5: separate consent, encryption, access only for the student and the assigned officer when there is a finding, deletion on withdrawal.
- Reference recordings with real personal data remain outside repository and are not used as assets or fixtures (OQ-19).
- No real external transfers: integration `live` mode unimplemented/rejected; no outbound HTTP calls from payment/document providers; mock providers local.

## 7. Audit events catalogue (AUD-01/02)

Every event stores: actor (user id/role or `SYSTEM`), action code, entity type/id, summary, optional before/after diff (non-secret), request id, ip, user agent, timestamp.

| Area | Actions |
|---|---|
| Auth | `auth.register`, `auth.login_success`, `auth.login_failed` (email hash/last? store attempted email? avoid storing raw unknown email → store truncated/hash + reason), `auth.refresh`, `auth.refresh_reuse_detected`, `auth.logout`, `auth.password_changed`, `auth.password_reset_requested`, `auth.password_reset_completed`, `auth.account_disabled`, `auth.account_enabled` |
| Admin users | `user.officer_created`, `user.status_changed`, `user.password_reset_by_admin` |
| Registry/assignments | `institution.created/updated`, `institution_eligibility.updated`, `program.created/updated`, `empanelment.created/updated`, `assignment.created`, `assignment.revoked` |
| Scheme config | `scheme.created/updated`, `scheme_version.created/updated/activated/retired`, `rule.created/updated/deactivated`, `form_field.*`, `document_requirement.*`, `benefit_component.*`, `workflow.updated` |
| Applications | `application.created`, `application.updated`, `application.submitted`, `application.resubmitted`, `application.withdrawn`, `application.deleted_draft`, `application.stage_changed`, `application.approved`, `application.rejected` |
| Documents | `document.uploaded`, `document.superseded`, `document.deleted_draft`, `document.viewed` (download/preview) |
| AI | `ai.job_queued`, `ai.job_started`, `ai.job_completed`, `ai.job_failed`, `ai.rerun_requested`, `finding.overridden` |
| Review | `review.action_recorded` (action, stage), `correction.requested`, `correction.resolved` |
| Finance sim | `sanction.created`, `payment.simulated_initiated`, `payment.simulated_completed`, `payment.retry_requested` |
| Admin ops | `application.rerouted`, `integration.updated`, `setting.updated`, `audit.exported` |

Audit write failure in a critical mutation should fail the transaction (audit is part of correctness) except for read-only `document.viewed` logging can be best-effort? Keep audit writes inside same transaction where feasible; for downloads write audit before streaming (fail closed).

## 8. Configuration, secrets, headers

- `.env` git-ignored; `.env.example` contains placeholder keys only. Production requires explicit non-default `JWT_SECRET`; settings validator refuses weak/default secret when `ENV=production`.
- No credentials in code/tests/docs; test fixtures use obviously fake values.
- Security headers middleware (API + nginx frontend): `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy` minimal; CSP for SPA (`default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'` — Vite dev needs relaxed; production tighten with hashed assets); HSTS only if served via HTTPS (deployment note).
- CORS: explicit allowed origins from settings, allowed methods/headers, credentials true only for listed origins.
- Swagger `/docs` disabled in production unless enabled.
- Dependency hygiene: pinned versions in requirements/package-lock; `pip-audit`/`npm audit` run manually at Phase 12 (no automated external service required).

## 9. Rate limiting and abuse controls (prototype-appropriate)

- Simple sliding-window limiter in backend (per-process dict; sufficient for single API process) keyed by `(route_group, ip)` / `(auth, email_hash)`; returns 429 + `Retry-After`; limits configurable via settings and relaxed in tests.
- Upload per-user rate (e.g. 30/hour) and per-application slot version cap sanity (e.g. 20 versions/slot configurable? soft cap; log warning beyond 10) to avoid abuse.
- `request_id` propagated in logs; no stack traces in responses.

## 10. Secure defaults for specific risky features

- **Officer override of AI finding:** only accessible with scope; reason mandatory (1–1000 chars); original finding remains; audit + review metadata link.
- **Approval/rejection:** action validated in transaction with row lock; reason required for rejection; approval creates sanction; cannot approve already-terminal app.
- **Admin config edits:** draft versions only; activation validated; audit diff stored (excluding large JSON bodies? store changed top-level keys summary plus key fields).
- **MockDigiLocker / payment simulations:** fail closed unless explicitly enabled in `integration_configs`; UI shows DEMO; records limited to summaries.
- **Forgot password dev helper:** only when `ENV=development`; never in production/test docs confusion.

## 11. Security testing requirements (Phase 12, written now for tests to follow)

| Test | Expectation |
|---|---|
| Student A reads/modifies/downloads Student B application/document/notification/payment | 404/403 for every endpoint and ID substitution |
| Student calls officer/admin endpoints | 403 |
| Officer with assignment for Scheme X / Institution Y / State Z accesses app outside scope (different scheme, institution, domicile State) | 404 |
| Officer with expired/revoked assignment accesses queue/detail/act | 404/403 |
| Officer performs action not in workflow for current stage or role not allowed | 409/403 |
| ADMIN calls officer review/action endpoints | 403 |
| Disabled user with valid access token / revoked refresh reuse | 401 |
| Password change invalidates old tokens; refresh rotation reuse revokes family | 401 |
| Login brute force / register spam | 429 with Retry-After |
| Upload: wrong extension, fake MIME, oversized, empty, corrupt image, SVG/HTML, traversal filename, duplicate checksum | rejected with 413/415/422 or flagged; stored key random; no path escape |
| Download response headers (nosniff, disposition, no-store) | verified |
| Submit with missing mandatory docs/fields | 422 details; no DB state mutation |
| Payment before approval / live provider mode | impossible/rejected |
| Error responses/logs do not contain password/hash/token/storage path/stack trace | verified |
| Audit rows exist for each catalogue action with actor/time | verified |

## 12. Known accepted limitations (prototype)

- No MFA, no external IdP, no email/SMS verification (in-app notifications only; email outbox mock).
- Rate limiting is per-process in-memory (resets on restart; adequate for single-instance prototype).
- No antivirus scanning or PDF deep parsing; upload validation is type/size/decodability based.
- Virus/forgery/authenticity detection is explicitly out of scope; AI is advisory.
- HTTPS termination is deployment responsibility; local Docker runs HTTP.
- Synthetic data only; no formal DPIA/GDPR-style compliance is claimed because no real personal data is processed.
