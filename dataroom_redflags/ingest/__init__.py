"""Document ingestion for PDF, DOCX, XLSX, and TXT data-room files."""

from dataroom_redflags.ingest.loader import ingest_dataroom, ingest_file

__all__ = ["ingest_dataroom", "ingest_file"]
