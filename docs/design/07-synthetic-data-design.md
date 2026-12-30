# 07 — Synthetic Data Generation Design

> **Built in Phase 7 (29 Dec 2026), see `scripts/synthetic/README.md` and ADR-027.** Differences from this design, on the owner's request: layouts and wording follow the owner's sample documents instead of generic label rows; the set is 400 files of four types plus 100 zerox copies, with each effect applied to the file itself instead of an extra copy; output goes to `05_Test_Data/synthetic_documents/`.

> Status: Phase 1 design (27 Dec 2026). Implements SYN-01…08, AI evaluation needs. ADR-007, ADR-008. Fixes the NFST pilot defect (OQ-15) by design. No generator code is written in Phase 1; implementation is Phase 7 (generator lives in `scripts/synthetic/` and produces git-ignored outputs plus a small committed sample).
> **Baseline:** existing pilot at `C:\Users\jasmi\Downloads\SIH26239_NFST_Synthetic_Pilot_100_Applicants\SIH26239_NFST_Synthetic_Pilot` (generator source already read in Phase 0). Its structure/watermark/fictional conventions are kept; its scenario encoding and augmentation gaps are fixed.

## 1. Principles

1. **No real data, ever.** Names/words are obviously fictional placeholders from curated pools (existing pilot: “Fictional …”, “Sample/Demo/Fiction/Test”); no real addresses, phone patterns, emails, Aadhaar numbers, bank accounts, official logos/seals/signatures/QR codes. All identifiers are `SIM-…` or synthetic prefixes.
2. **Visible watermark** on every generated document image/PDF page: red banner `SYNTHETIC — NOT VALID` with subtext `Fictional data for software testing only. Not an official certificate.` plus faint diagonal `SYNTHETIC SAMPLE` watermark. Watermark drawn by template renderer, not post-hoc optional step; augmentation must not remove it (validation checks presence heuristically/visually on samples and via metadata).
3. **Ground truth is authoritative and generated from the same sampled applicant record** used to render documents — not inferred afterwards.
4. **Scenarios are encoded in data, not labels** (fixes OQ-15): each scenario defines defect transitions applied to the base record/document set, and the expected-outcome file is derived by running the actual documented prototype rules on the resulting data; validation asserts the expected outcomes.
5. **Deterministic:** everything driven by `seed` + config; identical seed/config/version reproduces byte-stable records, images and splits (fonts/rendering version pinned; OS font availability documented).
6. **Applicant-level splits before augmentation:** no applicant’s documents appear in two splits, and augmentations are generated per split only.

## 2. Architecture (`scripts/synthetic/`)

```
scripts/synthetic/
  generate_dataset.py       # CLI entry: --config configs/nfst_pilot_v2.json --out <dir>
  config.py                 # DatasetConfig dataclass, JSON load, validation
  names.py                  # fictional name/word pools, deterministic sampling helpers
  applicants.py             # base applicant record sampler per scheme
  scenarios.py              # scenario definitions + defect injectors
  documents.py              # document class registry: field schema + expected slot
  templates.py              # Pillow renderers per document class (watermark always on)
  augment.py                # image-quality transforms with recorded parameters
  splits.py                 # applicant-level split assignment (seeded shuffle, optional stratification)
  ground_truth.py           # writers: applicant_records, document_manifest, field_annotations, expected_outcomes, summary
  validate.py               # integrity checker (run automatically + standalone)
  configs/                  # checked-in configs per scheme/dataset version
  tests/                    # pytest for determinism, defect encoding, splits, validation rules
```

Outputs:
```
<out>/<dataset_name>/
  README.md  requirements.txt  dataset_summary.json
  dataset/documents/<DOC_ID>.png                # clean or augmented per config
  dataset/augmented_manifest.json               # transformation params per doc image (when augmentation on)
  dataset/ground_truth/applicant_records.json|csv
  dataset/ground_truth/document_manifest.json
  dataset/ground_truth/field_annotations.json
  dataset/ground_truth/expected_outcomes.json   # NEW (fixes gap): expected rule outcomes per applicant + expected finding types
  dataset/splits/{train,validation,test}_applicants.txt
  dataset/templates/*.png
```
A small sample dataset (e.g. 10 applicants, clean + 1 augmentation) is committed under `05_Test_Data/` or `docs/samples/` (decided in Phase 7 with team; never the full output). Large outputs stay in `data/generated/` (git-ignored) with generator config committed.

## 3. Applicant record model (ground truth)

