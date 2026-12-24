"""Page-numbered PDF text extractor."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from dataroom_redflags.models import Document, PageUnit


def read_pdf(path: Path, display_name: str | None = None) -> Document:
    """Extract text from a PDF preserving 1-based page numbers."""
    reader = PdfReader(str(path))
    fname = display_name or path.name
    units: list[PageUnit] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        units.append(
            PageUnit(
                file=fname,
                file_type="pdf",
                location=f"p.{idx}",
                text=text,
                page_number=idx,
            )
        )
    return Document(filename=fname, file_type="pdf", units=units)
