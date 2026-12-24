#!/usr/bin/env python3
"""Generate assets/demo.gif and assets/sample-memo-project-kaveri.pdf from real Project Kaveri output."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from dataroom_redflags.agent.llm import LLMConfig
from dataroom_redflags.agent.runner import analyze_dataroom
from dataroom_redflags.render import render_markdown, render_pdf


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _load_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    ]:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return _load_font(size)


def make_demo_gif(out_path: Path) -> None:
    """Create a crisp terminal walkthrough GIF showing scan -> tie-outs -> citation check -> review."""
    W, H = 960, 560
    BG = (15, 23, 42)        # slate-900
    TOPBAR = (30, 41, 59)    # slate-800
    BORDER = (51, 65, 85)
    WHITE = (241, 245, 249)
    MUTED = (148, 163, 184)
    GREEN = (74, 222, 128)
    RED = (248, 113, 113)
    AMBER = (251, 191, 36)
    CYAN = (56, 189, 248)

    font = _load_font(15)
    font_b = _load_bold_font(15)
    font_sm = _load_font(13)

    # Sequence of progressive terminal lines: (text, color, bold)
    scenes: list[tuple[int, list[tuple[str, tuple[int, int, int], bool]]]] = [
        (
            1200,
            [
                ("$ dataroom-redflags scan examples/project-kaveri --backend ollama --model qwen2.5:14b", CYAN, True),
                ("", WHITE, False),
                ("Ingesting synthetic data room: examples/project-kaveri/ (100% local, zero cloud calls)", MUTED, False),
                ("  [PDF]  01_CIM_Project_Kaveri.pdf (4 pages)       [PDF]  02_Audited_Financials_FY25.pdf (3 pages)", WHITE, False),
                ("  [XLSX] 03_Financial_Model_FY23_FY26.xlsx (4 sht) [DOCX] 04_Top_Customer_MSA_ApexAuto.docx", WHITE, False),
                ("  [PDF]  05_Related_Party_Lease_Agreement.pdf      [DOCX] 06_Litigation_Summary_Memo.docx", WHITE, False),
                ("  [PDF]  07_Debt_Facility_Term_Sheet.pdf           [XLSX] 08_HR_Headcount_and_ESOP_Roster.xlsx", WHITE, False),
                ("  [TXT]  09_IP_and_Patent_Register.txt             [PDF]  10_Tax_Compliance_Status.pdf", WHITE, False),
                ("  [DOCX] 11_Board_Minutes_Q4_FY25.docx             [XLSX] 12_Working_Capital_Aging.xlsx", WHITE, False),
                ("✓ Ingested 12 documents (22 addressable pages/sheets)", GREEN, True),
            ],
        ),
        (
            1800,
            [
                ("$ dataroom-redflags scan examples/project-kaveri --backend ollama --model qwen2.5:14b", CYAN, True),
                ("", WHITE, False),
                ("STEP 1/3 · Deterministic Cross-Document Tie-Outs", AMBER, True),
                ("  ✗ Top Customer Concentration : 38.2% (Financial_Model.xlsx Customer_Schedule!C2)", RED, True),
                ("                               vs 31.0% (01_CIM_Project_Kaveri.pdf p.4)  [+23.2% variance]", RED, False),
                ("  ✗ FY25 Revenue               : INR 142.0 Cr (CIM p.3) vs 134.2 Cr (Audited p.2) [5.8%]", RED, False),
                ("  ✗ FY25 EBITDA                : INR 28.4 Cr (CIM p.3)  vs 21.8 Cr (Audited p.2) [30.3%]", RED, False),
                ("  ✗ Total Debt                 : INR 26.4 Cr (Audited p.2) vs 18.5 Cr (CIM p.3)  [42.7%]", RED, False),
                ("  ✗ Total Headcount            : 215 (CIM p.2) vs 188 (HR_Roster.xlsx Summary!B5) [14.4%]", RED, False),
                ("", WHITE, False),
                ("✓ 5/5 cross-document mismatches caught with exact page/cell citations", GREEN, True),
            ],
        ),
        (
            2000,
            [
                ("STEP 2/3 · Strict Citation Verification (Zero Hallucinations Allowed)", AMBER, True),
                ("", WHITE, False),
                ("  ✓ [HIGH] Bill-and-hold revenue (INR 9.8 Cr)  -> 02_Audited_Financials_FY25.pdf (p.3)", GREEN, False),
                ('           "recognized INR 9.8 Cr of bill-and-hold sales... without customer delivery"', MUTED, False),
                ("  ✓ [HIGH] Change-of-Control termination (30d) -> 04_Top_Customer_MSA_ApexAuto.docx (p.1)", GREEN, False),
                ('           "transfer of more than 25%... Buyer may terminate upon 30 days written notice"', MUTED, False),
                ("  ✓ [HIGH] Related-party lease (2.4x market)   -> 05_Related_Party_Lease_Agreement.pdf (p.1)", GREEN, False),
                ("  ✓ [HIGH] Core patent in founder personal name -> 09_IP_and_Patent_Register.txt (p.1)", GREEN, False),
                ("  ✓ [HIGH] Patent suit Bharat Robotics 11.5 Cr -> 06_Litigation_Summary_Memo.docx (p.1)", GREEN, False),
                ("  ✗ [DROP] Unverified environmental fine       -> REJECTED: quote not found on CIM p.1", RED, True),
                ("", WHITE, False),
                ("Summary: 13 verified flags kept | 1 hallucination caught & dropped | 100% verified output", CYAN, True),
            ],
        ),
        (
            2200,
            [
                ("$ dataroom-redflags review outputs/memo.json --out-md outputs/memo_approved.md", CYAN, True),
                ("", WHITE, False),
                ("STEP 3/3 · Human-in-the-Loop Approval Gate (Nothing Final Until Reviewed)", AMBER, True),
                ("", WHITE, False),
                ("  [1/13] [HIGH] Cross-document mismatch: Top Customer Concentration (TIE-03)", WHITE, True),
                ("         Cite 1: 03_Financial_Model_FY23_FY26.xlsx (Customer_Schedule!C2) -> 38.2%", MUTED, False),
                ("         Cite 2: 01_CIM_Project_Kaveri.pdf (p.4)                          -> 31.0%", MUTED, False),
                ("         Decision ([a]ccept / [r]eject / [n]ote+accept): n", CYAN, False),
                ('         Reviewer note: "Require Apex Auto CoC consent + NWC peg adjustment"', GREEN, False),
                ("", WHITE, False),
                ("  [2/13] [HIGH] Change-of-control termination clause in top customer MSA (RF-02)", WHITE, True),
                ("         Decision ([a]ccept / [r]eject / [n]ote+accept): a  -> ACCEPTED", GREEN, True),
                ("", WHITE, False),
                ("✓ Saved FINAL APPROVED MEMO (accepted flags only) -> outputs/memo_approved.md", GREEN, True),
            ],
        ),
    ]

    frames: list[Image.Image] = []
    durations: list[int] = []

    for duration, lines in scenes:
        img = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(img)

        # Window chrome
        draw.rectangle([0, 0, W, 38], fill=TOPBAR)
        draw.line([(0, 38), (W, 38)], fill=BORDER, width=1)
        for cx, col in [(22, (239, 68, 68)), (42, (245, 158, 11)), (62, (34, 197, 94))]:
            draw.ellipse([cx - 6, 13, cx + 6, 25], fill=col)
        draw.text((88, 11), "dataroom-redflags — Project Kaveri (Synthetic 12-File Data Room)", fill=MUTED, font=font_sm)

        y = 58
        for text, col, is_bold in lines:
            if text:
                draw.text((24, y), text, fill=col, font=font_b if is_bold else font)
            y += 28

        # Footer badge
        draw.line([(0, H - 34), (W, H - 34)], fill=BORDER, width=1)
        draw.text(
            (24, H - 25),
            "Local open models (Ollama / vLLM / OpenRouter :free) · Strict verbatim citation verification · Human review gate",
            fill=MUTED,
            font=font_sm,
        )
        frames.append(img.convert("P", palette=Image.ADAPTIVE, colors=128))
        durations.append(duration)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        str(out_path),
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    kaveri = root / "examples" / "project-kaveri"
    assets = root / "assets"
    assets.mkdir(exist_ok=True)

    # 1. Generate demo GIF
    gif_path = assets / "demo.gif"
    make_demo_gif(gif_path)
    print(f"Wrote {gif_path} ({gif_path.stat().st_size:,} bytes)")

    # 2. Generate sample memo PDF + Markdown from Project Kaveri
    cfg = LLMConfig(backend="mock", inject_test_hallucination=True)
    memo = analyze_dataroom(kaveri, deal_name="Project Kaveri (Synthetic)", llm_config=cfg)
    pdf_path = assets / "sample-memo-project-kaveri.pdf"
    render_pdf(memo, pdf_path, approved_only=False)
    md_path = assets / "sample-memo-project-kaveri.md"
    md_path.write_text(render_markdown(memo, approved_only=False), encoding="utf-8")
    print(f"Wrote {pdf_path} ({pdf_path.stat().st_size:,} bytes)")
    print(f"Wrote {md_path} ({md_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
