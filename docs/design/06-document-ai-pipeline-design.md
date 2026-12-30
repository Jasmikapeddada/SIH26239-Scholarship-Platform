# 06 — Document Management and AI Pipeline Design

> Status: Phase 1 design (27 Dec 2026). Implements DOC-01…10, AI-01…13, INT-01…04. ADR-005, ADR-006, ADR-007, ADR-010, ADR-013.
> No models, thresholds or engines are fixed here as final: interfaces and data contracts are fixed; model/engine selection is Phase 8 by measured evaluation (OQ-16, OQ-18).

## 1. Document storage

### 1.1 `StorageService` interface (`app/services/storage.py`)
```python
class StorageService(Protocol):
    def save(self, key: str, data: BinaryIO, *, max_bytes: int) -> StoredObject: ...
    def open(self, key: str) -> BinaryIO: ...
    def delete(self, key: str) -> None: ...          # drafts only
    def exists(self, key: str) -> bool: ...
```
`LocalFileStorage(root: Path)` implementation:
- Resolves `root / key` and verifies the resolved path stays inside `root` (no `..`, no absolute keys).
- Keys are server-generated: `{YYYY}/{MM}/{uuid4().hex}{normalized_ext}`. Original filename never used in path.
- Files stored outside any web-served directory; API streams them through authorised endpoints only.
- Atomic write (temp file in same dir → `os.replace`), fsync optional; directory permissions restricted; file size enforced during copy.

### 1.2 Upload validation (`DocumentService.upload`)
Order: auth & ownership → application state check (`DRAFT` or `CORRECTION_REQUIRED`) → slot exists in active config for application type → size limit (`MAX_UPLOAD_MB` or slot `max_size_mb`, default 10 MB) → extension allow-list from `document_requirements.accepted_formats` → **content sniff** (magic bytes via `python-magic`/Pillow `Image.open().verify()` or manual signature sniff: `%PDF-`, JPEG `FF D8 FF`, PNG `89 50 4E 47`) must be consistent with extension → non-empty → compute SHA-256 during streaming → store → DB row (new `version_no`, previous current set `is_current=false, superseded_at=now()`) → if checksum already present among current docs in same application, create info finding/flag (not rejection) → audit `document.uploaded`.

Rejections: 413/415/422 with precise error `details` (`field: "file", issue: "..."`). Invalid file removed before DB insert. Filenames sanitised (`os.path.basename`, strip control chars, cap length 200) and stored only as metadata. PDFs are validated by header only in Phase 6; rendering/OCR of PDF pages is a Phase 8 extension (if not implemented, the requirement/report must mark PDF slots as manual review for image-only flows; interface `OCRPageLoader` handles PDF by rasterising if a library is available — `[Pending verification]` OQ-18).