Per applicant JSON (synthetic):
```
applicant_id: "NFST-0001" (scheme prefix + 4 digits; deterministic index)
split: "train" | "validation" | "test"
scenario: "eligible" | "ineligible" | "incomplete" | "mismatched" | "boundary" | "wrong_document" | "unreadable" | "duplicate" | "manual_review" | "renewal"
scenario_variant: e.g. "income_above_ceiling" (nullable)
scheme: "MOTA_NFST_ST", scheme_version_ref, academic_year
fictional: true
fields:
  full_name, dob (ISO), gender, category ("ST"), tribe_name (from synthetic pool), is_pvtg, disability_status, disability_percent,
  domicile_state_code, address_line (fictional), email, mobile (synthetic pattern),
  guardian_status, father_name, mother_name, guardian_name, father_annual_income, mother_annual_income, guardian_annual_income,
  bank_account_masked, bank_ifsc, bank_account_active, bank_aadhaar_linked, bank_mobile_linked,
  identity_ref ("SIM-ID-000001"), roll_or_reg_no ("SIM-ROLL-…"), otr_number ("SIM-OTR-…"),
  institution: {name: "Synthetic Institute of Fictional Studies 001", code: "SYN-INST-0001", state_code, district, management_type, recognition_status},
  course: {level: "PHD"|"MPHIL"|…, name, group, study_mode: "regular_full_time", years_since_admission, admission_date},
  academic: {pg_percentage: 78.4, qualifying_exam: "UGC_NET", qualifying_exam_roll: "SIM-QE-…", qualifying_exam_result: "QUALIFIED"},
  income_certificate: {number: "SIM-INC-…", amount, valid: true}, etc.
scenario_truth: { injected_defects: [ {type, target, field?, description, expected_effect: "…"} ] }
documents_truth: [{document_id, document_type, slot_key, present: true, fields: {...rendered values...}}]
```

For schemes beyond NFST, field sets follow the scheme’s seeded `form_fields`/`document_requirements` in Phase 4/7 (do not invent official policy; synthetic data only needs fields the prototype actually uses). Pre-Matric adds class IX/X and hosteller/day; Post-Matric adds course group, hosteller, fee/receipt categories etc. — determined from the research data files when implementing.

## 4. Scenario catalogue (design)

Each scenario = base applicant + defect injection; expected outcomes derived via rules engine (`rule_engine_version` recorded) and required findings:

| Scenario | Injection (deterministic per variant) | Expected prototype outcome / required evidence |
|---|---|---|
| `eligible` | none | All mandatory eligibility rules PASS (for scheme version); no blocking findings; completeness complete |
| `ineligible` | Variants tied to actual seeded mandatory rules, e.g. NFST: `age_over_36` (dob such that age on 1 Aug is 37–40, all else valid), `course_not_phd_mphil` (course level `PG` e.g. MA), `not_full_time` (study_mode `part_time`), `qualifying_exam_invalid` (exam “OTHER_NOT_NOTIFIED”); Post-Matric: `income_above_ceiling` (> ₹2,50,000, e.g. 3,10,000), `category_not_st` (if category rule enforced — category is profile synthetic `SC/OBC/General`? For ST-specific platform, still test rule), `other_scholarship_true`, `not_promoted_previous_class` (renewal) | The intended rule evaluates `FAIL`/falls to configured `manual_review`; `expected_outcomes.json` records exact per-rule outcomes from the engine. **Validation rejects any dataset where an `ineligible` applicant has no rule outcome different from `eligible` applicants for its intended variant.** The pilot’s random `uniform(55,92)` approach is removed. |
| `incomplete` | Omit one mandatory document (e.g. `nsp_otr` as pilot) and/or leave a required form field null | Completeness `MISSING`; expected finding `missing_document`; eligibility may be `INCOMPLETE_INFORMATION`/manual depending on rule |
| `mismatched` | Replace a field on one document with a different fictional value (e.g. `student_name` on `pg_marksheet` → “Different Fictional Name”, or DOB on marksheet) | Expected comparison `POSSIBLE_MISMATCH` → finding `value_mismatch`; declared remains original |
| `boundary` | Values exactly at/just around configured thresholds: e.g. income = ceiling exactly and ceiling+1; age = 36 on 1 Aug and 37; PG percentage 55.0 where a conditional rule applies | Expected outcomes per engine (at-ceiling passes; just-over fails; conditional thresholds manual_review) |
| `wrong_document` | Document for another slot rendered with that class then assigned to a different slot; or a generic/unknown document | Expected finding `wrong_document_type`/`classification_mismatch`; completeness for the real slot still assessed |
| `unreadable` | Mandatory document replaced with heavily degraded/blank/near-blank image (blur + low resolution + noise) or non-document photo | Expected `unreadable_document`/`low_quality_image`, `NEEDS_REUPLOAD`/manual review; not auto-reject |
| `duplicate` | Same image bytes uploaded in two different slots | Expected finding `duplicate_document` (same sha256) |
| `manual_review` | Exception claim: e.g. orphan supported by guardian (`guardian_status='orphan_supported_by_guardian'`) where income exception applies, or uncertainty/conflict such as NFST eligible applicant missing PG percentage | Expected `MANUAL_REVIEW`/`MANUAL_REVIEW_REQUIRED`; income rules skipped only with attestation rule manual review |
| `renewal` | Prior-year approved synthetic record + renewal form/docs; variants include `eligible_renewal`, `failed_previous_class` (rule outcome per renewal rules), `missing_continuation_doc` | Expected renewal rule outcomes (from seeded renewal rules) and completeness |

