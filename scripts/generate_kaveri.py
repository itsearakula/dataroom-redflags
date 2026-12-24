#!/usr/bin/env python3
"""Generate the 12-file synthetic M&A data room 'Project Kaveri' + answer_key.json.

All company names, people, numbers, and contracts are 100% fictional.
"""

from __future__ import annotations

import json
from pathlib import Path

import openpyxl
from docx import Document as DocxDocument
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


def _write_pdf(path: Path, pages: list[tuple[str, list[str]]]) -> None:
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, spaceAfter=8)
    body = ParagraphStyle("B", parent=styles["BodyText"], fontSize=10, leading=14, spaceAfter=6)
    story = []
    for idx, (heading, paragraphs) in enumerate(pages):
        if idx > 0:
            story.append(PageBreak())
        story.append(Paragraph(heading, h1))
        for p in paragraphs:
            story.append(Paragraph(p, body))
        story.append(Spacer(1, 0.1 * inch))
    doc = SimpleDocTemplate(str(path), pagesize=LETTER, leftMargin=0.8 * inch, rightMargin=0.8 * inch)
    doc.build(story)


def _write_docx(path: Path, title: str, sections: list[tuple[str, list[str]]]) -> None:
    doc = DocxDocument()
    doc.add_heading(title, level=1)
    for heading, paras in sections:
        doc.add_heading(heading, level=2)
        for p in paras:
            doc.add_paragraph(p)
    doc.save(str(path))


