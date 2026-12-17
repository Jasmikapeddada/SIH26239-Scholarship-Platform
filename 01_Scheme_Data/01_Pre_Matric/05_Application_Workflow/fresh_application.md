\# Fresh Application Workflow

\## MoTA Pre-Matric Scholarship for ST Students (Classes IX and X)



\## 1. Purpose



This document describes the complete fresh application workflow for the Pre-Matric Scholarship for ST Students.



It defines how a student registers, submits an application, uploads documents, completes AI-assisted document verification and receives an application decision through the officer verification workflow.



The workflow is designed for the SIH26239 project prototype.



\## 2. Actors Involved



\### 2.1 Student



The student:

\- Creates an account.

\- Logs in to the student dashboard.

\- Enters personal, academic and family information.

\- Selects the scholarship scheme.

\- Uploads the required documents.

\- Submits the application.

\- Tracks application and verification status.

\- Responds to requests for corrections or additional information.



\### 2.2 Institute Nodal Officer



The Institute Nodal Officer:

\- Views applications assigned to the institution.

\- Reviews student and academic information.

\- Checks uploaded documents and the AI verification report.

\- Verifies the application at the institution level.

\- Marks the application as verified, defective or rejected with a recorded reason, as permitted by the workflow.



\### 2.3 District Nodal Officer



The District Nodal Officer:

\- Reviews applications forwarded for district-level verification.

\- Examines previous verification remarks.

\- Checks information requiring district-level confirmation.

\- Verifies, returns for correction or rejects the application with reasons, according to the applicable process.



\### 2.4 State Nodal Officer



The State Nodal Officer:

\- Reviews applications forwarded for State-level verification.

\- Checks compliance with applicable central and State rules.

\- Completes the State-level verification stage.

\- Records the recommendation or decision available to the State role in the prototype.

\- Initiates the simulated payment stage after the required approval.



\### 2.5 System Administrator



The System Administrator:

\- Manages user roles and access permissions.

\- Creates fictional officer accounts for testing.

\- Maps institutions and applications to the appropriate test workflow.

\- Configures scheme rules and academic years.

\- Monitors system activity and application routing.

\- Does not make scholarship eligibility decisions unless separately authorised by the project's role design.



\## 3. Fresh Application Workflow



\### Step 1: Student Registration



1\. The student opens the scholarship portal.

2\. The student selects Student Registration.

3\. The student enters basic information:

&#x20;  - Full name.

&#x20;  - Date of birth.

&#x20;  - Mobile number.

&#x20;  - Email address, if available.

&#x20;  - Domicile State or UT.

4\. The student creates login credentials.

5\. The system validates the entered information.

6\. After successful registration, the system creates a unique Student ID.



Project implementation:

\- Store passwords securely using password hashing.

\- Use fictional or synthetic information during testing.

\- Do not implement real Aadhaar authentication or collect real Aadhaar OTPs.



\### Step 2: Student Login



1\. The student enters the registered login credentials.

2\. The system authenticates the student.

3\. The student is redirected to the Student Dashboard.



The dashboard displays:

\- Student ID.

\- Personal profile.

\- Available scholarship schemes.

\- New application option.

\- Previous applications.

\- Application status.

\- Notifications and correction requests.



\### Step 3: Select Scholarship Scheme



1\. The student selects the Pre-Matric Scholarship for ST Students.

2\. The student selects the academic year.

3\. The student selects Fresh Application.

4\. The system checks whether the selected scheme and academic year are available.

5\. The system displays the scheme's basic eligibility conditions.



The system must prevent the student from submitting a fresh application where an existing application or award record requires a renewal workflow or further review.



\### Step 4: Enter Application Details



The student fills in the application form.



Personal information:

\- Student name.

\- Date of birth.

\- Gender, if requested by the applicable form.

\- Mobile number.

\- Address.

\- Domicile State or UT.

\- Declared tribe.



Academic information:

\- Current class (IX or X).

\- School name.

\- School location.

\- Academic year.

\- School recognition details, where available.



Family information:

\- Father or mother details.

\- Parent employment and income details.

\- Annual gross family income.

\- Guardian details, if applicable.

\- Orphan status, if applicable.



Bank and payment information:

\- Bank name.

\- Account holder name.

\- Account type.

\- Account activity and linkage status, where available.



Important:

\- Collect only information required for the scheme or the prototype workflow.

\- Do not store full bank account numbers or full Aadhaar numbers in the AI dataset.

\- Keep sensitive information access-controlled.



\### Step 5: Upload Required Documents



The student uploads the documents required by the scheme.



Core documents listed in the central guideline:

1\. Aadhaar details/document.

2\. Domicile certificate.

3\. Scheduled Tribe certificate.

4\. Family income certificate.

5\. Passport-size photograph.



Conditional document:

6\. Disability certificate, when the student claims the applicable additional benefit.



The portal should provide a separate upload field for each document type.



Example:

\- Upload Aadhaar document.

\- Upload domicile certificate.

\- Upload ST certificate.

\- Upload income certificate.

\- Upload photograph.

