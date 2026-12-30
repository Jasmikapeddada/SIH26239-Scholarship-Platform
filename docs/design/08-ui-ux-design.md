# 08 — UI/UX Design

> Status: Phase 1 proposal (27 Dec 2026), based on `docs/REFERENCE_ANALYSIS.md` §5, §6, §9. Implements PUB, STU, OFF, ADM frontend requirements and NFR-USE/A11Y. Tokens are starting values to validate visually in Phase 2/11; no CAP or government branding may be copied.

## 1. Design principles

1. **Trustworthy academic prototype.** Calm, document-like surfaces with clear hierarchy; always visibly “Academic prototype — synthetic data; not a government portal; payments simulated; AI advisory only”.
2. **Status clarity over decoration.** Application status, AI/document status and payment status are visually separate chips/sections wherever shown. Every status chip has text + icon (not colour only) and a tooltip explaining it.
3. **Task-first portals.** Public pages market/clarify; authenticated portals optimise for the next action (student: complete/correct/submit; officer: review and decide with evidence; admin: configure/monitor).
4. **No fake functionality.** Buttons exist only when backed by an endpoint; disabled actions carry a reason; no placeholder lorem/“coming soon” in delivered screens (catalogue entries for Top Class/NOS are an honest product state: “Research pending — not open for applications”).
5. **Accessible and responsive** by default: keyboard operability, visible focus, labelled inputs, semantic tables, stacked layouts on narrow screens.

## 2. Visual language (proposed tokens)

| Token | Value (starting point) | Use |
|---|---|---|
| `paper-50` | `#FAF7F0` | public page background / subtle surfaces |
| `paper-100` | `#F3EDE0` | cards on public pages |
| `surface` | `#FFFFFF` | portal content cards |
| `canvas` | `#F6F7F9` | portal app background |
| `ink-900` | `#111B2E` | headings, primary text |
| `ink-700` | `#33415C` | body secondary |
| `ink-400` | `#7A869A` | captions, placeholders |
| `line` | `#DDE2EA` | borders/dividers |
| `primary-700/600/50` | `#1F3A6E` / `#2B4C8C` / `#EAF0FA` | primary actions, links, active nav |
| `accent-600` | `#2F6B4F` (forest green) | confirmations, positive emphasis sparingly |
| `navy-950` | `#0E1A2F` | footer / dark hero section |
| `amber-600` | `#B7791F` on `#FDF3DC` | warnings / correction required / manual review |
| `red-600` | `#B42318` on `#FDECEA` | failures, rejections, destructive |
| `green-700` | `#1E7B4D` on `#E7F6EC` | success/approved/simulated success |
| `info` | `#2B5FA8` on `#E8F1FC` | neutral informational |

- **Typography:** display serif for public hero/section titles and auth card titles (e.g. bundled `Source Serif 4` or `Fraunces` via `@fontsource`), UI sans for everything in portals (e.g. `Inter` or `Public Sans`, bundled locally — no external runtime font dependency). Monospace (`JetBrains Mono`/`IBM Plex Mono` or system mono) for application/transaction/OTR identifiers with copy button.
- **Shape/elevation:** radius `lg=14px` cards, `md=10px` inputs/buttons, `full` for status pills/role cards; shadows subtle (`0 1px 2px rgba(16,24,40,.06)`), 1px `line` borders; generous whitespace, max content width 1200–1280px.
- **Layout:** portal shell = fixed left sidebar (240px, collapsible under 1024px) + top bar (breadcrumb, page context: active academic year/scheme where applicable, notifications bell with unread badge, user menu with role pill). Mobile: sidebar drawer; tables become stacked cards or horizontally scrollable with sticky first column.
- **Originality:** do not reuse CAP logo/name/hero collage/card composition or AP Government emblem/colours layout. Own wordmark: simple abstract seal-like geometric mark + “SIH26239 Scholarship Platform” (text-based), plus visible “Prototype” tag in header.

## 3. Information architecture / route map

