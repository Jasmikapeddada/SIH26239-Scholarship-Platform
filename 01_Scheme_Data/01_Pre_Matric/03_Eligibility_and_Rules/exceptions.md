\# Pre-Matric Scholarship – Exceptions and Special Rules



\## 1. Purpose



This document records exceptions, special conditions and situations that require additional verification for the MoTA Pre-Matric Scholarship for ST Students studying in Classes IX and X.



These rules help the Eligibility Rules Engine avoid incorrect automatic rejection.



The AI system and rules engine must assist officers. They must not replace the authorised officer's final decision.



\## 2. Orphan Student Supported by a Guardian



\- The guideline provides an exception to the family income condition for an orphan student supported by a guardian.

\- The system must not automatically reject such an applicant because the guardian's income exceeds the normal family income limit.

\- The applicant's orphan status and guardian-supported circumstances must be verified.

\- Supporting documents may be required by the applicable portal or authority.

\- The final applicability of the exception must be confirmed by the authorised officer.



System action: `manual\_review` or `not\_applicable` for the normal income-limit check, depending on verified circumstances.



\## 3. Income Calculation – Both Parents Working



When both parents are working:



\- Consider the combined gross annual income of the father and mother.

\- Do not include the income of other earning family members in this calculation, as specified in the guideline.

\- Do not independently apply tax deductions or exemptions to reduce the gross income.

\- Compare the applicable income with the annual limit of INR 2,50,000.



If the income certificate and declared information do not match, flag the application for officer verification.



\## 4. Income Calculation – Only One Parent Alive



When only one parent is alive:



\- Consider the income of the surviving parent.

\- Verify the relevant family circumstances and income certificate.

\- If the submitted information is unclear, send the application for manual review.



\## 5. Income Certificate Validity



The guideline specifies:



\- The income certificate is obtained once at the time of admission to Class IX.

\- It remains valid for Class X.

\- It should be issued in the same year as admission to Class IX.

\- For salaried parents, the previous financial year's income is considered.



The system must not automatically demand a new income certificate for Class X if the existing certificate satisfies the guideline.



If the certificate's issue date, income period or validity is unclear, send it for officer verification.



\## 6. Student Studying Outside the Domicile State



A student may study in a State or UT different from their domicile.



In such a case:



\- The application is processed by the student's domicile State or UT.

\- The system should identify the domicile State from the verified application information.

\- The institution's State must not automatically be treated as the student's domicile State.

\- The application should be routed according to the applicable domicile-State process.



System action: Route to the domicile State or UT's designated processing workflow.



\## 7. Student Repeating the Same Class



The guideline does not permit a student to receive the scholarship again for the same class.



Examples:



\- A student who received the scholarship for Class IX must not receive another award for Class IX merely because they repeat the class.

\- A student progressing from Class IX to Class X may apply for renewal after passing Class IX.



The system should check previous award records.



If previous award information is unavailable, the application must be sent for manual verification instead of assuming that the student has never received the scholarship.



\## 8. Disability and Additional Allowance



The guideline provides additional allowance for eligible students with disabilities.



The guideline specifies:



\- Day scholar: INR 600 per month.

\- Hosteller: INR 800 per month.

\- The additional allowance is payable for 12 months.

\- A certificate from the competent State or UT medical authority is required.



The guideline also refers to provisions for leprosy-cured students and students with sickle cell anaemia or thalassemia with the necessary certificate.



Important:



\- Disability is not a mandatory condition for receiving the ordinary scholarship.

\- The disability allowance is an additional conditional benefit.

\- The system must not reject an otherwise eligible student because they do not claim disability allowance.

\- The certificate and applicable benefit must be verified by the officer.



\## 9. Attendance Requirement



The guideline states that the scholarship is subject to regular attendance.



However:



\- The cited central guideline does not prescribe a universal numeric attendance percentage.

\- The system must not invent a 75% or any other central attendance threshold.

\- Attendance confirmation should be obtained through the institution or the applicable verification process.

\- If a State or UT has a separately applicable attendance condition, store it as a State-specific rule after verifying its official source.



System action: `manual\_review` when attendance information is unavailable or disputed.



\## 10. Other Scholarship Received by the Student



The guideline states that a student should not receive another scholarship simultaneously.



If the student declares another scholarship:



\- Record the scholarship name and relevant details.

\- Flag the possible overlap.