### 1.3 Authorised download
Checks: student owner → allowed for any app status; officer → must have stage/queue visibility or historical participation for that application (active assignment matching, or recorded review by same officer? default: active matching assignment for the app’s scheme+scope regardless of current stage, so past reviewers can revisit; record decision) ; admin → always. Audit `document.viewed`. Headers: `Content-Type` from sniffed mime, `Content-Disposition: inline|attachment; filename="..."`, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`.

**As built in Phase 6 (ADR-026):** `app/services/storage.py`, `upload_check.py` and `document_service.py`. PDFs are opened with `pypdf` (not only the header), and locked ones are refused, because OCR could not read them. The `processing_jobs` table arrives with the worker in Phase 8.

## 2. Asynchronous processing job

### 2.1 States
`QUEUED → RUNNING → COMPLETED | FAILED | NEEDS_REUPLOAD`. Worker claims with `SELECT … WHERE status='QUEUED' AND available_at<=now() ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 1`, sets `RUNNING`, `worker_id`, `started_at`, `heartbeat_at`; commits; processes; updates in short transactions; heartbeat updated during long loops.

Recovery: a reclaimer marks `RUNNING` jobs with `heartbeat_at < now() - 5 min` as `QUEUED` if `attempts < max_attempts` else `FAILED`. Retries: exception → `attempts += 1`; if attempts < max → `QUEUED` with `available_at = now() + backoff(attempts)` (e.g. 30s, 2m); else `FAILED` with safe `last_error` summary.

`NEEDS_REUPLOAD`: all docs processed but at least one mandatory/current doc could not be decoded/OCR’d at all (no usable result); still counts as job finished; application moves to review with report `needs_reupload`, `ai_status=NEEDS_REUPLOAD`, student notified. Officer decides.

### 2.2 Job payloads
- `initial_processing`: all current documents of revision at submit.
- `document_rerun`: only documents newer than the previous processed revision (or listed by id from resubmission diff), plus application-level comparison/report regeneration.
- `full_rerun`: all current documents + comparisons + report.
Exactly one active job per document enforced by partial unique index; a job per application is created; per-document results are keyed by `(document_id, job_id)` so re-runs never overwrite history.

### 2.3 Completion actions (worker → service)
On success/finish:
- Update document-level AI state summary on the application (`ai_status = COMPLETED`, or `NEEDS_REUPLOAD`/`FAILED`), set `status=UNDER_REVIEW` if `AI_PROCESSING`, set `current_stage_key` = first review stage from workflow (or `correction_request.return_stage_key` on resubmission), evaluate `RoutingService`, append `status_history` (to `UNDER_REVIEW`) — worker uses a dedicated service call `ApplicationProcessingCompleted` so all status mutations still flow through workflow rules and history, with `actor_role='SYSTEM'`.
- If no active review stage configured for the workflow (config error) → keep `AI_PROCESSING`? No: fail safe to `UNDER_REVIEW` + `is_unassigned=true` + reason `no_review_stage` and alert admin (never lose application).
- Notifications (`ai_completed`/`ai_failed`) and audit (`ai.job_completed`).

## 3. AI pipeline modules (interfaces in `app/ai/`)

```
ai/
  preprocessing/    # ImagePreprocessor
  classification/   # DocumentClassifier
  ocr/              # OCREngine, engine adapters
  extraction/       # FieldExtractor, normalizers
  matching/         # FieldMatcher, comparison rules
  signature/        # planned, see 10-signature-verification-design.md
  reporting/        # ReportBuilder
  registry.py       # active versions / pipeline config
  pipeline.py       # orchestration for one document + one application