### 3.1 Public site (`/`)
| Route | Page | Key content |
|---|---|---|
| `/` | Landing | Prototype notice banner; hero (what it is, who it is for, 5 schemes); “How it works” 5 steps; schemes preview cards; trust/limitations section (AI advisory, simulated payments, synthetic data); footer links + disclaimer |
| `/schemes` | Scheme catalogue | Cards for 5 schemes with status badge: Active (guidelines evidence) / Research pending. Top Class and NOS show “Research pending — not open for applications” with verified one-line note |
| `/schemes/:code` | Scheme detail | Purpose, level, verified eligibility summary, benefits table, document checklist, workflow stages, guideline reference/date and currency notice; CTA “Start application” if active else disabled explanation |
| `/how-to-apply` | Guide | Lifecycle steps, correction loop explanation, pre-check explanation, document preparation tips (no legal advice claims) |
| `/faq`, `/about`, `/help` | Info | Prototype scope, simulated boundaries, disclaimers, contact placeholder (no fake phone numbers; team/guide names) |
| `/login` | Role selection | Two cards: Student, Officer → `/login/student`, `/login/officer`; tiny admin link footnote for seeded admin (`/login/officer` same form, role detected from account; admin lands in admin area) |
| `/login/student`, `/login/officer` | Login form | Email, password (show/hide), submit, forgot password; student: link to register; officer: note “Officer accounts are created by administrator; no self-registration” |
| `/register` | Student registration | Email, full name, mobile (optional), password + confirm, notice that data must be synthetic/fictional |
| `/forgot-password`, `/reset-password` | Password reset | Request + reset with token |

### 3.2 Student portal (`/student/*`, role STUDENT)
| Route | Page |
|---|---|
| `/student` | Dashboard: greeting/ID, profile completeness bar, correction alerts, summary tiles (`Active applications`, `Needs your action`, `Approved`, `Simulated payments`), application cards with action CTA, recent notifications |
| `/student/profile` | Profile form in sections (Personal, Domicile & Category, Family & Income, Disability (optional), Bank linkage declarations), inline validation, completeness hints |
| `/student/schemes` | Scheme discovery (same catalogue, authenticated: Active schemes → “Apply” or “Check eligibility”; pending schemes not actionable) |
| `/student/eligibility` | Pre-check tool: select scheme/year/type → run → per-rule result list (PASS/FAIL/MISSING/MANUAL REVIEW/NOT APPLICABLE with plain messages + sources) + clear “preliminary, not a government decision” callout; link to create application |
| `/student/applications/new` | Wizard: Scheme & type → Eligibility pre-check (optional) → Form → Documents → Review & submit |
| `/student/applications/:id` | Application workspace: header (application no, scheme, type, status chips: Application / AI documents / Payment), step tabs or sections (Form, Documents, AI feedback, Corrections, Timeline); edit allowed in DRAFT/CORRECTION_REQUIRED only; “Submit application” / “Resubmit” primary action |
| `/student/applications/:id/edit` | Form step (within workspace) |
| `/student/applications/:id/documents` | Document slots: per slot card — label, required/conditional/optional state, uploaded doc preview thumbnail, file name/size, AI state chip, upload/replace control, validation messages |
| `/student/notifications` | Notifications list + read actions |
| `/student/payments` (or per-application) | Simulated sanction/payment summary per approved application: amount breakdown, status, fictional txn reference, “SIMULATED” banner |

### 3.3 Officer portal (`/officer/*`, officer roles)
| Route | Page |
|---|---|
| `/officer` | Dashboard: scoped summary tiles (In my queue, AI-flagged, Corrections returned, Processed by me), stage/scheme breakdown |
| `/officer/queue` | Queue: tabs/filters by stage (only stages caller can access), scheme, application type, AI-flagged, sorting; table with application no, student (synthetic), scheme/type, institution, submitted, AI flag count, stage |
| `/officer/applications/:id` | Review workspace (three-pane on wide screens): left = applicant + form + institution; centre = document viewer (file preview + slot selector + version history + extracted fields overlay/side list where available); right = AI findings + rule results + comparisons + review history + timeline; sticky bottom action bar with available actions; correction-request modal with item builder; reject/approve confirmation dialogs requiring reason/remarks per config; finding override dialog with mandatory reason |
| `/officer/reports` | Workload/processing report (scoped) |