\- Send the case to an authorised officer for verification.

\- Do not automatically reject an application based only on an unclear declaration.



The officer must determine whether the other scholarship creates an actual eligibility conflict.



\## 11. Bank Account and Aadhaar Linkage



The guideline requires the relevant scheduled bank account and Aadhaar/mobile linkage conditions.



The system should check the declared status and flag incomplete information.



Important implementation rules:



\- Do not store complete Aadhaar numbers in AI training datasets.

\- Use masked or synthetic Aadhaar values for testing.

\- Do not collect real bank account numbers for the prototype.

\- Do not claim that the system performs real Aadhaar authentication or bank verification.

\- Use simulated verification results in the project demonstration.



\## 12. Documents Required by the Portal



The guideline lists documents such as:



\- Aadhaar number.

\- Domicile certificate.

\- Scheduled Tribe certificate.

\- Family income certificate.

\- Disability certificate, where applicable.

\- Scanned passport-size photograph.



The actual State or UT portal may request additional information or documents.



Therefore:



\- Keep central document requirements separate from portal-specific requirements.

\- Do not mark an additional document as a central MoTA requirement unless an official source confirms it.

\- If a required document is missing, mark the application incomplete.

\- If a document is unreadable or its details conflict with another document, flag it for review.



\## 13. Incorrect or Misrepresented Information



The guideline states that incorrect or misrepresented information can make an applicant ineligible.



The proposed system should:



\- Detect possible inconsistencies between submitted documents.

\- Highlight mismatched names, dates, certificate numbers or other extracted fields.

\- Generate an explanation of each detected issue.

\- Allow the student to correct application information where permitted.

\- Send suspected misrepresentation to an authorised officer.



An AI-generated mismatch is an alert, not proof of fraud.



\## 14. Application Deadlines



The guideline provides suggested application and verification timelines.



However, the actual dates may be announced by the relevant State or UT.



Therefore:



\- Do not hardcode the suggested dates as permanent deadlines.

\- Store academic-year deadlines as configurable values.

\- Verify the applicable State or UT notification before marking an application late.

\- The prototype may use sample dates for demonstration.



\## 15. Guideline Year and Amendments



The primary guideline used for this dataset is dated 17 October 2022 and states coverage from 2021–22 to 2025–26.



Before using the rules for 2026–27 or later:



\- Check whether the scheme has been continued.

\- Check for new MoTA guidelines or amendments.

\- Update the eligibility rules and financial benefit configuration.

\- Preserve the previous rule version for historical applications.



Do not assume that an older guideline automatically remains unchanged for a new academic year.



\## 16. AI and Rules Engine Limitations



The system may perform:



\- Document image preprocessing.

\- OCR-based text extraction.

\- Document classification.

\- Field extraction.

\- Cross-document information comparison.

\- Completeness checking.

\- Rule-based eligibility evaluation.

\- Mismatch and exception flagging.



The system must not claim to:



\- Authenticate the genuineness of a government certificate solely through OCR or image processing.

\- Confirm a student's legal ST status independently.

\- Make the final scholarship sanction decision.

\- Perform real Aadhaar authentication.

\- Verify real bank accounts without an authorised integration.

\- Release actual scholarship funds.



All final decisions must remain with the authorised officers.



\## 17. Prototype Testing Policy



For project development and demonstrations:



\- Use synthetic student records.

\- Use fictional names and application IDs.

\- Use sample or generated document images.

\- Use masked or fictional identity information.

\- Use fictional officer accounts and role-based access.

\- Simulate application verification and payment status.

\- Do not use real student Aadhaar numbers, bank details or confidential government records.



\## 18. Official Reference



Primary source:



Ministry of Tribal Affairs, Government of India.



Guidelines for Pre-Matric Scholarship for ST Students studying in Classes IX and X, dated 17 October 2022.



Official PDF:

https://tribal.nic.in/downloads/guidelines/pre-matric/guidelines-Pre-matric-17-Oct-2022.pdf



Important sections:

\- Section 3.2 – Eligibility and income calculation.

\- Section 3.4 – Rates and duration of scholarship.

\- Section 3.5 – Duration and renewal.

\- Section 4 – Application procedure.

\- Section 5 – Documents required.



The guideline states coverage through 2025–26. Verify subsequent continuation orders and amendments before using these rules for 2026–27 or later.

