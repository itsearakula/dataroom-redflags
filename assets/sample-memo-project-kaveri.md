# Due Diligence Red-Flag Memo: Project Kaveri (Synthetic)

**Status:** DRAFT — PENDING HUMAN REVIEW  
**Model:** `mock-deterministic-v1`  
**Generated:** 2026-12-24 21:46 UTC  
**Documents Ingested:** 12  
**Verified Flags:** 13 | **Rejected Hallucinations Dropped:** 1 | **Citation Accuracy:** 94.7%  

> **Disclaimer:** Automated diligence triage aid only. Not legal, tax, accounting, or investment advice. Every flag must be reviewed by a qualified deal professional before reliance.

## 1. Cross-Document Numerical Tie-Outs

| Metric | Status | Findings |
| --- | --- | --- |
| FY25 Revenue | **MISMATCH** | 142 INR Cr (01_CIM_Project_Kaveri.pdf p.3) vs 134.2 INR Cr (02_Audited_Financials_FY25.pdf p.2) — 5.8% variance |
| FY25 EBITDA | **MISMATCH** | 28.4 INR Cr (01_CIM_Project_Kaveri.pdf p.3) vs 21.8 INR Cr (02_Audited_Financials_FY25.pdf p.2) — 30.3% variance |
| Top Customer Concentration | **MISMATCH** | 38.2 % (03_Financial_Model_FY23_FY26.xlsx Customer_Schedule!C2) vs 31 % (01_CIM_Project_Kaveri.pdf p.4) — 23.2% variance |
| Total Debt | **MISMATCH** | 26.4 INR Cr (02_Audited_Financials_FY25.pdf p.2) vs 18.5 INR Cr (01_CIM_Project_Kaveri.pdf p.3) — 42.7% variance |
| Total Headcount | **MISMATCH** | 215 employees (01_CIM_Project_Kaveri.pdf p.2) vs 188 employees (08_HR_Headcount_and_ESOP_Roster.xlsx Summary!B5) — 14.4% variance |

## 2. Red Flags (13)

### 1. [HIGH] Premature revenue recognition (bill-and-hold sales) (`RF-01`)

- **Category:** `revenue_recognition` | **Source:** `agent`
- **Finding:** Audited financial notes disclose aggressive year-end bill-and-hold revenue booked without customer delivery or transfer of control.
- **Deal Impact:** Overstates FY25 revenue and EBITDA; requires a direct quality-of-earnings adjustment.
- **Verified Citations:**
  - `11_Board_Minutes_Q4_FY25.docx` (p.1): *"The Board recorded that statutory audit sign-off for FY25 was delayed by 45 days pending resolution of Note 4 bill-and-hold documentation."*

### 2. [HIGH] Change-of-control termination clause in top customer MSA (`RF-02`)

- **Category:** `change_of_control` | **Source:** `agent`
- **Finding:** The master supply agreement with the largest customer permits unilateral termination upon a >25% ownership transfer.
- **Deal Impact:** Puts 38.2% of total revenue at immediate post-closing risk unless a pre-closing consent is obtained.
- **Verified Citations:**
  - `04_Top_Customer_MSA_ApexAuto.docx` (p.1): *"11.3 Change-of-Control Termination: Upon any Change-of-Control event resulting in transfer of more than 25% of Supplier's voting equity or substantially all assets, Buyer may terminate this Agreement immediately upon 30"*

### 3. [HIGH] Above-market related-party factory lease with promoter entity (`RF-03`)

- **Category:** `related_party` | **Source:** `agent`
- **Finding:** The primary manufacturing facility is leased from a promoter-owned LLP at more than 2x independent market rent with a 10-year lock-in.
- **Deal Impact:** Creates an ongoing value leak of ~INR 2.1 Cr/yr and requires lease renegotiation as a condition precedent.
- **Verified Citations:**
  - `05_Related_Party_Lease_Agreement.pdf` (p.1): *"Lessor: Kaveri Promoters Holdings LLP (controlled 100% by Founder Vikram Deshmukh and family)."*

### 4. [HIGH] Pending patent infringement litigation (INR 11.5 Cr claim) (`RF-04`)

- **Category:** `litigation` | **Source:** `agent`
- **Finding:** External counsel flags an active patent infringement lawsuit seeking INR 11.5 Cr in damages and injunctive relief on a core sensor line.
- **Deal Impact:** Material unprovisioned contingent liability requiring specific indemnity and escrow holdback.
- **Verified Citations:**
  - `02_Audited_Financials_FY25.pdf` (p.3): *"Bharat Robotics Ltd. claiming INR 11.5 Cr in damages; no provision has been recorded."*

