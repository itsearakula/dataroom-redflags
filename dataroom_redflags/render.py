"""Render diligence memos to Markdown and (optionally) PDF."""

from __future__ import annotations

from pathlib import Path

from dataroom_redflags.models import Memo, RedFlag


def render_markdown(memo: Memo, approved_only: bool = False) -> str:
    """Render a Memo as a structured M&A diligence red-flag memo in Markdown."""
    flags: list[RedFlag] = (
        [f for f in memo.flags if f.review_status == "accepted"]
        if approved_only
        else memo.flags
    )

    status_label = "FINAL APPROVED MEMO" if approved_only else "DRAFT — PENDING HUMAN REVIEW"
    lines: list[str] = [
        f"# Due Diligence Red-Flag Memo: {memo.deal_name}",
        "",
        f"**Status:** {status_label}  ",
        f"**Model:** `{memo.model}`  ",
        f"**Generated:** {memo.generated_at}  ",
        f"**Documents Ingested:** {len(memo.documents_ingested)}  ",
        f"**Verified Flags:** {len(memo.flags)} | **Rejected Hallucinations Dropped:** {len(memo.rejected_hallucinations)} | **Citation Accuracy:** {memo.stats.get('citation_accuracy_pct', 0)}%  ",
        "",
        "> **Disclaimer:** Automated diligence triage aid only. Not legal, tax, accounting, or investment advice. Every flag must be reviewed by a qualified deal professional before reliance.",
        "",
        "## 1. Cross-Document Numerical Tie-Outs",
        "",
        "| Metric | Status | Findings |",
        "| --- | --- | --- |",
    ]

    for t in memo.tie_outs:
        badge = "PASS" if t.passed else "**MISMATCH**"
        lines.append(f"| {t.metric} | {badge} | {t.discrepancy} |")

    lines.extend(["", f"## 2. Red Flags ({len(flags)})", ""])

    if not flags:
        lines.append("_No flags included in this view._")
    else:
        for idx, flag in enumerate(flags, start=1):
            sev = flag.severity.upper()
            review_badge = f" [{flag.review_status.upper()}]" if approved_only or flag.review_status != "pending" else ""
            lines.append(f"### {idx}. [{sev}] {flag.title} (`{flag.id}`){review_badge}")
            lines.append("")
            lines.append(f"- **Category:** `{flag.category}` | **Source:** `{flag.source}`")
            lines.append(f"- **Finding:** {flag.summary}")
            lines.append(f"- **Deal Impact:** {flag.impact}")
            if flag.reviewer_note:
                lines.append(f"- **Reviewer Note:** {flag.reviewer_note}")
            lines.append("- **Verified Citations:**")
            for c in flag.citations:
                lines.append(f'  - `{c.file}` ({c.location}): *"{c.quote}"*')
            lines.append("")

    if not approved_only and memo.rejected_hallucinations:
        lines.extend(
            [
                "## 3. Dropped Unverified / Hallucinated Flags (Excluded from Final Memo)",
                "",
                "The citation verifier rejected the following model-proposed flags because their quotes could not be verified on the cited page/sheet:",
                "",
            ]
        )
        for rf in memo.rejected_hallucinations:
            reasons = "; ".join(c.verification_note for c in rf.citations) or "No citations provided"
            lines.append(f"- **{rf.title}** — dropped: {reasons}")
        lines.append("")

    lines.extend(
        [
            "## 4. Data Room Index",
            "",
            *[f"- `{doc}`" for doc in memo.documents_ingested],
            "",
        ]
    )
    return "\n".join(lines)


def render_pdf(memo: Memo, output_path: str | Path, approved_only: bool = False) -> Path:
    """Render a clean PDF version of the memo using ReportLab (optional dependency)."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import LETTER
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise RuntimeError(
            "PDF export requires reportlab. Install with: pip install 'dataroom-redflags[pdf]'"
        ) from exc

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MemoTitle", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#111827"), spaceAfter=6
    )
    h2_style = ParagraphStyle(
        "MemoH2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#1E3A8A"), spaceBefore=12, spaceAfter=6
    )
    body = ParagraphStyle("MemoBody", parent=styles["BodyText"], fontSize=9.5, leading=13)
    quote_style = ParagraphStyle(
        "MemoQuote",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=11.5,
        leftIndent=14,
        textColor=colors.HexColor("#374151"),
    )

    def _esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    story = [
        Paragraph(f"Due Diligence Red-Flag Memo: {_esc(memo.deal_name)}", title_style),
        Paragraph(
            f"<b>Status:</b> {'FINAL APPROVED' if approved_only else 'DRAFT — PENDING HUMAN REVIEW'} &nbsp;|&nbsp; "
            f"<b>Model:</b> {_esc(memo.model)} &nbsp;|&nbsp; "
            f"<b>Citation Accuracy:</b> {memo.stats.get('citation_accuracy_pct', 0)}% &nbsp;|&nbsp; "
            f"<b>Docs:</b> {len(memo.documents_ingested)}",
            body,
        ),
        Spacer(1, 0.12 * inch),
    ]

    story.append(Paragraph("1. Cross-Document Tie-Outs", h2_style))
    table_data = [["Metric", "Status", "Findings"]]
    for t in memo.tie_outs:
        table_data.append(
            [
                Paragraph(_esc(t.metric), body),
                Paragraph("PASS" if t.passed else "<b>MISMATCH</b>", body),
                Paragraph(_esc(t.discrepancy), body),
            ]
        )
    tbl = Table(table_data, colWidths=[1.5 * inch, 0.9 * inch, 4.3 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 0.12 * inch))

    flags = [f for f in memo.flags if f.review_status == "accepted"] if approved_only else memo.flags
    story.append(Paragraph(f"2. Verified Red Flags ({len(flags)})", h2_style))
    for idx, f in enumerate(flags, start=1):
        story.append(
            Paragraph(
                f"<b>{idx}. [{_esc(f.severity.upper())}] {_esc(f.title)}</b> ({_esc(f.id)} · {_esc(f.category)})",
                body,
            )
        )
        story.append(Paragraph(f"<b>Finding:</b> {_esc(f.summary)}", body))
        story.append(Paragraph(f"<b>Impact:</b> {_esc(f.impact)}", body))
        for c in f.citations:
            story.append(
                Paragraph(
                    f'<b>Source:</b> {_esc(c.file)} ({_esc(c.location)}) — <i>"{_esc(c.quote)}"</i>',
                    quote_style,
                )
            )
        story.append(Spacer(1, 0.08 * inch))

    doc = SimpleDocTemplate(str(out), pagesize=LETTER, leftMargin=0.75 * inch, rightMargin=0.75 * inch)
    doc.build(story)
    return out