Scenario mix is config-driven (e.g. `{"eligible": 0.55, "ineligible": 0.15, "incomplete": 0.10, "mismatched": 0.10, "boundary": 0.05, "manual_review": 0.05}`); defaults for the first full dataset are decided in Phase 7 with the team. Percentages are dataset design choices, not policy.

**Important:** where a proposed defect has no corresponding documented rule yet (e.g. NFST PG ≥55% is `manual_review`, Top Class/NOS no rules), the scenario must use rules that exist in the seeded scheme version; otherwise the scenario is not generated or is labelled accordingly. The NFST pilot’s “ineligible” cohort is therefore redefined using real mandatory rules (age > 36, invalid course, non-full-time, invalid qualifying exam) — **not** an invented PG cutoff.

## 5. Document templates (renderers)

- One renderer per document class. Classes for NFST pilot retained: `identity_document`, `date_of_birth_proof`, `st_caste_certificate`, `pg_marksheet`, `admission_certificate`, `qualifying_test_certificate`, `photograph`, `nsp_otr`. Additional classes for other schemes in Phase 7 from seeded document requirements (e.g. income certificate, domicile certificate, bank passbook page, disability certificate, fee receipt, previous marksheet, migration/transfer certificate where research requires).
- Common layout: 850×1200 PNG default (configurable), off-white paper background, generic fictional header (“SYNTHETIC DOCUMENT — NOT AN OFFICIAL CERTIFICATE”), label/value rows for class fields, red watermark box near top + faint diagonal watermark across page, synthetic signature line/no real emblem. Photograph class: outline box with text “NO REAL PERSON IMAGE — PLACEHOLDER ONLY”.
- Font selection: available system fonts (DejaVu/Liberation fallback) with size variation; document classes differ by label set, header text and field arrangement so classification is learnable from text/layout, not only the watermark. No template may resemble a real government certificate closely enough to be mistaken; fictional authority names (“Synthetic State Tribal Welfare Office”).
- Renderer returns both image and the exact rendered field map used by `field_annotations.json` (plus optional word boxes when using `ImageDraw.textbbox`, useful for extraction evaluation).

## 6. Image-quality augmentations (`augment.py`)

- OpenCV/Pillow transforms applied post-split to selected documents per config: grayscale; Gaussian blur (kernel/σ); Gaussian/salt-pepper noise; rotation ±θ and perspective/affine skew; brightness/contrast adjustment; uneven illumination gradient/vignette; JPEG compression (quality); crop/margin shift; resolution downscale/upscale.
- Each augmented variant is a **separate document record/file** derived from a clean base (deterministic seed per doc+variant) with `augmented_manifest.json` entry: `{document_id, source_document_id, transforms:[{type, params}], output_path, sha256}`; ground-truth fields unchanged (labels still valid even when degraded; `field_annotations` may mark unreadable expectation for extreme cases at highest severity level only if configured).
- Config controls levels: `clean` (default pilot-style), `mild`, `moderate`, `severe` (severity expected to make documents unreadable/very low OCR confidence — used for robustness, reported separately in evaluation, not mixed into headline metrics without breakdown).
- Watermark/red banner must remain legible for mild/moderate; if a severe transform obscures watermark, record `watermark_obscured: true` in manifest and exclude such images from any published sample repository.

## 7. Splits

