"""Strict citation verifier: rejects hallucinated quotes or wrong page/sheet references."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from dataroom_redflags.models import Citation, Document, PageUnit, RedFlag

_WS_RE = re.compile(r"\s+")
_PUNCT_MAP = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
    }
)
_PAGE_RE = re.compile(r"(?:p\.?|page\s*)(\d+)", re.IGNORECASE)


def normalize_text(text: str) -> str:
    """Normalize whitespace and typographic punctuation without changing words/numbers."""
    cleaned = text.translate(_PUNCT_MAP)
    cleaned = _WS_RE.sub(" ", cleaned).strip().lower()
    return cleaned


def _resolve_document(file_ref: str, documents: list[Document]) -> Document | None:
    target = file_ref.strip().replace("\\", "/")
    target_lower = target.lower()
    for doc in documents:
        if doc.filename.lower() == target_lower:
            return doc
    target_base = target_lower.split("/")[-1]
    for doc in documents:
        if doc.filename.lower().split("/")[-1] == target_base:
            return doc
    return None


def _parse_xlsx_location(location: str) -> tuple[str | None, str | None]:
    """Parse 'SheetName!C12' or 'SheetName' into (sheet_name, cell_ref)."""
    loc = location.strip()
    if "!" in loc:
        sheet, cell = loc.split("!", 1)
        return sheet.strip().strip("'\""), cell.strip().upper()
    return loc.strip().strip("'\""), None


def _resolve_unit(doc: Document, location: str) -> tuple[PageUnit | None, str | None]:
    """Return (PageUnit, optional cell_ref) matching the citation's location string."""
    loc = location.strip()
    if doc.file_type == "xlsx":
        sheet_name, cell_ref = _parse_xlsx_location(loc)
        if sheet_name:
            for unit in doc.units:
                if (unit.sheet_name or unit.location).lower() == sheet_name.lower():
                    return unit, cell_ref
        return None, cell_ref

    m = _PAGE_RE.search(loc)
    page_num: int | None = int(m.group(1)) if m else None
    if page_num is None and loc.isdigit():
        page_num = int(loc)

    if page_num is not None:
        for unit in doc.units:
            if unit.page_number == page_num:
                return unit, None
        return None, None

    for unit in doc.units:
        if unit.location.lower() == loc.lower():
            return unit, None
    return None, None


def _quote_matches(quote: str, source_text: str) -> tuple[bool, float]:
    """Check whether normalized quote exists verbatim (or near-verbatim) in source_text."""
    norm_q = normalize_text(quote)
    if len(norm_q) < 4:
        return False, 0.0
    norm_s = normalize_text(source_text)
    if not norm_s:
        return False, 0.0

    # 1. Exact substring match after whitespace/punctuation normalization
    if norm_q in norm_s:
        return True, 1.0

    # 2. Alphanumeric + currency/percent token-exact match (handles PDF line-wrap hyphens / table pipes)
    alnum_q = re.sub(r"[^a-z0-9₹$€£.%]+", " ", norm_q).strip()
    alnum_s = re.sub(r"[^a-z0-9₹$€£.%]+", " ", norm_s).strip()
    if len(alnum_q) >= 6 and alnum_q in alnum_s:
        return True, 0.98

    # 3. High-threshold sliding-window sequence match (>= 0.92) for minor PDF spacing artifacts
    q_tokens = alnum_q.split()
    s_tokens = alnum_s.split()
    if len(q_tokens) >= 5 and len(s_tokens) >= len(q_tokens):
        win = len(q_tokens)
        best = 0.0
        for i in range(0, len(s_tokens) - win + 1):
            window_str = " ".join(s_tokens[i : i + win])
            ratio = SequenceMatcher(None, alnum_q, window_str).ratio()
            if ratio > best:
                best = ratio
            if best >= 0.94:
                return True, round(best, 3)
        if best >= 0.92:
            return True, round(best, 3)
        return False, round(best, 3)

    return False, 0.0