### 3.4 Admin portal (`/admin/*`, role ADMIN)
| Route | Page |
|---|---|
| `/admin` | Dashboard: counts (users, applications by status, unassigned applications alert, sanctions/payments simulated status), quick links |
| `/admin/users` | Users list/filters; create officer modal; enable/disable; password reset |
| `/admin/institutions` | Institution registry list + detail editor (eligibility, programs, empanelments with provenance fields) |
| `/admin/assignments` | Assignments list/create/revoke with scope validation |
| `/admin/schemes` | Scheme catalogue admin; schema version list per scheme; create draft (clone), edit config tabs: Details, Rules, Form fields, Documents, Benefits, Workflow; activate/retire with validation errors listed |
| `/admin/applications` | Monitoring table (all), detail read-only, recovery actions (reroute, rerun AI) with confirmation + reason |
| `/admin/finance` | Sanctions list, detail, simulate payment (outcome selector clearly labelled DEMO), retry; transaction history |
| `/admin/audit-logs` | Filterable audit table + CSV export |
| `/admin/integrations` | Provider cards (mode manual/mock, enabled toggle; live disabled with explanation) |
| `/admin/settings` | Allow-listed settings |

Route guards: unauthenticated → `/login/student` (or original path). Authenticated wrong-role → `/forbidden` page with explanation and link to own portal. `must_change_password` → forced `/change-password`.

## 4. Component inventory (Phase 2 base kit)

`Button` (primary/secondary/ghost/danger, sizes, loading, icon), `IconButton`, `Input`, `Textarea`, `Select`, `RadioGroup`, `Checkbox`, `DateInput`, `FileDrop` (slot upload with validation feedback + preview), `Card`, `StatTile`, `StatusChip` (semantic variants: neutral/info/success/warning/danger/simulated), `RoleBadge`, `Badge`, `Alert/Callout` (info/warning/danger/prototype), `DataTable` (sortable header, pagination, empty state, row link), `Pagination`, `Tabs`, `Stepper` (application wizard), `Accordion`, `Modal/Dialog` (focus-trapped, Esc closes), `ConfirmDialog` (with reason textarea option), `Drawer` (mobile sidebar), `Toast` (success/error), `Tooltip`, `Breadcrumbs`, `SidebarNav`, `TopBar`, `NotificationBell`+list, `EmptyState`, `ErrorState`, `Skeleton`, `Timeline` (vertical, coloured dots + text), `DocumentViewer` (image/PDF iframe/img + zoom controls + download), `FindingsList` (grouped by severity, each with explanation + status + override action), `ComparisonTable` (declared vs extracted per field with result chip), `RuleResultList`, `PrintableApplication` (summary print view, Phase 11 maybe), `PrototypeBanner`, `SimulatedBadge`.

Every async feature handles: loading (skeleton/spinner + aria-busy), empty (message + next action), error (message from API `error.message` + retry where safe), success (toast/inline).

## 5. Key wireframes (text)

### 5.1 Public landing (desktop)
```
┌──────────────────────────────────────────────────────────────────────────────┐
│  ◇ SIH26239 Scholarship Platform  [Prototype]      Schemes How it works FAQ   │
│                                              Help   [Student login] [Officer]│
├──────────────────────────────────────────────────────────────────────────────┤
│  PROTOTYPE NOTICE: Academic demo · synthetic data · simulated payments · AI  │
│  advisory only · not a Government of India portal —                           │
├──────────────────────────────────────────────────────────────────────────────┤
│  Scholarship management, made clear.            │  Paper-style illustration  │
│  (serif display)                                │  of document checklist +   │
│  One guided workflow for five Ministry of       │  status timeline cards     │
│  Tribal Affairs schemes — from application      │  (all original artwork)    │
│  to simulated payment tracking.                 │                            │
│  [Student: Start / Check eligibility]  [Officer sign in]                     │
│  Advisory AI findings · Human decisions · Separate application & payment     │
├──────────────────────────────────────────────────────────────────────────────┤
│  How it works:  1 Profile → 2 Check → 3 Apply & upload → 4 AI-assisted       │
│                  officer review → 5 Decision → Simulated payment → Track     │
├──────────────────────────────────────────────────────────────────────────────┤
│  Schemes in scope:  5 cards (status badge Active / Research pending)         │
│  Why this prototype? | What it is not (not official portal, no real money)   │
├──────────────────────────────────────────────────────────────────────────────┤
│  Footer (dark navy): docs, disclaimers, team/guide credit, prototype tag     │
└──────────────────────────────────────────────────────────────────────────────┘
```
Hero should not push scheme cards or the prototype notice off the first viewport; moderate height, real content immediately.