\- Upload disability certificate, if applicable.



The system stores each uploaded file against the student's application ID and document ID.



\### Step 6: Initial Upload Validation



After uploading, the system checks:

\- Whether the file exists.

\- Whether the format is supported.

\- Whether the file can be opened.

\- Whether the image is blank or severely blurred.

\- Whether the document is readable.



If a file is corrupted, unreadable or unsupported:

\- The system identifies the affected document.

\- The student receives a correction message.

\- The student is asked to upload a valid file.



If the upload is acceptable, the document moves to AI-assisted processing.



\### Step 7: AI-Assisted Document Verification



The AI document-processing pipeline performs the following operations.



\#### 7.1 Image Preprocessing



Technology: OpenCV



Operations:

\- Image resizing.

\- Noise reduction.

\- Grayscale conversion, where appropriate.

\- Contrast enhancement.

\- Skew correction.

\- Image orientation correction.



Purpose:

Improve the image quality before text extraction.



\#### 7.2 Document Classification



Technology: TF-IDF + Linear SVM



Purpose:

Identify whether the uploaded document matches the document type selected by the student.



Example:



Selected upload field: ST Certificate



Actual uploaded file: Income Certificate



System result:

\- Predicted document type: Income Certificate.

\- Expected document type: ST Certificate.

\- Status: Possible wrong document uploaded.

\- Action: Request correction.



\#### 7.3 Text Recognition



Technology: PaddleOCR



Purpose:

Extract text from scanned or digital document images.



Example:

\- Student name.

\- Tribe name.

\- Certificate number.

\- Income amount.

\- Issue date.

\- Domicile State.



\#### 7.4 Information Extraction



Technology:

\- Regex.

\- spaCy NER.

\- Rule-based field extraction.



Purpose:

Convert extracted text into structured fields.



Example:



Extracted text:

"Annual family income: Rs. 1,80,000"



Structured output:

\- Field: annual\_family\_income.

\- Value: 180000.

\- Unit: INR.



\#### 7.5 Cross-Document Comparison



Technology:

\- Levenshtein Distance.

\- Jaro-Winkler Similarity.

\- Rule-based comparison.



Purpose:

Compare information extracted from different documents.



Examples:

\- Student name in application versus ST certificate.

\- Student name in application versus domicile certificate.

\- Declared domicile versus domicile certificate.

\- Declared tribe versus ST certificate.

\- Declared income versus income certificate.



If a possible mismatch is detected:

\- Record the mismatch.

\- Explain which fields differ.

\- Generate a manual-review flag.



An AI-generated mismatch is not proof of fraud or ineligibility.



\### Step 8: Document Completeness Check



The rules-based completeness module checks:

\- Whether all applicable required documents are uploaded.

\- Whether conditional documents are required for the student's declared circumstances.

\- Whether each required upload has passed basic processing.

\- Whether any document needs resubmission.



Possible results:

\- Complete.

\- Incomplete.

\- Resubmission required.

\- Manual review required.



A missing disability certificate must not make an application incomplete if the student is not claiming the conditional disability benefit.



\### Step 9: Eligibility Rules Engine



The rules engine evaluates the student's declared information and available verification results.



Example conditions:

\- Scheduled Tribe category.

\- Tribe recognition in the domicile State or UT.

\- Current class IX or X.

\- Recognised school.

\- Annual family income limit.

\- Income certificate requirements.

\- Bank and linkage requirements.

\- Other scholarship restriction.

\- Previous award for the same class.

\- Good conduct and regular attendance.



Possible preliminary outcomes:

\- Provisionally eligible.

\- Not eligible under a verified condition.

\- Incomplete information.

\- Manual review required.



The system must not make the final scholarship sanction decision.



\### Step 10: Generate AI Verification Report



The system creates a structured report containing:



\- Application ID.

\- Student ID.

\- Scheme ID.

\- Academic year.

\- Uploaded documents.

\- Predicted document types.

\- OCR-extracted fields.

\- Extraction confidence scores.

\- Image quality results.

\- Cross-document comparison results.

\- Missing documents.

\- Possible mismatches.

\- Eligibility rule results.

\- Manual-review flags.



The report is attached to the application and made available to authorised officers.



\### Step 11: Student Application Submission



Before final submission:

1\. The student reviews the entered information.

2\. The system displays missing fields and documents.

3\. The student confirms the declaration.

4\. The student submits the application.

5\. The system generates a unique Application ID.



Example synthetic Application ID:



PM2026-AP-000001



The application status becomes:



SUBMITTED



The student can now track the application from the dashboard.



\### Step 12: Institute-Level Verification



The application is routed to the Institute Nodal Officer associated with the student's institution.



The officer:

1\. Logs in using the Institute Officer account.

2\. Opens the assigned application list.

3\. Selects an application.

4\. Reviews student information.

5\. Checks uploaded documents.

6\. Examines the AI verification report.

7\. Reviews mismatch and completeness alerts.

8\. Records remarks.

9\. Selects the appropriate action.



Possible actions:

\- Verify and forward.

