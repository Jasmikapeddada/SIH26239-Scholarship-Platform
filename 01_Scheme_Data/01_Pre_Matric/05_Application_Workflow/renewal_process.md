\# Renewal Application Workflow

\## MoTA Pre-Matric Scholarship for ST Students (Classes IX and X)



\## 1. Purpose



This document describes the renewal process for a student who received the Pre-Matric Scholarship for Class IX and is applying for renewal in Class X.



The renewal workflow reuses the student's previous application information wherever permitted and checks academic progression and continuing eligibility.



\## 2. Renewal Eligibility Basis



According to the cited MoTA guideline:



\- Renewal is applicable for progression from Class IX to Class X.

\- The student must pass Class IX.

\- Renewal is subject to good conduct.

\- Renewal is subject to regular attendance.

\- The student must not receive the scholarship again for the same class.

\- The income certificate obtained at admission to Class IX remains valid for Class X, subject to the guideline's conditions.



The applicable scheme conditions and officer verification process must also be followed.



\## 3. Actors Involved



\### Student

\- Logs in using the existing account.

\- Opens the previous Class IX application.

\- Selects the renewal option.

\- Updates changed information.

\- Provides academic progression evidence and any other required information.

\- Submits the renewal application.

\- Tracks renewal status.



\### Institute Nodal Officer

\- Reviews the student's academic progression.

\- Checks the previous application and renewal details.

\- Reviews the AI-assisted document report where applicable.

\- Verifies or returns the application for correction.



\### District Nodal Officer

\- Reviews the institute verification result.

\- Checks the applicable district-level information.

\- Records verification remarks and action.



\### State Nodal Officer

\- Reviews the application at the State-level stage.

\- Checks the applicable scheme conditions.

\- Completes the configured verification and approval workflow.



\## 4. Renewal Workflow



\### Step 1: Student Login



1\. Student opens the scholarship portal.

2\. Student enters existing login credentials.

3\. System authenticates the student.

4\. Student dashboard displays previous applications.



\### Step 2: Select Previous Application



1\. Student selects the previous Class IX scholarship application.

2\. System retrieves the previous application details.

3\. System displays the previous Application ID and award information, if recorded.

4\. Student selects Renew Application.



The system must ensure that the renewal is linked to the correct student and previous application.



\### Step 3: Renewal Eligibility Pre-check



The system checks:

\- Whether a previous Class IX application or award record exists.

\- Whether the student is applying for Class X.

\- Whether the previous application belongs to the same scheme.

\- Whether the previous award history contains any conflicting record.



If the previous application cannot be located, the case is sent for manual verification.



\### Step 4: Academic Progression Information



The student provides or confirms:

\- Previous class: IX.

\- Current class: X.

\- Previous academic year.

\- Current academic year.

\- Class IX result.

\- School details.



The student provides the academic result or promotion evidence requested by the applicable portal or institution.



The system checks whether the student passed Class IX.



If the result is missing or unclear, the system marks the application incomplete or sends it for manual review.



If the student did not pass Class IX, the renewal condition is not satisfied under the cited guideline.



\### Step 5: Update Application Information



The system loads the previous application details.



The student reviews and updates information that has changed, such as:

\- Address.

\- Mobile number.

\- School details.

\- Bank information.

\- Guardian information, where applicable.



The student should not need to re-enter unchanged information unnecessarily.



\### Step 6: Document Requirements for Renewal



The system checks the available previously verified documents.



Documents and information may include:

\- Previous application reference.

\- Class IX result or promotion evidence.

\- Updated information or documents where necessary.

\- Disability certificate, if the student claims the applicable conditional benefit and the certificate or relevant details need to be provided or updated.



The previously submitted income certificate obtained at admission to Class IX may be reused for Class X when it satisfies the guideline's validity requirements.



Do not automatically demand a new income certificate for every renewal application.



The exact renewal upload requirements must follow the applicable portal or State process.



\### Step 7: AI-Assisted Document Processing



If new or updated documents are uploaded, the system performs the applicable checks:



1\. OpenCV image preprocessing.

2\. Document type classification.

3\. PaddleOCR text extraction.

4\. Regex and spaCy-based field extraction.

5\. Field format validation.

6\. Comparison with previous application information.



Example:



Previous application name:

Sample Student



New academic result name:

Sample Studant



The system may flag a possible spelling difference for officer review.



It must not automatically reject the renewal.



\### Step 8: Renewal Rules Engine



The system evaluates:



\- Previous Class IX application record.

\- Current Class X status.

\- Class IX result.

\- Good conduct confirmation.

\- Regular attendance confirmation.