### 5.2 Login role selection (`/login`)
```
        Choose how you want to sign in          (serif)
   ┌───────────────────────────┐   ┌───────────────────────────┐
   │  🎓 Student / Scholar      │   │  🛡 Officer                 │
   │  Apply, upload documents,  │   │  Review assigned           │
   │  fix corrections, track.   │   │  applications, record       │
   │  [Continue as Student →]   │   │  decisions.                │
   └───────────────────────────┘   └───────────────────────────┘
   Officer accounts are created by the administrator (no self-signup).
   Admin sign in uses the officer login.   Prototype · synthetic data only.
```

### 5.3 Student dashboard
```
┌ Sidebar ─────┬───────────────────────────────────────────────────────────────┐
│ ◇ SIH26239   │ Topbar: breadcrumbs · 2025-26 · 🔔3 · [Student badge] Name ▾   │
│ Dashboard    ├───────────────────────────────────────────────────────────────┤
│ Schemes      │ Hello, <Fictional Name>          Student ID: SIM-STU-0001     │
│ Eligibility  │ Profile completeness ▓▓▓▓▓▓▓▓░░ 80%  [Complete profile →]     │
│ Applications │ ┌ Needs your action ────────────────────────────────────────┐ │
│ Profile      │ │ ⚠ 1 correction requested on PM-2025-26-000042  [Open]   │ │
│ Payments     │ └───────────────────────────────────────────────────────────┘ │
│ Notifications│ ┌ Active apps ─┐ ┌ Needs action ─┐ ┌ Approved ─┐ ┌ Simulated │
│              │ │ 2            │ │ 1             │ │ 1         │ │ pay: 1    │
│              │ ┌ Application card ─────────────────────────────────────────┐ │
│              │ │ PM-2025-26-000042 · Pre-Matric · Fresh · 2025-26         │ │
│              │ │ App: [Correction required]  AI docs: [Processed]          │ │
│              │ │ Payment: [Not applicable]   Updated 2 h ago  [Review →]   │ │
│              │ └───────────────────────────────────────────────────────────┘ │
└──────────────┴───────────────────────────────────────────────────────────────┘
```
(Emoji above are placeholders for an icon set, e.g. lucide-react — no emoji in production UI.)

### 5.4 Student application workspace (tabs by section, stepper in wizard)
```
PM-2025-26-000042 · Pre-Matric · Fresh · 2025-26
Status: [Under review — Institution Nodal Officer]  AI docs: [Processed]  Payment: [—]
┌ Form ─┬ Documents ─┬ AI feedback ─┬ Corrections(1) ─┬ Timeline ┐
│ Class IX details:  School: [SYNTHETIC Model School 001 ▾]      │
│ Hosteller: (•) Day  ( ) Hosteller     Previous class passed: [x] │
│ [Save draft]                                 [Submit application] │ (draft)
│                                                                  │
│ Documents tab:                                                    │
│ ┌ Aadhaar proof *  [uploaded  aadhaar_front.png · View] [Replace] │
│ │ AI: [Processed · advisory] findings: [1 warning "low quality"]  │
│ ├ Income certificate *  [ No file uploaded ]  [Upload]  ⚠ required │
│ └ Disability certificate (conditional)  [Not required — disability]│
└──────────────────────────────────────────────────────────────────┘
```
Mismatch/correction callouts are plain language: e.g. “The name on your PG marksheet (“Different Fictional Name”) does not match your profile name. You can upload a corrected document or continue; an officer will review.” Never “rejected by AI”.

### 5.5 Officer review workspace (wide ≥ 1280px)
```
┌ Topbar: queue ← NFST-2026-27-000001 · [Under review: Institution verification]   🔔  User ▾ ┐
├───────────────────────────┬─────────────────────────────────┬──────────────────────────────┤
│ APPLICANT & APPLICATION   │ DOCUMENTS (5/8 selected)        │ AI REPORT & REVIEW           │
│ Student: Fictional …      │ [slot chips: photo ✓ identity ✓ │ Advisory notice ⓘ            │
│ ID: SIM-STU-0001          │  marksheet ✓ … ]                │ Summary: 7 processed, 1 needs │
│ Form fields (read-only)   │ ┌─────────────────────────────┐ │  re-upload · 2 review items  │
│ Institution: SYN-INST-0001│ │                             │ │ Findings (grouped):           │
│  pending_verification ⚠   │ │   document preview          │ │  ● Possible name mismatch     │
│ Rule results:             │ │   (zoom / download)         │ │    Evidence ▸ [Override]      │
│  [MANUAL REVIEW] NF003    │ │                             │ │  ● Missing OTR document       │
│  PASS PM001…              │ └─────────────────────────────┘ │ Comparisons table:            │
│                           │ Extracted fields (confidence)   │  name: declared ≠ marksheet   │
│                           │  student_name  Fictional …      │ Timeline / prior reviews      │
├───────────────────────────┴─────────────────────────────────┴──────────────────────────────┤
│ [Request correction] [Add remark] [Reject…] [Forward to District →]  (only available actions)│
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```
Actions follow configured transitions; destructive/final actions use `ConfirmDialog` with required reason; success refresh updates status chip + timeline.