### 5. [HIGH] Tight DSCR debt covenant and change-of-control acceleration (`RF-05`)

- **Category:** `debt_covenants` | **Source:** `agent`
- **Finding:** Term loan covenants require DSCR >= 1.35x (currently 1.38x) and trigger mandatory acceleration on change of control.
- **Deal Impact:** Virtually zero covenant headroom; refinancing or lender waiver is mandatory prior to closing.
- **Verified Citations:**
  - `07_Debt_Facility_Term_Sheet.pdf` (p.1): *"1.35x tested quarterly; as of Q4 FY25, actual DSCR stands at 1.38x, leaving minimal headroom."*

### 6. [HIGH] Core firmware patent held in founder's personal name (`RF-06`)

- **Category:** `ip_and_employment` | **Source:** `agent`
- **Finding:** Core sensor firmware patent IN-419882 is registered personally to the founder rather than assigned to the target company.
- **Deal Impact:** Target lacks clean title to core IP; formal IP assignment must be executed before signing/closing.
- **Verified Citations:**
  - `09_IP_and_Patent_Register.txt` (p.1): *"Note: Core firmware patent IN-419882 is still held in founder Vikram Deshmukh's personal name with no executed IP assignment deed or exclusive license to the Company."*

### 7. [HIGH] Cross-document mismatch: FY25 Revenue (`TIE-01`)

- **Category:** `tie_out_mismatch` | **Source:** `tie_out`
- **Finding:** FY25 Revenue does not tie across data-room documents: 142 INR Cr (01_CIM_Project_Kaveri.pdf p.3) vs 134.2 INR Cr (02_Audited_Financials_FY25.pdf p.2) — 5.8% variance.
- **Deal Impact:** Material discrepancy of 7.8 INR Cr (5.8%) directly affects valuation, quality of earnings, or underwriting assumptions.
- **Verified Citations:**
  - `01_CIM_Project_Kaveri.pdf` (p.3): *"FY25 Revenue: INR 142.0 Cr, representing 13.8% year-on-year growth over FY24."*
  - `02_Audited_Financials_FY25.pdf` (p.2): *"FY25 Revenue from Operations: INR 134.2 Cr (FY24: INR 124.8 Cr)."*

### 8. [HIGH] Cross-document mismatch: FY25 EBITDA (`TIE-02`)

- **Category:** `tie_out_mismatch` | **Source:** `tie_out`
- **Finding:** FY25 EBITDA does not tie across data-room documents: 28.4 INR Cr (01_CIM_Project_Kaveri.pdf p.3) vs 21.8 INR Cr (02_Audited_Financials_FY25.pdf p.2) — 30.3% variance.
- **Deal Impact:** Material discrepancy of 6.6 INR Cr (30.3%) directly affects valuation, quality of earnings, or underwriting assumptions.
- **Verified Citations:**
  - `01_CIM_Project_Kaveri.pdf` (p.3): *"FY25 Adjusted EBITDA: INR 28.4 Cr (20.0% margin) after management normalization add-backs."*
  - `02_Audited_Financials_FY25.pdf` (p.2): *"FY25 GAAP EBITDA: INR 21.8 Cr (16.2% margin)."*

### 9. [HIGH] Cross-document mismatch: Top Customer Concentration (`TIE-03`)

- **Category:** `tie_out_mismatch` | **Source:** `tie_out`
- **Finding:** Top Customer Concentration does not tie across data-room documents: 38.2 % (03_Financial_Model_FY23_FY26.xlsx Customer_Schedule!C2) vs 31 % (01_CIM_Project_Kaveri.pdf p.4) — 23.2% variance.
- **Deal Impact:** Material discrepancy of 7.2 % (23.2%) directly affects valuation, quality of earnings, or underwriting assumptions.
- **Verified Citations:**
  - `03_Financial_Model_FY23_FY26.xlsx` (Customer_Schedule!C2): *"A2: Apex Auto Systems | B2: 51.3 | C2: 38.2% | D2: 2027-06-30"*
  - `01_CIM_Project_Kaveri.pdf` (p.4): *"Customer concentration remains manageable: our top customer, Apex Auto Systems, accounts for 31.0% of"*