\- Return for correction.

\- Reject with reason, where permitted.



If returned:

\- The student receives a notification.

\- The application displays the correction remarks.

\- The student updates the application or uploads the requested document.

\- The application is resubmitted for the required verification stage.



\### Step 13: District-Level Verification



After successful institute-level verification, the application is forwarded to the District Nodal Officer workflow.



The officer:

\- Reviews the application and Institute Nodal Officer remarks.

\- Checks relevant documents and verification information.

\- Reviews pending issues.

\- Records remarks.

\- Verifies, returns for correction or rejects with a reason, as permitted by the workflow.



\### Step 14: State-Level Verification



After the district-level stage, the application is forwarded to the State Nodal Officer workflow.



The officer:

\- Reviews the complete application.

\- Checks the previous verification stages.

\- Reviews central and applicable State rules.

\- Records the State-level verification result.

\- Completes the configured approval or recommendation stage.



The exact administrative approval and payment responsibilities must follow the applicable State process. The prototype models these responsibilities without claiming a real government integration.



\### Step 15: Final Decision and Simulated Payment



For the project prototype:



1\. The authorised State-level test role records the final decision available in the configured workflow.

2\. If approved, the application moves to the simulated payment module.

3\. The system creates a fictional payment transaction reference.

4\. The system updates the payment status.

5\. The student can view the payment status in the dashboard.



Possible payment statuses:

\- Pending.

\- Processing.

\- Simulated Success.

\- Simulated Failed.



No actual money is transferred.



\### Step 16: Student Dashboard Updates



The student can view:

\- Application ID.

\- Scheme name.

\- Academic year.

\- Submission date.

\- Current verification stage.

\- Verification remarks, where appropriate.

\- Correction requests.

\- Final application status.

\- Simulated payment status.



\## 4. Application Status Values



The prototype should use clearly defined status values.



| Status | Meaning |

|---|---|

| Draft | Student has started but not submitted the application. |

| Submitted | Application submitted successfully. |

| AI Processing | Uploaded documents are being processed. |

| Incomplete | Required information or documents are missing. |

| Correction Required | Student must correct information or upload a document. |

| Institute Verification | Awaiting Institute Nodal Officer review. |

| District Verification | Awaiting District Nodal Officer review. |

| State Verification | Awaiting State Nodal Officer review. |

| Approved | Application has received the configured final approval. |

| Rejected | Application has been rejected with a recorded reason. |

| Payment Pending | Approved application is waiting for simulated payment processing. |

| Payment Processing | Simulated payment is being processed. |

| Payment Successful | Simulated payment is marked successful. |

| Payment Failed | Simulated payment is marked failed. |



The system must preserve the verification history rather than overwriting previous actions.



\## 5. Application Routing and Officer Mapping



For the prototype, use role-based officer accounts.



Example:



\- Student: STUDENT001

\- Institute Officer: INST001

\- District Officer: DIST001

\- State Officer: STATE001



The administrator maintains the test mapping:



Student's institution

&#x20;   -> Institute Officer account



Institution's district

&#x20;   -> District Officer account



Student's domicile State

&#x20;   -> State Officer account



Each application stores:

\- Assigned officer role.

\- Assigned test officer ID.

\- Verification stage.

\- Assignment timestamp.

\- Officer action.

\- Remarks.

\- Action timestamp.



Important:

These are fictional accounts used for testing. The prototype does not connect to the actual identity records of government officers.



\## 6. Correction and Resubmission Workflow



If an officer identifies an issue:



1\. Officer selects Return for Correction.

2\. Officer enters the reason.

3\. System records the remarks and timestamp.

4\. Student receives a notification.

5\. Student opens the application.

6\. Student updates the requested information or document.

7\. System processes the updated document where applicable.

8\. Student resubmits the application.

9\. Application returns to the configured verification stage.



The system must retain the original submission and correction history.



\## 7. Important System Rules



\- Each student must have a unique Student ID.

\- Each application must have a unique Application ID.

\- Each uploaded document must be linked to an Application ID and document type.

\- Each verification action must be stored in an audit history.

\- Students must not access other students' applications.

\- Officers must only access applications assigned to their authorised role and jurisdiction.

\- AI reports must be available to officers before their verification action.

\- The system must record reasons for correction and rejection.

\- Final decisions must remain with authorised officers.

\- Payment must remain simulated in the academic prototype.

\- Central MoTA rules and State-specific rules must remain separate.



\## 8. Official Reference



Ministry of Tribal Affairs, Government of India.



Guidelines for Pre-Matric Scholarship for ST Students studying in Classes IX and X, dated 17 October 2022.



Official PDF:

https://tribal.nic.in/downloads/guidelines/pre-matric/guidelines-Pre-matric-17-Oct-2022.pdf



Relevant sections:

\- Section 3.2 – Eligibility.

\- Section 4 – Application procedure.

\- Section 5 – Documents required.

\- Section 7 – Monitoring and evaluation.



The guideline states coverage through 2025–26. Verify continuation orders and amendments before using this workflow as a current-year administrative specification.

