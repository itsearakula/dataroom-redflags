"""Sheet- and cell-aware XLSX extractor."""

from __future__ import annotations

from pathlib import Path

import openpyxl

from dataroom_redflags.models import Document, PageUnit


def _format_cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        if abs(value - round(value)) < 1e-9:
            return str(int(round(value)))
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value).strip()


def read_xlsx(path: Path, display_name: str | None = None) -> Document:
    """Extract sheets from an XLSX workbook with cell coordinates preserved."""
    wb = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    fname = display_name or path.name
    units: list[PageUnit] = []

    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            lines: list[str] = []
            cells: dict[str, str] = {}
            for row in ws.iter_rows():
                row_parts: list[str] = []
                for cell in row:
                    val = _format_cell(cell.value)
                    if val:
                        coord = cell.coordinate
                        cells[coord] = val
                        row_parts.append(f"{coord}: {val}")
                if row_parts:
                    lines.append(" | ".join(row_parts))

            units.append(
                PageUnit(
                    file=fname,
                    file_type="xlsx",
                    location=sheet_name,
                    text="\n".join(lines),
                    sheet_name=sheet_name,
                    cells=cells,
                )
            )
    finally:
        wb.close()

    return Document(filename=fname, file_type="xlsx", units=units)