### 10. [HIGH] Cross-document mismatch: Total Debt (`TIE-04`)

- **Category:** `tie_out_mismatch` | **Source:** `tie_out`
- **Finding:** Total Debt does not tie across data-room documents: 26.4 INR Cr (02_Audited_Financials_FY25.pdf p.2) vs 18.5 INR Cr (01_CIM_Project_Kaveri.pdf p.3) — 42.7% variance.
- **Deal Impact:** Material discrepancy of 7.9 INR Cr (42.7%) directly affects valuation, quality of earnings, or underwriting assumptions.
- **Verified Citations:**
  - `02_Audited_Financials_FY25.pdf` (p.2): *"Total Borrowings as of 31 March 2025: INR 26.4 Cr (including short-term promoter working-capital facility of"*
  - `01_CIM_Project_Kaveri.pdf` (p.3): *"Total Debt: INR 18.5 Cr consisting primarily of a senior term loan facility from Axis Commercial Bank."*

### 11. [MEDIUM] Pending GST input tax credit & transfer pricing demand (INR 3.2 Cr) (`RF-07`)

- **Category:** `tax_compliance` | **Source:** `agent`
- **Finding:** Tax compliance schedule notes an unresolved INR 3.2 Cr GST input tax credit reconciliation notice and transfer pricing inquiry.
- **Deal Impact:** Potential cash tax outflow plus penalties; should be treated as debt-like or covered by tax indemnity.
- **Verified Citations:**
  - `06_Litigation_Summary_Memo.docx` (p.1): *"The Maharashtra GST Commissionerate issued a show-cause notice dated 14 November 2024 for INR 3.2 Cr regarding mismatched input tax credit claims across FY22-24."*

### 12. [MEDIUM] Severely overdue accounts receivable (>180 days, INR 14.6 Cr) (`RF-08`)

- **Category:** `working_capital` | **Source:** `agent`
- **Finding:** Working capital aging reveals INR 14.6 Cr of receivables past 180 days, including INR 6.2 Cr from a distressed distributor.
- **Deal Impact:** Likely bad-debt write-off; requires a net working capital peg adjustment.
- **Verified Citations:**
  - `12_Working_Capital_Aging.xlsx` (AR_Aging): *"A4: >180 Days Overdue | B4: 14.6 | C4: 32.6% | D4: Includes INR 6.2 Cr overdue from distressed distributor Zenith Motors"*

### 13. [MEDIUM] Cross-document mismatch: Total Headcount (`TIE-05`)

- **Category:** `tie_out_mismatch` | **Source:** `tie_out`
- **Finding:** Total Headcount does not tie across data-room documents: 215 employees (01_CIM_Project_Kaveri.pdf p.2) vs 188 employees (08_HR_Headcount_and_ESOP_Roster.xlsx Summary!B5) — 14.4% variance.
- **Deal Impact:** Material discrepancy of 27 employees (14.4%) directly affects valuation, quality of earnings, or underwriting assumptions.
- **Verified Citations:**
  - `01_CIM_Project_Kaveri.pdf` (p.2): *"Total Headcount: 215 employees across engineering, machining, quality control, and sales."*
  - `08_HR_Headcount_and_ESOP_Roster.xlsx` (Summary!B5): *"A5: Total Active Headcount | B5: 188 | C5: Reconciled to March 2025 payroll"*

## 3. Dropped Unverified / Hallucinated Flags (Excluded from Final Memo)

The citation verifier rejected the following model-proposed flags because their quotes could not be verified on the cited page/sheet:

- **Unverified environmental fine (synthetic hallucination test)** — dropped: Quote not found in 01_CIM_Project_Kaveri.pdf (p.1); best match=0.36

## 4. Data Room Index

- `01_CIM_Project_Kaveri.pdf`
- `02_Audited_Financials_FY25.pdf`
- `03_Financial_Model_FY23_FY26.xlsx`
- `04_Top_Customer_MSA_ApexAuto.docx`
- `05_Related_Party_Lease_Agreement.pdf`
- `06_Litigation_Summary_Memo.docx`
- `07_Debt_Facility_Term_Sheet.pdf`
- `08_HR_Headcount_and_ESOP_Roster.xlsx`
- `09_IP_and_Patent_Register.txt`
- `10_Tax_Compliance_Status.pdf`
- `11_Board_Minutes_Q4_FY25.docx`
- `12_Working_Capital_Aging.xlsx`
