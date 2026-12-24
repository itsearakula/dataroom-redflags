"""Section/page-aware DOCX extractor (paragraphs + tables)."""

from __future__ import annotations

from pathlib import Path

from docx import Document as DocxDocument

from dataroom_redflags.models import Document, PageUnit

PARAGRAPHS_PER_PAGE = 18


def read_docx(path: Path, display_name: str | None = None) -> Document:
    """Extract paragraphs and tables from a DOCX file into logical pages."""
    doc = DocxDocument(str(path))
    fname = display_name or path.name

    blocks: list[str] = []
    for para in doc.paragraphs:
        t = para.text.strip()
        if t:
            blocks.append(t)

    for table in doc.tables:
        rows_txt = []
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(cells):
                rows_txt.append(" | ".join(cells))
        if rows_txt:
            blocks.append("\n".join(rows_txt))

    if not blocks:
        return Document(
            filename=fname,
            file_type="docx",
            units=[PageUnit(file=fname, file_type="docx", location="p.1", text="", page_number=1)],
        )

    units: list[PageUnit] = []
    for page_idx, start in enumerate(range(0, len(blocks), PARAGRAPHS_PER_PAGE), start=1):
        chunk = "\n".join(blocks[start : start + PARAGRAPHS_PER_PAGE])
        units.append(
            PageUnit(
                file=fname,
                file_type="docx",
                location=f"p.{page_idx}",
                text=chunk,
                page_number=page_idx,
            )
        )
    return Document(filename=fname, file_type="docx", units=units)
