# NFST – Exceptions and Special Rules

## 1. Purpose

Cases needing extra care. AI and rules engine assist officers; they never replace the officer's decision.

## 2. Income

- No income ceiling is stated. Never reject on income.

System action: `not_applicable`

## 3. Age boundary

- Born on or after 1 Aug 1990: pass. Born before 2 Aug 1989: over limit. In between, the wording and the portal date (1 July 1990) need confirmation.

System action: `manual_review`

## 4. 55% PG marks

- On the portal, not in the revised guidelines. Do not auto-reject.

System action: `manual_review`

## 5. Ph.D directly after Graduation

- Graduation marksheet is considered.

System action: `pass to officer`

## 6. CGPA/OGPA

- Use the University's conversion formula.

System action: `manual_review`

## 7. Unfilled exam-group seats

- Redistribute in proportion among groups with candidates.

System action: `selection engine`

## 8. Unfilled horizontal seats

- Divyangjan to PVTG to Women to open merit.

System action: `selection engine`

## 9. Women 30%

- Lowest open-merit male in the same exam group is replaced by the next woman.

System action: `selection engine`

## 10. Tie in marks

- Older candidate first, then higher marks.

System action: `selection engine`

## 11. Late selection

- Only the remaining course period is funded.

System action: `compute remaining tenure`

## 12. Earlier scholars

- Scholars under old guidelines complete under them; new rates from 1 April 2026.

System action: `manual_review`

## 13. Scheme transfer

- Once per course; adjust tenure and amount already received.

System action: `manual_review`

## 14. Change of university

- NOC from both and Ministry approval.

System action: `manual_review`

## 15. Change of subject

- University approval; no extension beyond 5 years.

System action: `manual_review`

## 16. Maternity/paternity leave

- No fellowship during leave; equal extension.

System action: `pause and extend`

## 17. Hostel resident

- Lower of hostel fee or eligible HRA.

System action: `hra = min`

## 18. Discontinuation

- Refund all fellowship received within 1 month; 10% simple interest a year after.

System action: `manual_review`

## 19. Missing documents

- Guideline says failure to upload leads to rejection. Prototype still sends to officer.

System action: `incomplete`
