# Phase 1 — System Design and Architecture: Index

> **Status:** In progress (started 27 December 2026). Design baseline derived from `docs/REQUIREMENTS.md`, `docs/SCHEME_WORKFLOW_SUMMARY.md`, `docs/OPEN_QUESTIONS.md` and the accepted decisions in `docs/TECHNICAL_DECISIONS.md`.
> **Labels:** `[Design]` committed design for Phase 2+; `[Pending verification]` cannot be finalised until the linked open question is resolved; values never invented for policy.

| # | Document | Covers |
|---|---|---|
| 01 | [`01-system-architecture.md`](01-system-architecture.md) | Component boundaries, repository layout, runtime topology, request/data flows, config, logging, error model |
| 02 | [`02-database-design.md`](02-database-design.md) | Entity model, tables/columns/constraints, enums, indexes, versioning and audit rules |
| 03 | [`03-api-contract.md`](03-api-contract.md) | Conventions, error envelope, pagination, complete endpoint inventory by role/module |
| 04 | [`04-rules-engine-design.md`](04-rules-engine-design.md) | Rule schema, operators, evaluation context, outcome aggregation, exceptions, fixture format, persistence |
| 05 | [`05-workflow-routing-design.md`](05-workflow-routing-design.md) | Application lifecycle, workflow config, transitions/actions, correction loop, officer routing and scoping, provisional per-scheme chains |
| 06 | [`06-document-ai-pipeline-design.md`](06-document-ai-pipeline-design.md) | Document storage, upload validation, async job lifecycle, AI module interfaces, report schema, confidence, versioning |
| 07 | [`07-synthetic-data-design.md`](07-synthetic-data-design.md) | Generator architecture, fictional data rules, scenario catalogue, defect encoding, augmentation, splits, outputs, validation |
| 08 | [`08-ui-ux-design.md`](08-ui-ux-design.md) | Information architecture, route map, design tokens, component inventory, wireframes, states, accessibility |
| 09 | [`09-security-design.md`](09-security-design.md) | Threat model, auth flows, RBAC matrix, ownership/assignment enforcement, upload safety, secrets, audit events |
| 10 | [`10-signature-verification-design.md`](10-signature-verification-design.md) | Planned student signature check: limits, method, data, consent, storage, access |

## How requirements are mapped

| Requirement group | Primary design doc(s) |
|---|---|
| AUTH-01…10 | 09, 02, 03 |
| PUB, STU | 08, 03 |
| CFG, ELIG | 04, 02, 03 |
| APP | 05, 02, 03 |
| DOC | 06, 09, 02 |
| AI | 06, 07, 02, 10 |
| OFF | 05, 08, 02 |
| ADM | 03, 02, 08 |
| FIN | 05, 02, 06 |
| NOT, AUD, REP | 02, 05, 08 |
| INT, SYN | 06, 07 |
| NFR, E2E | 09, 01, 06, 08 |

## What Phase 1 does NOT decide

- No official rules, rates or officer designations are added here. Scheme configuration content is seeded in Phase 4 from `01_Scheme_Data/` research and remains `[Pending verification]` where listed in `docs/OPEN_QUESTIONS.md`.
- Top Class and NOS: catalogue entries only, status `research_pending`, no active scheme version/workflow (OQ-21 resolved option a).
- OCR engine choice/thresholds and classifier model suffix are Phase 8 evaluation outcomes; only interfaces are fixed here.
- Visual design tokens in doc 08 are starting proposals to be refined when implementing Phase 2/11.