```

Protocols (dataclasses in `app/ai/types.py`):
- `ImagePreprocessor.run(image_path) -> PreprocessResult(processed_path, quality: QualityMetrics, steps: list[str], strategy: str)`
  - `QualityMetrics`: width, height, mode, blur_score (variance of Laplacian), contrast (std/range), brightness mean, estimated skew (degrees, via Hough/minAreaRect or projection profile), noise estimate, is_grayscale_like, dpi guess None.
  - Strategy: deterministic rule table from metrics (e.g. low contrast → CLAHE; blur below configurable threshold → mild denoise + unsharp only when it improves OCR validation; skew beyond threshold → deskew). Original image always retained in storage; processed image written to worker cache/temp (not exposed via API) and optionally referenced in report metrics. Garbage-collect temp.
- `DocumentClassifier.predict(image_path) -> ClassificationResult(predicted_class, confidence, scores: dict[str,float], model_version_id)`
  - Baseline candidates: TF-IDF (word 1–2 grams + char_wb 3–5 grams, sublinear_tf) + LinearSVC (with calibrated probabilities via Platt/CalibratedClassifierCV or decision-margin→confidence documented) vs TF-IDF + Multinomial/Complement Naive Bayes; optional LogisticRegression. Selection on validation split only; test split reported once. Saved artifacts (vectorizer + model + label map) under `backend/app/ai/classification/artifacts/` or configured `AI_MODEL_DIR` (git-ignore large binaries; retrain script reproducible from dataset version).
  - Predicts among the document classes configured in `document_requirements.expected_document_type` + an `unknown/other` class when trained with negatives if data supports. If no trained model loaded → classification is `unavailable` and report adds `MANUAL_REVIEW` info; never blocks submission.
- `OCREngine.extract_text(image_path) -> OCRResult(engine, engine_version, pages: [PageResult], raw_text, normalized_text, mean_confidence, confidence_bands, error)`
  - `PageResult`: width, height, lines/blocks with text and boxes where available, mean confidence.
  - Primary proposal PaddleOCR (`en` for synthetic English documents; language expansion later); benchmark Tesseract/EasyOCR if installable (OQ-18). Engine chosen by Phase 8 evaluation on CER/WER/runtime; adapters keep interface stable. If requested engine unavailable, setting selects fallback engine only if explicitly configured; otherwise job reports OCR unavailable.
  - Confidence: store engine-reported score as-is with engine name; `confidence_bands` counts of words/blocks in configured bands. Bands/thresholds are **configurable settings calibrated in Phase 8**; no numeric threshold is asserted before then.
- `FieldExtractor.extract(document_class, ocr_result, image) -> list[ExtractedField]`
  - Per-class parser registry: label/value pair regexes and normalisers; optional spaCy NER for names/orgs only if evaluation shows improvement over regex baseline (component recorded `method='ner'`).
  - Normalisation: trim/collapse whitespace, case-fold for comparison, Unicode NFKC, date parsing to ISO (multiple formats; invalid → keep raw + flag), numeric cleaning for amounts/percentages, name normalisation (remove titles/punctuation, retain initials), CGPA/percentage parse. Every value keeps `raw_value` and `normalized_value`.
  - Each field: `field_key`, raw, normalized, type, confidence (from OCR block/label match), page/bbox where available, `method`.
- `FieldMatcher.compare(field_key, values: list[SourceValue], config) -> ComparisonResult`
  - `SourceValue(source_type: 'declared'|'document', source_id, label, value)`.
  - Normalisers per field type (name, dob, amount, category, institution name, exam code…).
  - Scores: exact == 1.0; else max of normalised Levenshtein ratio, Jaro-Winkler, token-set overlap (token sort ratio via difflib/rapidfuzz implement in pure Python if dependency avoided) — chosen per field type in config. Initial proposal thresholds as **settings** (`MATCH_THRESHOLD`, `MISMATCH_THRESHOLD`, per-field overrides) calibrated in Phase 8; defaults must be explicitly marked provisional in settings comments and evaluation report.
  - Result: `MATCH` (all comparable present agree), `POSSIBLE_MISMATCH` (below mismatch threshold), `AMBIGUOUS` (between thresholds, or one source missing/low confidence), never a rejection.
- `ReportBuilder.build(application, documents, results, settings) -> ReportPayload` (§5).

## 4. Per-document processing sequence

1. Load current document bytes from storage into worker temp file; confirm checksum/size/mime still valid.
2. Decode image via OpenCV (or PDF rasterise if implemented). Decode failure → document result `unreadable` with error; continue other docs.
3. Preprocess → quality metrics + processed image path.
4. Classify → compare predicted class to slot’s `expected_document_type`; mismatch/low → findings (`classification_mismatch`, `wrong_document_type`).
5. OCR → store `ocr_results` (raw/normalized text, confidence, optional boxes). Empty/very low text → `unreadable_document`/`low_quality_image` findings.
6. Extract fields → store `extracted_fields`; low confidence fields → `low_confidence_extraction`.
7. Persist per-doc results; continue next doc.

Then application-level:
8. Completeness evaluation (04 doc §9) over current documents.
9. Cross-document comparisons: declared form/profile values vs extracted values per comparison rules (below), plus document-to-document checks (name on marksheet vs ST certificate vs OTR where present).
10. Map verified/extracted values into rule context as `documents.*` facts; run eligibility/renewal evaluation for the app (persist `rule_evaluations` with application_id, overriding the pre-check record via a new row).
11. Build report + findings (persist); update app AI status; enqueue completion actions (§2.3).

**Comparison field list (v1 design; per-scheme final list configured, no policy invented):**
| Field | Compared against | Doc classes typically involved |
|---|---|---|
| Applicant name | `users.full_name` | identity_document, date_of_birth_proof, st_caste_certificate, pg_marksheet, qualifying_test_certificate, nsp_otr |
| Date of birth | `profile.dob` | date_of_birth_proof, identity_document |
| Category / tribe | `profile.category`, `profile.tribe_name` | st_caste_certificate |
| Post-graduation percentage / CGPA | `form` academic values if captured | pg_marksheet |
| Qualifying exam name/roll/result | `form` qualifying exam fields | qualifying_test_certificate |
| Admission/institution/course | `form` institution/course | admission_certificate |
| Income amount | `derived.family_income_total` / declared income | income_certificate (schemes that require it) |
| OTR / application identifier | captured OTR field | nsp_otr |
| Photograph presence | slot completeness only | photograph |

## 5. Verification report schema (persisted `verification_reports.report`)

```json
{
  "schema_version": "1.0",
  "report_id": "…",
  "application_id": "…",
  "application_no": "NFST-2026-27-000001",
  "scheme_code": "MOTA_NFST_ST",
  "scheme_version_id": "…",
  "job_id": "…",
  "pipeline": { "version": "ai-pipeline-0.1.0", "models": { "classifier": "…", "ocr": "…" }, "dataset_version_id": null },
  "generated_at": "2026-12-27T10:16:02Z",
  "advisory_notice": "AI-assisted advisory findings only. Not an approval, rejection or authenticity verification. Authorised officers decide.",
  "overall_status": "processed | partial | needs_reupload | failed",
  "summary": {
    "documents_total": 8, "documents_processed": 7, "documents_needs_reupload": 1,
    "findings": { "blocking": 0, "review_required": 2, "warning": 1, "info": 4 },
    "manual_review_recommended": true
  },
  "documents": [
    {
      "document_id": "…", "slot_key": "pg_marksheet", "label": "Post-Graduation Marksheet",
      "expected_type": "pg_marksheet", "predicted_type": "pg_marksheet",
      "classification": { "confidence": 0.93, "model_version": "…" },
      "quality": { "width": 850, "height": 1200, "blur_score": 123.4, "contrast": 54.2, "skew_degrees": 0.8, "issues": [] },
      "ocr": { "engine": "…", "version": "…", "status": "ok", "mean_confidence": 0.88, "confidence_bands": {"high": 40, "medium": 5, "low": 1} },
      "extracted_fields": [
        { "field_key": "student_name", "raw_value": "…", "normalized_value": "…", "confidence": 0.9, "method": "label_parser", "page": 1, "bbox": [x, y, w, h] }
      ],
      "issues": [ { "type": "low_quality_image", "severity": "warning", "message": "…" } ]
    }
  ],
  "comparisons": [
    {
      "field_key": "student_name",
      "values": [
        { "source": "declared", "label": "Application profile", "value": "Fictional Sample Name" },
        { "source": "document", "document_id": "…", "slot_key": "pg_marksheet", "label": "PG Marksheet", "value": "Different Fictional Name" }
      ],
      "result": "POSSIBLE_MISMATCH",
      "score": 0.41,
      "method": "max(levenshtein_ratio, token_sort_ratio)",
      "thresholds_used": { "match": "cfg", "mismatch": "cfg" },
      "explanation": "Name on PG Marksheet differs from the declared applicant name."
    }
  ],
  "completeness": {
    "missing_mandatory_slots": [],
    "conditional_slots": [ { "slot_key": "disability_certificate", "label": "…", "condition_result": "NOT_REQUIRED" } ],
    "duplicates": []
  },
  "rule_evaluation": { "eligibility": { "overall": "MANUAL_REVIEW_REQUIRED", "results_ref": "rule_evaluations.id" }, "renewal": null },
  "findings": [
    { "id": "…", "type": "value_mismatch", "severity": "review_required", "message": "…", "document_id": "…", "field_key": "student_name", "slot_key": "pg_marksheet", "evidence": { "comparison_index": 0 }, "status": "open" }
  ],
  "manual_review_recommended": true,
  "limitations": "OCR cannot authenticate certificates. Scores are similarity indicators, not proof of identity or forgery."
}
```

`evidence` may include page/bbox, matched scores, thresholds category, OCR snippet — never full unredacted sensitive identifiers beyond what the synthetic document contains.

**Reporting rules:** every finding has a plain-language `message`; severity policy:
- `blocking` — missing mandatory doc/data or an unreadable mandatory doc that prevents any assessment (student action recommended).
- `review_required` — possible mismatch, wrong document type, missing field, conflicting declarations, low-confidence critical field, exception claim.
- `warning` — low-quality image, duplicate file, classification uncertain but plausible.
- `info` — advisory notes, `not_evaluated` conditions.

## 6. AI / ML evaluation (Phase 8)

Datasets: versioned synthetic datasets from Phase 7; applicant-level test split untouched during model selection. No real data used.

| Experiment | Method | Reported metrics |
|---|---|---|
| Classification | Compare TF-IDF+NB, TF-IDF+SVM, optional logistic regression; selection on validation | Accuracy, macro precision/recall/F1, per-class support, confusion matrix (test), training time |
| OCR | Benchmark installed engines on test document images (clean + augmented subsets separately) | CER, WER (need ground-truth text generated with documents), mean confidence, runtime/image, failure rate |
| Field extraction | Per document class and field | Precision/recall/F1 per field (exact/normalised match), coverage, confidence calibration view (reliability bins) |
| Matching | On labelled pairs (match/mismatch cohorts + augmented) | True positive/false positive rates, false-match rate, threshold sweep, chosen thresholds on validation |
| Rules | Fixtures + generated dataset applicants with expected outcomes | Accuracy of overall/rule outcomes vs expected, confusion per outcome |
| Pipeline | End-to-end on test split | Processing time per doc/app, failure/needs_reupload rate |

Results saved in `evaluation_runs` and summarised in `docs/` (Phase 8 deliverable). Any threshold shipped must cite the validation run; if data is too small, report it honestly and keep thresholds conservative (favour manual review).

## 7. Versioning

- `pipeline_version` constant in code + recorded per job/report.
- `model_versions` rows for classifier/OCR adapter/extractor config/matcher config/pipeline, with `metrics`, `dataset_version_id`, `is_active`. Artifacts referenced by `artifact_ref` (path or model key); large binary files git-ignored with a `retrain` script.
- Reports store the versions used so old reports remain explainable after model updates.
- Changing thresholds creates new `model_versions`/config row; existing reports unchanged.

## 8. Integration seams (INT)

| Interface | v1 implementations | Notes |
|---|---|---|
| `DocumentProvider` (`fetch_required_documents(student_context) -> list[ProvidedDocument]`) | `ManualUploadProvider` (default), `MockDigiLockerProvider` (demo; returns locally generated synthetic document metadata/files only, no network) | UI labels mock mode clearly; records `integration_records`; does not bypass normal upload validation/AI |
| `PaymentProvider` | `SimulatedPaymentProvider` (Phase 10) | Deterministic outcome parameter; fictional references; no external calls |
| `IdentityVerificationProvider` | `NoneProvider` (always “not performed — synthetic declaration only”) | no Aadhaar/OTP/biometric integration |
| `InstitutionRegistryProvider` | `ManualRegistryProvider` (admin-entered with provenance) | no live UDISE/AISHE calls |

`live` mode is rejected by the settings service with `INTEGRATION_UNAVAILABLE` (prototype policy, ADR-012).