### 5.6 Admin scheme version editor (tabs)
```
Schemes › Pre-Matric ST › 2025-26 · v1 [ACTIVE]
[ Details ] [ Rules (16) ] [ Form fields ] [ Documents ] [ Benefits ] [ Workflow ]
Rules table: | Code | Rule | Field | Operator | Expected | Severity | Failure | Active |
[+ Add rule]  (disabled when ACTIVE with tooltip: "Create a new draft version to edit")
Banner when ACTIVE: "This version is live. Changes require a new draft version; existing applications keep using this version."
```

## 6. Content, tone and mandatory labels

- Plain English, concise, no legalistic over-claim. Use “preliminary check”, “advisory finding”, “possible mismatch”, “simulated payment”, “fictional/synthetic data”.
- Persistent footer on portals: `Academic prototype (SIH26239) · Not a Government portal · Synthetic data only · Simulated payments · AI findings are advisory; authorised officers decide.`
- Every simulated payment/sanction block has visible `SIMULATED — no real money is transferred` badge.
- AI report card includes advisory notice and “OCR cannot verify certificate authenticity”.
- Scheme currency: display guideline reference/date and “verify current year applicability” note where Open Questions exist (Pre-Matric 2026-27 continuation, Post-Matric 2023 guideline, NFST portal-vs-guideline note is internal only? public shows guideline citation without asserting portal conflict resolution; pending items worded “Subject to verification against current official notifications.”).
- Top Class/NOS: “Research pending — not open for applications” with explanation that official guidelines have not yet been configured. No fake rates/dates.

## 7. Responsive/accessibility requirements (NFR-A11Y-01, PUB-04)

- Breakpoints: `sm 640`, `md 768`, `lg 1024`, `xl 1280`; sidebar collapses below `lg`; officer three-pane stacks vertically (docs above findings) below `xl`; tables scroll horizontally or render as cards.
- Colour contrast ≥ 4.5:1 for text on backgrounds (validate tokens in Phase 2 with automated axe check); focus ring 2px primary-600 + 2px offset visible on all interactive elements; skip-to-content link in every shell.
- Forms: every input has `<label>`, error text `aria-describedby`, invalid `aria-invalid`; error summary on submit with links to fields; never placeholder-as-label.
- Dialogs: focus trap, initial focus, Esc/backdrop closes only for non-destructive; return focus to trigger. Toasts/polite live region for async results.
- Keyboard: all actions reachable; row links focusable; tab order logical; tables have `<caption>`/`scope`.
- Motion: minimal, honour `prefers-reduced-motion`.
- Test tooling: `vitest-axe`/`axe-core` in component tests, Playwright keyboard checks in E2E (Phase 11/12).

## 8. Frontend state/data approach

- Server state via typed API client (fetch wrapper with error normalisation, auth refresh retry once on 401, request id); optional TanStack Query for caching/invalidation per resource (decided Phase 2; if not used, feature hooks manage loading/error state).
- Access token held in memory only; refresh token httpOnly cookie; on page load call `/auth/refresh` (if cookie valid) then `/auth/me`. No personal/sensitive values in `localStorage`.
- Route guards by role from `/auth/me`; server remains the authority (UI hiding is not security).
- Forms: uncontrolled/controlled React forms with schema-based validation hints from `form_fields.validation`; server validates again; display 422 field errors inline.
- Draft autosave: debounce PUT on change (e.g. 1s) with visible “Saved/Unsaved” indicator and conflict handling via `row_version`.

## 9. Pages to prototype first (Phase 11 order)

1. Public landing, scheme catalogue/detail, role selection/login/register.
2. Student shell, dashboard, profile, application wizard (form + docs + submit).
3. Student workspace (AI feedback, corrections, timeline, payments).
4. Officer shell, queue, review workspace with actions.
5. Admin shell, users/assignments, scheme editor read views, monitoring, finance simulation, audit log.
