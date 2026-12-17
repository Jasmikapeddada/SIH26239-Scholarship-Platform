PRE-MATRIC SCHOLARSHIP
ELIGIBILITY AND RULES DATASET
==============================================

Folder:
03_Eligibility_and_Rules

Scheme:
MoTA Pre-Matric Scholarship for ST Students
studying in Classes IX and X


1. PURPOSE
----------

This folder contains the eligibility conditions, renewal
conditions, exceptions and special rules for the Pre-Matric
Scholarship.

These files are prepared as reference data for the
AI-Powered Scholarship Document Intelligence and
Fellowship Management System.

The data will help the project team implement a
rule-based eligibility evaluation module.


2. FILES IN THIS FOLDER
-----------------------

1. eligibility_rules.json

   Contains the main eligibility conditions for the
   Pre-Matric Scholarship.

   It includes:
   - Scheduled Tribe category requirement.
   - Domicile State or UT requirement.
   - Class IX and X requirement.
   - Recognised school requirement.
   - Annual family income limit.
   - Income calculation conditions.
   - Income certificate validity.
   - Bank account requirements.
   - Aadhaar and mobile linkage.
   - Other scholarship restriction.
   - Previous award restriction.
   - Good conduct and regular attendance.
   - Application routing conditions.
   - Conditional disability allowance information.

   Intended use:
   The Eligibility Rules Engine can read these conditions
   and evaluate the information entered in a student's
   application.


2. renewal_rules.json

   Contains conditions for renewal from Class IX to
   Class X.

   It includes:
   - Previous Class IX scholarship record.
   - Promotion to Class X.
   - Passing Class IX.
   - Good conduct.
   - Regular attendance.
   - Same-class award restriction.
   - Income certificate validity.
   - Continued eligibility verification.
   - Officer verification stages.

   Intended use:
   The renewal module can use these conditions to
   evaluate renewal applications.


3. exceptions.md

   Contains special circumstances and cases that require
   additional attention.

   It includes:
   - Orphan students supported by guardians.
   - Special income calculation cases.
   - Income certificate validity.
   - Students studying outside their domicile State.
   - Students repeating a class.
   - Disability allowance.
   - Attendance requirement.
   - Other scholarship cases.
   - Bank and Aadhaar linkage.
   - Missing or incorrect documents.
   - Application deadlines.
   - Guideline validity and AI limitations.

   Intended use:
   Developers and team members can refer to this file
   while implementing exception handling and manual
   verification.


4. README.txt

   Explains the contents and purpose of this folder.


3. RULE EVALUATION RESULTS
--------------------------

The project should support the following evaluation results:

PASS
    The available information satisfies the specified rule.

FAIL
    The available and verified information does not satisfy
    the specified rule.

MANUAL_REVIEW
    An officer must examine the case because the information
    is unclear, conflicting or requires official verification.

NOT_APPLICABLE
    The rule does not apply to the applicant because a
    recognised exception or condition applies.

NOT_EVALUATED
    The system does not have sufficient information to
    evaluate the rule.

IMPORTANT:
A missing document or missing information must not
automatically be treated as proof of ineligibility.


4. IMPORTANT IMPLEMENTATION NOTES
---------------------------------

1. These files describe central MoTA scheme conditions.

2. State-specific implementation conditions must be stored
   separately from the central rules.

3. Do not mix Andhra Pradesh-specific portal conditions
   with central MoTA eligibility conditions.

4. Do not invent attendance percentages or other conditions
   that are not supported by the official guideline.

5. All rules must be versioned by academic year.

6. The system must generate an explainable eligibility
   report showing:
   - Rule ID.
   - Rule description.
   - Evaluation result.
   - Reason for the result.
   - Information or document used.
   - Whether officer verification is required.

7. AI-generated document extraction and mismatch alerts
   must not be treated as final proof of eligibility or
   ineligibility.

8. The final scholarship decision must be made by the
   authorised officers.


5. OFFICIAL SOURCE
------------------

Ministry of Tribal Affairs
Government of India

Guidelines for Pre-Matric Scholarship for ST Students
studying in Classes IX and X.

Guideline date:
17 October 2022

Official PDF:
https://tribal.nic.in/downloads/guidelines/pre-matric/guidelines-Pre-matric-17-Oct-2022.pdf

The guideline states coverage from 2021-22 to 2025-26.

IMPORTANT:
Before using these rules for academic year 2026-27 or
later, verify whether the scheme has been continued and
whether new guidelines or amendments have been issued.


6. DATASET AND TESTING POLICY
-----------------------------

For the project prototype:

- Use synthetic student records.
- Use fictional application IDs.
- Use sample or generated documents.
- Do not store real Aadhaar numbers.
- Do not store real bank account details.
- Use fictional officer accounts.
- Simulate payment processing.
- Do not connect to actual government payment systems.

These files are intended for academic project development
and demonstration. They do not replace official government
guidelines or decisions made by authorised authorities.


END OF README
==============================================