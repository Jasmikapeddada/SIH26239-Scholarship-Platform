# Fresh Application Workflow

## MoTA National Fellowship for Higher Education of ST Students (NFST)

## 1. Purpose

How a research scholar applies for NFST for the first time (SIH26239 prototype).

## 2. Actors Involved

### Scholar
- Applies, uploads, tracks status, corrects defects.

### University/Institute Nodal Officer
- Verifies originals and continuation certificates.

### Ministry Officer
- Verifies, prepares merit list, processes payment.

### Selection Committee
- Decides the provisional list.

### System Administrator
- Manages roles and rules; makes no eligibility decisions.

## 3. Workflow

### Step 1: Registration

1. Read the guidelines.
2. Complete NSP One Time Registration (simulated).
3. Register on the portal named in the advertisement.
4. Consent to Aadhaar authentication (simulated).

### Step 2: Application Form

1. Enter personal and ST/PVTG/disability details.
2. Enter PG/Graduation marks and qualifying exam group.
3. Enter institution, course and admission date.

### Step 3: Document Upload

1. Upload documents listed in required_documents.json.
2. Merge semester marksheets into one PDF.

### Step 4: AI Verification

1. Run quality, classification, OCR and comparison checks.
2. Generate the report.

### Step 5: Institute Verification

1. Nodal officer checks originals.
2. Verify, mark defective, or reject with reason.

### Step 6: Ministry Scrutiny and Selection

1. Merit list by exam group and horizontal priorities.
2. Waiting list of 100.
3. Committee selection and provisional list.

### Step 7: Post-Selection

1. Submit Joining Report (Annexure II) and Undertaking (Annexure III).
2. University links details (Maker/Checker) within 30 days.
3. Ministry approves and issues the Final Award Letter.
4. If missed, the waiting list is used.

### Step 8: Payment

1. Calculate entitlement.
2. Create simulated monthly transaction.

## 4. Prototype Notes

- Use synthetic data only.
- No real Aadhaar, DigiLocker, PFMS or bank integration.
- AI is advisory; officers decide.