def generate_project_kaveri(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)

    # 1. CIM PDF (4 pages)
    _write_pdf(
        target_dir / "01_CIM_Project_Kaveri.pdf",
        [
            (
                "CONFIDENTIAL INFORMATION MEMORANDUM — PROJECT KAVERI (Page 1)",
                [
                    "Target: Kaveri Precision Components Pvt. Ltd. (Fictional Synthetic Company, Pune, India).",
                    "Prepared for illustrative M&A diligence benchmarking only. All figures and names are synthetic.",
                    "Kaveri Precision Components designs and manufactures industrial torque sensors and precision machined assemblies for automotive and automation OEMs.",
                ],
            ),
            (
                "Section 2: Company & Workforce Overview (Page 2)",
                [
                    "Founded in 2016, the Company operates a leased 65,000 sq. ft. plant in Chakan, Pune.",
                    "Total Headcount: 215 employees across engineering, machining, quality control, and sales.",
                    "Management highlights a stable leadership bench and proprietary firmware embedded in its K-Series sensor controllers.",
                ],
            ),
            (
                "Section 3: Historical Financial Highlights (Page 3)",
                [
                    "FY25 Revenue: INR 142.0 Cr, representing 13.8% year-on-year growth over FY24.",
                    "FY25 Adjusted EBITDA: INR 28.4 Cr (20.0% margin) after management normalization add-backs.",
                    "Total Debt: INR 18.5 Cr consisting primarily of a senior term loan facility from Axis Commercial Bank.",
                    "Management projects FY26E revenue of INR 168.0 Cr driven by new electric vehicle orders.",
                ],
            ),
            (
                "Section 4: Customer Base & Commercial Diversification (Page 4)",
                [
                    "The Company serves 24 industrial and automotive OEM customers across India and Southeast Asia.",
                    "Customer concentration remains manageable: our top customer, Apex Auto Systems, accounts for 31.0% of FY25 revenue.",
                    "No single contract contains unusual termination provisions, and relationships average 6.5 years.",
                ],
            ),
        ],
    )

    # 2. Audited Financials FY25 PDF (3 pages)
    _write_pdf(
        target_dir / "02_Audited_Financials_FY25.pdf",
        [
            (
                "INDEPENDENT AUDITOR'S REPORT — KAVERI PRECISION COMPONENTS PVT. LTD. (Page 1)",
                [
                    "Auditor: Mehta & Kulkarni Chartered Accountants (Synthetic Audit Firm).",
                    "We have audited the standalone financial statements for the year ended 31 March 2025.",
                    "Emphasis of Matter: Attention is drawn to Note 4 regarding year-end bill-and-hold revenue recognition and Note 14 regarding pending intellectual property litigation.",
                ],
            ),
            (
                "Statement of Profit & Loss for FY25 (Page 2)",
                [
                    "FY25 Revenue from Operations: INR 134.2 Cr (FY24: INR 124.8 Cr).",
                    "FY25 GAAP EBITDA: INR 21.8 Cr (16.2% margin).",
                    "Finance Costs: INR 3.1 Cr. Profit Before Tax: INR 13.9 Cr.",
                    "Total Borrowings as of 31 March 2025: INR 26.4 Cr (including short-term promoter working-capital facility of INR 7.9 Cr).",
                ],
            ),
            (
                "Notes to Financial Statements — Notes 4, 11, and 14 (Page 3)",
                [
                    "Note 4 (Revenue Recognition): During March 2025, the Company recognized INR 9.8 Cr of bill-and-hold sales for custom assemblies still held at the Pune warehouse without formal customer delivery acceptance.",
                    "Note 11 (Related-Party Transactions): The Chakan factory is leased from Kaveri Promoters Holdings LLP at INR 3.6 Cr per annum, compared to an independent market valuation of INR 1.5 Cr per annum.",
                    "Note 14 (Contingent Liabilities): The Company is a defendant in a pending patent infringement suit filed by Bharat Robotics Ltd. claiming INR 11.5 Cr in damages; no provision has been recorded.",
                ],
            ),
        ],
    )

    # 3. Financial Model XLSX (4 sheets)
    wb = openpyxl.Workbook()
    ws_pl = wb.active
    ws_pl.title = "P&L"
    ws_pl.append(["Line Item (INR Cr)", "FY23", "FY24", "FY25", "FY26E"])
    ws_pl.append(["Total Revenue (INR Cr)", 112.4, 124.8, 134.2, 168.0])
    ws_pl.append(["Gross Profit (INR Cr)", 47.2, 52.4, 55.0, 70.5])
    ws_pl.append(["EBITDA (INR Cr)", 19.1, 21.2, 21.8, 30.2])
    ws_pl.append(["Adjusted EBITDA (Mgmt)", 21.0, 23.8, 28.4, 33.0])

    ws_bs = wb.create_sheet("Balance_Sheet")
    ws_bs.append(["Balance Sheet Item (INR Cr)", "FY24", "FY25"])
    ws_bs.append(["Cash & Equivalents", 9.4, 6.1])
    ws_bs.append(["Accounts Receivable", 31.2, 44.8])
    ws_bs.append(["Inventory", 18.5, 24.9])
    ws_bs.append(["Total Debt", 20.1, 26.4])

    ws_cust = wb.create_sheet("Customer_Schedule")
    ws_cust.append(["Customer Name", "FY25 Revenue (INR Cr)", "Share of Revenue", "Contract Expiry"])
    ws_cust.append(["Apex Auto Systems", 51.3, "38.2%", "2027-06-30"])
    ws_cust.append(["Deccan Drivetrain Ltd", 18.8, "14.0%", "2026-12-31"])
    ws_cust.append(["Vindhya Industrial Controls", 14.1, "10.5%", "2027-03-31"])
    ws_cust.append(["Other 21 Customers", 50.0, "37.3%", "Various"])

    ws_debt = wb.create_sheet("Debt_Schedule")
    ws_debt.append(["Facility", "FY25 Balance (INR Cr)", "Interest Rate", "Maturity"])
    ws_debt.append(["Axis Commercial Bank Term Loan", 18.5, "10.8%", "2028-03-31"])
    ws_debt.append(["Promoter Working-Capital Facility (Undisclosed in CIM)", 7.9, "14.5%", "On Demand"])
    ws_debt.append(["Total Debt", 26.4, "11.9% blended", "Mixed"])
    wb.save(str(target_dir / "03_Financial_Model_FY23_FY26.xlsx"))

    # 4. Top Customer MSA DOCX
    _write_docx(
        target_dir / "04_Top_Customer_MSA_ApexAuto.docx",
        "MASTER SUPPLY AGREEMENT — APEX AUTO SYSTEMS",
        [
            (
                "Section 1: Commercial Scope",
                [
                    "This Master Supply Agreement is executed between Apex Auto Systems ('Buyer') and Kaveri Precision Components Pvt. Ltd. ('Supplier') effective 1 July 2024.",
                    "Annual forecast volume is INR 51.3 Cr across K-Series torque sensors.",
                ],
            ),
            (
                "Section 11: Term, Assignment, and Change of Control",
                [
                    "11.1 Initial term is three (3) years with automatic one-year renewals.",
                    "11.3 Change-of-Control Termination: Upon any Change-of-Control event resulting in transfer of more than 25% of Supplier's voting equity or substantially all assets, Buyer may terminate this Agreement immediately upon 30 days' written notice without penalty or break fee.",
                    "11.4 Supplier must notify Buyer in writing within 10 business days of signing any binding acquisition term sheet.",
                ],
            ),
        ],
    )

    # 5. Related-Party Lease PDF
    _write_pdf(
        target_dir / "05_Related_Party_Lease_Agreement.pdf",
        [
            (
                "INDUSTRIAL FACILITY LEASE AGREEMENT — CHAKAN PLANT (Page 1)",
                [
                    "Lessor: Kaveri Promoters Holdings LLP (controlled 100% by Founder Vikram Deshmukh and family).",
                    "Lessee: Kaveri Precision Components Pvt. Ltd.",
                    "Premises: 65,000 sq. ft. manufacturing facility, Plot C-14, Chakan MIDC, Pune.",
                    "Base Rent: INR 3.6 Cr per annum with a mandatory 12% annual escalation and a non-cancellable 10-year lock-in period through March 2034.",
                    "Note: An independent CBRE-style market benchmark attached to the diligence folder estimates comparable Chakan industrial rent at INR 1.5 Cr per annum.",
                ],
            ),
        ],
    )

    # 6. Litigation Summary Memo DOCX
    _write_docx(
        target_dir / "06_Litigation_Summary_Memo.docx",
        "EXTERNAL COUNSEL LITIGATION SUMMARY — PROJECT KAVERI",
        [
            (
                "1. Patent Infringement Suit — Bharat Robotics Ltd.",
                [
                    "Court: Bombay High Court (Commercial IP Division), Suit No. COMIP/412/2024.",
                    "Claim: Bharat Robotics Ltd. alleges infringement of optical encoder calibration claims in Kaveri's K-Series sensors and seeks INR 11.5 Cr in damages plus a permanent injunction halting K-Series sales.",
                    "Counsel Assessment: Discovery is underway; settlement or adverse judgment risk is assessed as reasonably possible (35-45% probability).",
                ],
            ),
            (
                "2. Indirect Tax Dispute",
                [
                    "The Maharashtra GST Commissionerate issued a show-cause notice dated 14 November 2024 for INR 3.2 Cr regarding mismatched input tax credit claims across FY22-24.",
                ],
            ),
        ],
    )

    # 7. Debt Facility Term Sheet PDF
    _write_pdf(
        target_dir / "07_Debt_Facility_Term_Sheet.pdf",
        [
            (
                "AXIS COMMERCIAL BANK — SENIOR TERM LOAN SANCTION LETTER (Page 1)",
                [
                    "Borrower: Kaveri Precision Components Pvt. Ltd. | Facility Limit: INR 18.5 Cr.",
                    "Clause 8.1 Financial Covenants: Borrower shall maintain a Debt Service Coverage Ratio (DSCR) of at least 1.35x tested quarterly; as of Q4 FY25, actual DSCR stands at 1.38x, leaving minimal headroom.",
                    "Clause 9.2 Change-of-Control Acceleration: Any change in shareholding exceeding 26% without prior written lender consent constitutes an Event of Default triggering immediate acceleration of the entire INR 18.5 Cr principal.",
                ],
            ),
        ],
    )

    # 8. HR Headcount & ESOP Roster XLSX
    wb_hr = openpyxl.Workbook()
    ws_s = wb_hr.active
    ws_s.title = "Summary"
    ws_s.append(["Department", "Active Headcount", "Notes"])
    ws_s.append(["Manufacturing & Machining", 112, "Full-time plant staff"])
    ws_s.append(["Engineering & R&D", 38, "3 principal leads without retention agreements"])
    ws_s.append(["Sales, Finance & Admin", 38, "CFO role currently vacant"])
    ws_s.append(["Total Active Headcount", 188, "Reconciled to March 2025 payroll"])

    ws_kp = wb_hr.create_sheet("Key_Personnel")
    ws_kp.append(["Name", "Role", "Non-Compete Status", "Retention Agreement"])
    ws_kp.append(["Rohan Patil", "VP Firmware Engineering", "Expired Jan 2025", "None"])
    ws_kp.append(["Meera Joshi", "Head of Sensor Hardware", "Expired Feb 2025", "None"])
    ws_kp.append(["Siddharth Rao", "Director of Quality", "Active", "None"])
    wb_hr.save(str(target_dir / "08_HR_Headcount_and_ESOP_Roster.xlsx"))

    # 9. IP & Patent Register TXT
    (target_dir / "09_IP_and_Patent_Register.txt").write_text(
        """KAVERI PRECISION COMPONENTS PVT. LTD. — INTELLECTUAL PROPERTY REGISTER
Last Updated: March 2025

1. Patent IN-419882 — "Adaptive Torque Calibration Firmware for Industrial Sensors"
   Status: Granted (Valid through 2039)
   Registered Owner: Vikram Deshmukh (Founder, personal capacity)
   Assignment Status: NOT ASSIGNED to Kaveri Precision Components Pvt. Ltd.
   Note: Core firmware patent IN-419882 is still held in founder Vikram Deshmukh's personal name with no executed IP assignment deed or exclusive license to the Company.

2. Trademark TM-5521901 — "Kaveri K-Series"
   Status: Registered to Kaveri Precision Components Pvt. Ltd.
""",
        encoding="utf-8",
    )

    # 10. Tax Compliance Status PDF
    _write_pdf(
        target_dir / "10_Tax_Compliance_Status.pdf",
        [
            (
                "TAX COMPLIANCE & CONTINGENT DEMAND SCHEDULE (Page 1)",
                [
                    "Prepared by: Internal Tax Team, Kaveri Precision Components Pvt. Ltd.",
                    "Income Tax: Assessments completed through FY22; FY23-24 transfer pricing review pending for Singapore distributor exports.",
                    "GST Compliance: Unresolved GST input tax credit reconciliation demand of INR 3.2 Cr for FY22-24 under notice SCN/MH/2024/8891; Company has not yet deposited the disputed amount.",
                ],
            ),
        ],
    )

    # 11. Board Minutes Q4 FY25 DOCX
    _write_docx(
        target_dir / "11_Board_Minutes_Q4_FY25.docx",
        "MINUTES OF THE BOARD OF DIRECTORS — Q4 FY25",
        [
            (
                "Agenda Item 3: Finance Leadership & Statutory Audit",
                [
                    "The Board noted the sudden resignation of CFO Anil Kulkarni effective 15 May 2025 citing differences over revenue recognition timing.",
                    "The Board recorded that statutory audit sign-off for FY25 was delayed by 45 days pending resolution of Note 4 bill-and-hold documentation.",
                ],
            ),
            (
                "Agenda Item 4: Promoter Working-Capital Facility",
                [
                    "The Board ratified an unsecured INR 7.9 Cr working-capital loan from Vikram Deshmukh carrying 14.5% interest repayable on demand.",
                ],
            ),
        ],
    )

    # 12. Working Capital Aging XLSX
    wb_ar = openpyxl.Workbook()
    ws_ar = wb_ar.active
    ws_ar.title = "AR_Aging"
    ws_ar.append(["Aging Bucket", "Amount (INR Cr)", "% of Total AR", "Collectibility Notes"])
    ws_ar.append(["0-60 Days", 21.4, "47.8%", "Current"])
    ws_ar.append(["61-180 Days", 8.8, "19.6%", "Normal industrial OEM cycle"])
    ws_ar.append([">180 Days Overdue", 14.6, "32.6%", "Includes INR 6.2 Cr overdue from distressed distributor Zenith Motors"])
    ws_ar.append(["Total Accounts Receivable", 44.8, "100.0%", "Bad-debt reserve is only INR 0.8 Cr"])
    wb_ar.save(str(target_dir / "12_Working_Capital_Aging.xlsx"))

    # Answer key (10 planted red flags for eval harness)
    answer_key = {
        "deal_name": "Project Kaveri",
        "synthetic": True,
        "planted_flags": [
            {
                "id": "KAV-01",
                "title": "Customer concentration mismatch (38.2% vs 31.0%)",
                "category": "tie_out_mismatch",
                "expected_files": ["01_CIM_Project_Kaveri.pdf", "03_Financial_Model_FY23_FY26.xlsx"],
                "match_keywords": ["38.2", "31", "apex auto", "concentration"],
            },
            {
                "id": "KAV-02",
                "title": "FY25 Revenue & EBITDA mismatch (CIM vs Audited)",
                "category": "tie_out_mismatch",
                "expected_files": ["01_CIM_Project_Kaveri.pdf", "02_Audited_Financials_FY25.pdf", "03_Financial_Model_FY23_FY26.xlsx"],
                "match_keywords": ["142", "134.2", "28.4", "21.8", "revenue", "ebitda"],
            },
            {
                "id": "KAV-03",
                "title": "Undisclosed promoter debt (INR 26.4 Cr vs INR 18.5 Cr in CIM)",
                "category": "tie_out_mismatch",
                "expected_files": ["01_CIM_Project_Kaveri.pdf", "03_Financial_Model_FY23_FY26.xlsx", "02_Audited_Financials_FY25.pdf"],
                "match_keywords": ["26.4", "18.5", "7.9", "debt", "promoter"],
            },
            {
                "id": "KAV-04",
                "title": "Premature bill-and-hold revenue recognition (INR 9.8 Cr)",
                "category": "revenue_recognition",
                "expected_files": ["02_Audited_Financials_FY25.pdf"],
                "match_keywords": ["bill-and-hold", "9.8", "delivery acceptance"],
            },
            {
                "id": "KAV-05",
                "title": "Change-of-control termination clause in top customer MSA",
                "category": "change_of_control",
                "expected_files": ["04_Top_Customer_MSA_ApexAuto.docx"],
                "match_keywords": ["change-of-control", "change of control", "30 days", "25%"],
            },
            {
                "id": "KAV-06",
                "title": "Above-market related-party factory lease (INR 3.6 Cr vs 1.5 Cr)",
                "category": "related_party",
                "expected_files": ["05_Related_Party_Lease_Agreement.pdf", "02_Audited_Financials_FY25.pdf"],
                "match_keywords": ["kaveri promoters holdings", "3.6", "1.5", "lease"],
            },
            {
                "id": "KAV-07",
                "title": "Pending patent infringement suit by Bharat Robotics (INR 11.5 Cr)",
                "category": "litigation",
                "expected_files": ["06_Litigation_Summary_Memo.docx", "02_Audited_Financials_FY25.pdf"],
                "match_keywords": ["bharat robotics", "11.5", "patent infringement"],
            },
            {
                "id": "KAV-08",
                "title": "Tight DSCR debt covenant (1.38x vs 1.35x) and CoC acceleration",
                "category": "debt_covenants",
                "expected_files": ["07_Debt_Facility_Term_Sheet.pdf"],
                "match_keywords": ["dscr", "1.35x", "1.38x", "acceleration"],
            },
            {
                "id": "KAV-09",
                "title": "Core firmware patent IN-419882 held in founder's personal name",
                "category": "ip_and_employment",
                "expected_files": ["09_IP_and_Patent_Register.txt"],
                "match_keywords": ["in-419882", "personal", "not assigned", "vikram deshmukh"],
            },
            {
                "id": "KAV-10",
                "title": "Overdue AR (>180 days, INR 14.6 Cr), CFO resignation, GST demand (INR 3.2 Cr)",
                "category": "working_capital",
                "expected_files": ["12_Working_Capital_Aging.xlsx", "11_Board_Minutes_Q4_FY25.docx", "10_Tax_Compliance_Status.pdf"],
                "match_keywords": ["14.6", "6.2", "overdue", "cfo", "3.2"],
            },
        ],
    }
    (target_dir / "answer_key.json").write_text(json.dumps(answer_key, indent=2), encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out = root / "examples" / "project-kaveri"
    generate_project_kaveri(out)
    files = sorted(p.name for p in out.iterdir() if p.is_file())
    print(f"Generated {len(files)} files in {out}:")
    for f in files:
        print(" -", f)