\- Previous award history for Class X.

\- Income certificate validity.

\- Continuing applicable scheme conditions.



Possible results:

\- Provisionally eligible for officer verification.

\- Incomplete information.

\- Manual review required.

\- Renewal condition not satisfied.



\### Step 9: Generate Renewal Verification Report



The system generates a report containing:



\- Student ID.

\- Previous Application ID.

\- Renewal Application ID.

\- Previous and current academic years.

\- Previous and current class.

\- Class IX result.

\- Documents reused.

\- Newly uploaded documents.

\- Extracted information.

\- Possible mismatches.

\- Renewal rule results.

\- Manual-review flags.



\### Step 10: Submit Renewal Application



1\. Student reviews the renewal details.

2\. Student confirms the declaration.

3\. Student submits the renewal application.

4\. System generates a unique renewal Application ID.

5\. System updates the status to Submitted.



Example:



Previous application:

PM2025-AP-000001



Renewal application:

PM2026-AP-000001



These are illustrative synthetic IDs only.



\### Step 11: Institute-Level Verification



The Institute Nodal Officer:

\- Opens the renewal application.

\- Checks the previous scholarship record.

\- Reviews Class IX result or promotion evidence.

\- Checks conduct and attendance confirmation.

\- Reviews the AI verification report.

\- Verifies or returns the application for correction.

\- Records remarks and action history.



\### Step 12: District and State Verification



The application moves through the configured District and State verification stages.



Each officer:

\- Reviews previous verification remarks.

\- Checks the application and relevant evidence.

\- Records the verification result.

\- Returns the application for correction or forwards it, as permitted by the workflow.



\### Step 13: Final Decision and Simulated Payment



After the configured officer approval stage:



1\. The application receives its final decision.

2\. If approved, it moves to the simulated payment module.

3\. The system generates a fictional payment transaction reference.

4\. Payment status is updated.

5\. The student views the status on the dashboard.



No actual payment is performed by the prototype.



\## 5. Renewal Status Values



| Status | Meaning |

|---|---|

| Renewal Available | Student can start the renewal workflow. |

| Draft | Renewal application has been started but not submitted. |

| Submitted | Renewal application has been submitted. |

| Academic Verification | Class IX result or promotion evidence is being checked. |

| AI Processing | New or updated documents are being processed. |

| Incomplete | Required renewal information is missing. |

| Correction Required | Student must correct information or upload evidence. |

| Institute Verification | Awaiting Institute Nodal Officer review. |

| District Verification | Awaiting District Nodal Officer review. |

| State Verification | Awaiting State Nodal Officer review. |

| Approved | Renewal has received the configured final approval. |

| Rejected | Renewal has been rejected with a recorded reason. |

| Payment Pending | Approved renewal is awaiting simulated payment. |

| Payment Successful | Simulated payment is marked successful. |

| Payment Failed | Simulated payment is marked failed. |



\## 6. Fresh Application vs Renewal



| Feature | Fresh Application | Renewal |

|---|---|---|

| Student account | New or existing | Existing |

| Previous application | Not required | Required |

| Target class | IX or X, subject to scheme conditions | Class X |

| Class IX result | Not applicable for a Class IX fresh applicant | Required |

| Previous documents | Uploaded as required | Reused where permitted |

| Income certificate | Required under scheme conditions | Class IX certificate may remain valid for X |

| AI processing | Uploaded documents | New or updated documents |

| Eligibility checks | Initial eligibility | Continuing eligibility and academic progression |

| Officer verification | Required | Required |

| Payment | Simulated | Simulated |



\## 7. Important Renewal Rules



\- A renewal must be linked to the correct previous application.

\- The student must pass Class IX for renewal in Class X.

\- The same class must not receive a second scholarship award.

\- Good conduct and regular attendance must be confirmed.

\- Do not invent a universal numeric attendance percentage.

\- Do not automatically demand a new income certificate for Class X when the existing certificate remains valid.

\- Missing academic evidence must be marked incomplete or sent for review.

\- Final renewal approval belongs to the authorised officers.



\## 8. Official Reference



Ministry of Tribal Affairs, Government of India.



Guidelines for Pre-Matric Scholarship for ST Students studying in Classes IX and X, dated 17 October 2022.



Official PDF:

https://tribal.nic.in/downloads/guidelines/pre-matric/guidelines-Pre-matric-17-Oct-2022.pdf



Relevant sections:

\- Section 3.2 – Eligibility.

\- Section 3.5 – Duration and renewal.

\- Section 4 – Application procedure.



The guideline states coverage through 2025–26. Verify continuation orders and amendments before using this as a current-year administrative specification.

