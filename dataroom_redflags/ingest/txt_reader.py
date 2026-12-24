"""Plain-text and Markdown extractor with page-like line chunks."""

from __future__ import annotations

from pathlib import Path

from dataroom_redflags.models import Document, PageUnit

LINES_PER_PAGE = 50


def read_txt(path: Path, display_name: str | None = None) -> Document:
    """Read a TXT/MD file into 1-based page chunks."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    fname = display_name or path.name
    lines = raw.splitlines()
    if not lines:
        return Document(
            filename=fname,
            file_type="txt",
            units=[PageUnit(file=fname, file_type="txt", location="p.1", text="", page_number=1)],
        )

    units: list[PageUnit] = []
    for page_idx, start in enumerate(range(0, len(lines), LINES_PER_PAGE), start=1):
        chunk = "\n".join(lines[start : start + LINES_PER_PAGE]).strip()
        units.append(
            PageUnit(
                file=fname,
                file_type="txt",
                location=f"p.{page_idx}",
                text=chunk,
                page_number=page_idx,
            )
        )
    return Document(filename=fname, file_type="txt", units=units)
