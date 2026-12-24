"""Unified data-room folder ingestion."""

from __future__ import annotations

from pathlib import Path

from dataroom_redflags.ingest.docx_reader import read_docx
from dataroom_redflags.ingest.pdf_reader import read_pdf
from dataroom_redflags.ingest.txt_reader import read_txt
from dataroom_redflags.ingest.xlsx_reader import read_xlsx
from dataroom_redflags.models import Document

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".txt", ".md"}
IGNORED_FILENAMES = {"answer_key.json", "readme.md", ".ds_store"}


def ingest_file(path: Path, root: Path | None = None) -> Document:
    """Ingest a single supported data-room file."""
    ext = path.suffix.lower()
    display = str(path.relative_to(root)) if root else path.name
    if ext == ".pdf":
        return read_pdf(path, display_name=display)
    if ext == ".docx":
        return read_docx(path, display_name=display)
    if ext == ".xlsx":
        return read_xlsx(path, display_name=display)
    if ext in {".txt", ".md"}:
        return read_txt(path, display_name=display)
    raise ValueError(f"Unsupported file extension: {ext} ({path})")


def ingest_dataroom(folder: str | Path) -> list[Document]:
    """Recursively ingest all supported files in a data-room directory."""
    root = Path(folder)
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Data room directory not found: {root}")

    docs: list[Document] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.name.startswith(".") or path.name.startswith("~$"):
            continue
        if path.name.lower() in IGNORED_FILENAMES:
            continue
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        docs.append(ingest_file(path, root=root))
    return docs