- Deterministic shuffle of applicant IDs using seed; default 70/15/15 train/validation/test; optional stratification by scenario while preserving group sizes (largest-remainder allocation). Splits written as text files sorted IDs.
- All documents of an applicant share that applicant’s split. Augmented copies (`source_document_id`) are only generated for the split of the source applicant. Validation asserts intersection of split applicant sets is empty and every document maps to its applicant’s split.
- Small datasets: if an applicant count is too small for stratified allocation, fall back to simple shuffle and document it in summary.

## 8. Ground-truth outputs

- `applicant_records.json` (list of records as §3) and `applicant_records.csv` (flat key columns + JSON for nested).
- `document_manifest.json`: list `{document_id, applicant_id, document_type, slot_key, expected_present: bool, path, sha256, mime, width, height, transforms: [], rendered_fields: {...}, watermark_expected: true}`. Missing-document injections appear as entries with `expected_present=false` and no file (pilot precedent).
- `field_annotations.json`: `{document_id: {field_key: {value, page, bbox?, readable: true|false, obscured_by?: "transform"}}}` plus noted header/label regions if useful.
- `expected_outcomes.json` (**new**): per applicant `{scheme_version_id_or_hash, rule_engine_version, eligibility: {overall, rules:{code: outcome}}, renewal: {...}|null, expected_completeness: {...}, expected_finding_types: ["value_mismatch", ...], expected_comparisons: [{field_key, result}]}` computed by running the deterministic rules/comparison expectations; stored with `rules_hash`.
- `dataset_summary.json`: dataset name/version, seed, generator version, scheme(s), academic year, applicant count, scenario counts, split counts × scenario, document counts by class/split, augmentation config/counts, validation result, sources/fictional notice.
- `README.md` in dataset output: what it is, fictional notice, how generated, limitations, no-real-data statement.

## 9. Validation (`validate.py`) — runs automatically after generation and on demand

Checks (fail → non-zero exit, no “valid” summary):
1. Counts match config; every applicant ID unique; scenario ∈ catalogue; split ∈ {train, validation, test}.
2. Split disjointness and document→applicant split consistency; augmentations only within same split.
3. Defect encoding:
   - `eligible`: mandatory rules overall `ELIGIBLE` and completeness complete;
   - every `ineligible` applicant: at least one mandatory rule `FAIL` **matching its `scenario_variant`** (this is the exact check that would have caught the pilot defect);
   - `incomplete`: at least one mandatory slot missing and completeness reports missing; manifest has `expected_present=false`;
   - `mismatched`: at least one comparison expected `POSSIBLE_MISMATCH` and the injected field difference is present in rendered `fields` truth;
   - `wrong_document`/`duplicate`/`unreadable`/`manual_review`/`boundary`: expected findings/outcomes present as defined by scenario variant (expected_outcomes computed by engine and asserted non-trivially equal to scenario intent).
4. Every existing document file exists, is decodable, matches recorded dimensions/sha256; missing-doc entries have no file.
5. No obvious real-identifier patterns in synthetic values (regex checks for 12-digit Aadhaar-like numbers, 10-char PAN-like, 15-char account-like unmarked, real-looking phone numbers; all must use `SIM-` prefixes/masked formats; fictional names pool).
6. Watermark metadata/pixel check (red banner color band present in expected region for clean images) and template registry coverage (every configured slot/document type has a renderer or is explicitly optional).
7. Determinism check (test): generating twice with same seed produces identical records/manifests/hashes (image hashes deterministic if renderer deterministic; at minimum records/manifests byte-identical and image pixel hashes if fonts pinned).

## 10. Phase 7 implementation tasks (from roadmap)

1. Refactor pilot generator into this package; keep pilot config for backward comparison; create `nfst_pilot_v2` config fixing the ineligible cohort per §4.
2. Add `expected_outcomes.py` calling the Phase 4 rules engine (import backend engines) — generator depends on backend package; run via backend virtualenv.
3. Add augmentations and augmented manifest; add split stratification.
4. Add renderers for Post-Matric/Pre-Matric document classes required by their seeded requirements.
5. Add pytest suite + `validate.py`; generate a versioned pilot dataset; record `dataset_versions` row later when imported (Phase 8/9).
6. Write dataset README/limitations; place a tiny sample in repo only if it passes watermark/no-real-pattern checks.

## 11. Explicit non-claims

Synthetic images cannot prove real-world OCR/classification performance, cannot demonstrate fraud/forgery detection, and do not validate official policy. Degraded synthetic images are a stress test, not a model of real scanned certificates. All evaluation reports must say so.
