# 10 — Student Signature Verification Design

> Status: **planned, nothing built** (29 Dec 2026). The owner approved adding this after the Review 0 panel asked how a forged student signature would be detected. ADR-028, AI-14, STU-15, OQ-28. The team tests the methods first, as the sixth step of its algorithm testing. The build is in Phases 8 and 9.

## 1. What it does, and what it can't do

It compares the student's signature on an uploaded document with signature samples the student gave earlier, and tells an officer when they look different.

Two limits must stay visible in the interface, the report and the presentation:

1. **Caste, income and marksheet certificates normally carry the issuing officer's signature, not the student's.** We hold no samples of those officers, so this check does not apply to them. It applies only to a page the student signs.
2. **A match does not prove that a certificate is genuine.** Someone who registers with their own signature will match their own signature. A forged certificate has to be caught by other checks: the certificate number, QR code or digital signature against the issuer's record (simulated in this project), signs of editing, and comparing details between documents.

The result never rejects or approves anyone (AI-11).

## 2. Which document is checked

None of the documents configured for Pre-Matric, Post-Matric or NFST is known to carry the student's own signature. The proposal is a **signed declaration page**: the student downloads the application summary (STU-13), signs it on paper and uploads a scan or photo. This would be a platform document, not a scheme requirement, and must be labelled so. The owner decides in OQ-28. Until then the check has nothing to run on.

A slot is checked only when its configuration says that the student signs it. Every other document shows "not applicable".

## 3. Steps

| Step | Proposed method | Alternatives to test |
|---|---|---|
| 1. Samples | 3 to 5 signatures on white paper, photographed or scanned, after consent | Drawing on the screen (looks different from ink, so test before mixing) |
| 2. Find the signature | YOLO detector | Fixed area on our own declaration page, which needs no training |
| 3. Clean | OpenCV: grayscale, remove background and lines, crop, resize | Different thresholding methods |
| 4. Compare | Siamese CNN such as SigNet: two identical networks turn each signature into a feature vector | HOG or similar features with an SVM, as a simple baseline |
| 5. Decide | Distance to the samples against two tested thresholds | Average, smallest or median distance |
| 6. Report | A finding for the officer, with both images side by side | |

Results: `CONSISTENT`, `UNCLEAR`, `POSSIBLE_MISMATCH`, `NOT_CHECKED` (no samples, no signature found, or poor image). `UNCLEAR` and `POSSIBLE_MISMATCH` create a `review_required` finding of type `signature_mismatch`. The wording is "looks different from the samples", never "forged".

A signature that is almost pixel for pixel the same as a sample is also reported. People never sign exactly the same way twice, so it may have been copied and pasted.

Zerox copies lose pen pressure and thin strokes, so results on them are measured separately.

## 4. Data for training and testing

- **Synthetic set (made 29 Dec 2026):** 1,600 invented signatures of the 100 fictional applicants and 100 signed declaration pages, in `05_Test_Data/synthetic_documents/`, with fixed questions and answers. See `scripts/synthetic/README.md`. It tests the whole flow and compares methods. It can't show real accuracy, because the imitations follow our own formula. The caste, income, marksheet and Aadhaar documents still have only scribbles.
- Public research sets, sizes as given in the SigNet paper: **CEDAR** (55 people, 24 genuine and 24 forged each) and **BHSig260** (Bengali 100 and Hindi 160 people, 24 genuine and 30 forged each). They contain real people's signatures. Read and follow each set's terms, and keep them out of Git and out of the application.
- We have found no Telugu signature set. That is a gap to state openly.
- Split by person: nobody in the test set may appear in training.
- Demonstrations use invented signatures for fictional students, not those of real students or officials.

**What to expect.** The [SigNet paper](https://arxiv.org/abs/1707.02131) reports 100% accuracy on CEDAR, but 86.11% on Bengali, 84.64% on Hindi and 76.83% on GPDS300. A [later study](https://arxiv.org/pdf/2510.17724) found results drop when a model is used on a set it was not trained on. So a high CEDAR score alone must not be presented as real-world accuracy.

**Measures:** false acceptance rate (forgeries passed), false rejection rate (genuine signatures flagged), equal error rate, time per check, and how often the signature is found. Choose thresholds on validation data and report the test set once. Report skilled forgeries separately from random ones.

## 5. Consent, storage and access

Signature samples are sensitive: someone could use them to forge. The plan therefore treats images and feature vectors alike.

| Topic | Plan |
|---|---|
| Consent | Asked on its own screen before the first sample, separate from other terms: what is stored, why, who sees it, for how long and how to withdraw. The version of the text, the time and the person who agreed are recorded. |
| Students under 18 | A parent or guardian must agree. Most Pre-Matric and many Post-Matric students are under 18. How to confirm the parent is open (OQ-28). |
| Refusing or withdrawing | Never blocks or lowers an application. The result is `NOT_CHECKED` and the officer reviews the page as usual. |
| Storage | Encrypted files, separate from documents, with random names. The key comes from the environment, never from Git or the database. Vectors are encrypted too, or calculated when needed and not kept. |
| Who can see them | The student can see and delete their own. An officer sees samples only inside an assigned application that has a signature finding. There is no list, search or bulk download. Administrators have no access to the images. |
| Audit | Capture, replacement, viewing, comparing, consent and deletion are logged, without images or vectors. |
| Use | Only this comparison. Never for training, login or any other purpose. |
| Deletion | When consent is withdrawn, or at the end of the keeping period (OQ-28). Includes vectors. |
| Replacing samples | Needs the password again and is shown to the officer, because someone could replace the samples just before uploading. |

**Law:** the [Digital Personal Data Protection Rules, 2025](https://www.scconline.com/blog/post/2025/12/26/digital-personal-data-protection-rules-2025-key-highlights/) require a clear, separate consent notice. The notice, security and children's data rules start 18 months after publication in November 2025, so about May 2027. This plan follows them already. It is not legal advice; the Guide should confirm it before any real use.

**In this project** only fictional students and invented signatures are stored (ADR-007).

## 6. Changes needed

- **Tables:** `consent_records` (user, purpose, text version, given by student or parent, given at, withdrawn at) and `signature_samples` (user, consent, storage key, checksum, created at, replaced at, deleted at). One comparison result per document and processing job, with model version, distance and thresholds used.
- **API:** the student manages consent and samples under `/students/me`. The officer reads images only through the application.
- **Code:** `app/ai/signature/` with separate find, clean and compare parts, so the team's chosen method can be plugged in. `StorageService` gets an encrypted area.
- **Tests:** another student or an unassigned officer gets 404; no samples means `NOT_CHECKED`; withdrawal deletes everything; a mismatch never changes the application's status; logs contain no image data.

## 7. Phases

| Phase | Work |
|---|---|
| Before 8 | The team tests the methods and chooses one. The owner answers OQ-28. |
| 8 | Consent and sample capture, the declaration page and its upload slot, the chosen method, and the finding in the AI report |
| 9 | Side-by-side view and decision for the officer, audit of each viewing |
| 11 | Final consent wording and help text, checked on a phone |
| 12 | Security tests and measured error rates in the test report |