def verify_citation(citation: Citation, documents: list[Document]) -> Citation:
    """Verify a single Citation against the ingested documents (mutates & returns it)."""
    if not citation.quote or len(citation.quote.strip()) < 4:
        citation.verified = False
        citation.match_score = 0.0
        citation.verification_note = "Empty or too-short quote"
        return citation

    doc = _resolve_document(citation.file, documents)
    if doc is None:
        citation.verified = False
        citation.match_score = 0.0
        citation.verification_note = f"File not found in data room: {citation.file}"
        return citation

    # Canonicalize file name
    citation.file = doc.filename

    unit, cell_ref = _resolve_unit(doc, citation.location)
    if unit is None:
        citation.verified = False
        citation.match_score = 0.0
        citation.verification_note = f"Location '{citation.location}' not found in {doc.filename}"
        return citation

    # If an XLSX cell reference was cited, verify against the cell or its row first
    if doc.file_type == "xlsx" and cell_ref:
        # Handle single cell like B12 or range like A12:D12
        first_cell = cell_ref.split(":")[0]
        row_digits = re.sub(r"[^0-9]", "", first_cell)
        if first_cell in unit.cells:
            cell_val = unit.cells[first_cell]
            ok_cell, score_cell = _quote_matches(citation.quote, cell_val)
            if ok_cell:
                citation.verified = True
                citation.match_score = score_cell
                citation.verification_note = f"Verified in {unit.location}!{first_cell}"
                return citation
        if row_digits:
            row_text = " ".join(
                f"{k}: {v}"
                for k, v in unit.cells.items()
                if re.sub(r"[^0-9]", "", k) == row_digits
            )
            ok_row, score_row = _quote_matches(citation.quote, row_text)
            if ok_row:
                citation.verified = True
                citation.match_score = score_row
                citation.verification_note = f"Verified in {unit.location} row {row_digits}"
                return citation

    matched, score = _quote_matches(citation.quote, unit.text)
    if matched:
        citation.verified = True
        citation.match_score = score
        citation.verification_note = f"Verified verbatim in {doc.filename} ({unit.location})"
        return citation

    # Check if quote exists on another page/sheet to give an explicit wrong-page diagnosis
    for other in doc.units:
        if other.location == unit.location:
            continue
        other_ok, _ = _quote_matches(citation.quote, other.text)
        if other_ok:
            citation.verified = False
            citation.match_score = score
            citation.verification_note = (
                f"Wrong location: quote not on {citation.location} "
                f"(found on {other.location} instead)"
            )
            return citation

    citation.verified = False
    citation.match_score = score
    citation.verification_note = (
        f"Quote not found in {doc.filename} ({citation.location}); best match={score:.2f}"
    )
    return citation


def verify_flags(
    flags: list[RedFlag], documents: list[Document]
) -> tuple[list[RedFlag], list[RedFlag], dict[str, float | int]]:
    """Verify every citation on every flag; separate verified flags from dropped hallucinations.

    Returns (verified_flags, rejected_flags, stats).
    """
    verified_flags: list[RedFlag] = []
    rejected_flags: list[RedFlag] = []
    total_citations = 0
    verified_citations = 0

    for flag in flags:
        if not flag.citations:
            flag.verified = False
            rejected_flags.append(flag)
            continue

        all_ok = True
        for cit in flag.citations:
            total_citations += 1
            verify_citation(cit, documents)
            if cit.verified:
                verified_citations += 1
            else:
                all_ok = False

        flag.verified = all_ok
        if all_ok:
            verified_flags.append(flag)
        else:
            rejected_flags.append(flag)

    citation_accuracy = (
        round((verified_citations / total_citations) * 100.0, 1)
        if total_citations > 0
        else 0.0
    )
    stats: dict[str, float | int] = {
        "total_flags_proposed": len(flags),
        "verified_flags": len(verified_flags),
        "rejected_hallucinations": len(rejected_flags),
        "total_citations": total_citations,
        "verified_citations": verified_citations,
        "citation_accuracy_pct": citation_accuracy,
    }
    return verified_flags, rejected_flags, stats
