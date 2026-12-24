"""Deterministic cross-document tie-outs for revenue, EBITDA, customer concentration, debt, and headcount."""

from __future__ import annotations

import re
from dataclasses import dataclass

from dataroom_redflags.models import Citation, Document, PageUnit, RedFlag, TieOutCheck


@dataclass
class MetricObservation:
    metric: str
    value: float
    unit: str
    file: str
    location: str
    quote: str


_METRIC_SPECS: list[tuple[str, str, str, list[re.Pattern[str]], float, str]] = [
    (
        "fy25_revenue",
        "FY25 Revenue",
        "INR Cr",
        [
            re.compile(
                r"(?:FY25|FY2025)[^\n.;]{0,40}?(?:Revenue(?:\s+from\s+Operations)?|Total\s+Revenue)[^\n.;]{0,25}?(?:₹|INR|Rs\.?)\s*([0-9]+(?:\.[0-9]+)?)\s*(?:Cr|Crore)",
                re.IGNORECASE,
            ),
            re.compile(
                r"(?:Total\s+Revenue|Revenue\s+from\s+Operations)[^\n.;]{0,30}?(?:FY25|FY2025)[^\n.;]{0,25}?(?:₹|INR|Rs\.?)\s*([0-9]+(?:\.[0-9]+)?)\s*(?:Cr|Crore)",
                re.IGNORECASE,
            ),
        ],
        0.02,
        "high",
    ),
    (
        "fy25_ebitda",
        "FY25 EBITDA",
        "INR Cr",
        [
            re.compile(
                r"(?:FY25|FY2025)[^\n.;]{0,35}?(?:Adjusted\s+|Reported\s+|GAAP\s+)?EBITDA[^\n.;]{0,25}?(?:₹|INR|Rs\.?)\s*([0-9]+(?:\.[0-9]+)?)\s*(?:Cr|Crore)",
                re.IGNORECASE,
            ),
            re.compile(
                r"(?:Adjusted\s+|Reported\s+|GAAP\s+)?EBITDA[^\n.;]{0,25}?(?:FY25|FY2025)[^\n.;]{0,25}?(?:₹|INR|Rs\.?)\s*([0-9]+(?:\.[0-9]+)?)\s*(?:Cr|Crore)",
                re.IGNORECASE,
            ),
        ],
        0.05,
        "high",
    ),
    (
        "top_customer_concentration",
        "Top Customer Concentration",
        "%",
        [
            re.compile(
                r"(?:top\s+customer|largest\s+customer|Apex\s+Auto\s+Systems)[^\n.;]{0,65}?([0-9]+(?:\.[0-9]+)?)\s*%",
                re.IGNORECASE,
            ),
        ],
        0.03,
        "high",
    ),
    (
        "total_debt",
        "Total Debt",
        "INR Cr",
        [
            re.compile(
                r"(?:Total\s+(?:Debt|Borrowings))[^\n.;]{0,35}?(?:₹|INR|Rs\.?)\s*([0-9]+(?:\.[0-9]+)?)\s*(?:Cr|Crore)",
                re.IGNORECASE,
            ),
        ],
        0.05,
        "high",
    ),
    (
        "headcount",
        "Total Headcount",
        "employees",
        [
            re.compile(
                r"(?:Total\s+Headcount|Full[- ]Time\s+Employees|Active\s+Headcount)[^\n.;]{0,25}?([0-9]{2,5})(?:\s+(?:employees|FTEs|staff|full-time))?",
                re.IGNORECASE,
            ),
        ],
        0.05,
        "medium",
    ),
]


def _extract_xlsx_metric(doc: Document, unit: PageUnit, metric_key: str) -> MetricObservation | None:
    """Extract structured metric observations directly from XLSX rows with cell refs."""
    label_keywords: dict[str, tuple[list[str], str]] = {
        "fy25_revenue": (["total revenue", "revenue from operations"], "INR Cr"),
        "fy25_ebitda": (["ebitda", "adjusted ebitda"], "INR Cr"),
        "top_customer_concentration": (["apex auto systems", "top customer"], "%"),
        "total_debt": (["total debt", "total borrowings"], "INR Cr"),
        "headcount": (["total active headcount", "total headcount"], "employees"),
    }
    keywords, unit_label = label_keywords[metric_key]
    lines = unit.text.splitlines()
    for line in lines:
        low = line.lower()
        if not any(kw in low for kw in keywords):
            continue
        # Parse "A4: Total Revenue (INR Cr) | B4: 112.4 | C4: 124.8 | D4: 134.2"
        parts = [p.strip() for p in line.split("|")]
        if metric_key == "top_customer_concentration":
            for part in parts[1:]:
                m = re.search(r"([A-Z]+[0-9]+):\s*([0-9]+(?:\.[0-9]+)?)\s*%", part)
                if m:
                    return MetricObservation(
                        metric=metric_key,
                        value=float(m.group(2)),
                        unit=unit_label,
                        file=doc.filename,
                        location=f"{unit.location}!{m.group(1)}",
                        quote=line.strip(),
                    )
        else:
            # Prefer FY25 column if header exists, else last numeric cell on row
            numeric_cells: list[tuple[str, float]] = []
            for part in parts[1:]:
                m = re.search(r"([A-Z]+[0-9]+):\s*(?:₹|INR)?\s*([0-9]+(?:\.[0-9]+)?)", part)
                if m:
                    numeric_cells.append((m.group(1), float(m.group(2))))
            if numeric_cells:
                # For P&L with FY23/FY24/FY25/FY26E, pick FY25 column if present in header
                chosen_cell, chosen_val = numeric_cells[-1]
                if lines:
                    header_parts = [p.strip() for p in lines[0].split("|")]
                    fy25_col = None
                    for hp in header_parts:
                        hm = re.match(r"([A-Z]+)[0-9]+:\s*(.*)", hp)
                        if hm and "fy25" in hm.group(2).lower():
                            fy25_col = hm.group(1)
                            break
                    if fy25_col:
                        for cell_ref, val in numeric_cells:
                            if re.match(rf"^{fy25_col}[0-9]+$", cell_ref):
                                chosen_cell, chosen_val = cell_ref, val
                                break
                return MetricObservation(
                    metric=metric_key,
                    value=chosen_val,
                    unit=unit_label,
                    file=doc.filename,
                    location=f"{unit.location}!{chosen_cell}",
                    quote=line.strip(),
                )
    return None


def _extract_observations(
    documents: list[Document],
    metric_key: str,
    unit_label: str,
    patterns: list[re.Pattern[str]],
) -> list[MetricObservation]:
    obs: list[MetricObservation] = []
    seen_files: set[str] = set()

    for doc in documents:
        if doc.filename in seen_files:
            continue
        found_for_doc: MetricObservation | None = None
        for unit in doc.units:
            if doc.file_type == "xlsx":
                found_for_doc = _extract_xlsx_metric(doc, unit, metric_key)
                if found_for_doc:
                    break
            else:
                for pat in patterns:
                    m = pat.search(unit.text)
                    if m:
                        try:
                            val = float(m.group(1))
                        except ValueError:
                            continue
                        # Extract the exact sentence/line containing the match
                        line_start = unit.text.rfind("\n", 0, m.start()) + 1
                        line_end = unit.text.find("\n", m.end())
                        if line_end == -1:
                            line_end = len(unit.text)
                        quote = unit.text[line_start:line_end].strip()
                        if len(quote) > 220:
                            quote = m.group(0).strip()
                        found_for_doc = MetricObservation(
                            metric=metric_key,
                            value=val,
                            unit=unit_label,
                            file=doc.filename,
                            location=unit.location,
                            quote=quote,
                        )
                        break
            if found_for_doc:
                break
        if found_for_doc:
            obs.append(found_for_doc)
            seen_files.add(doc.filename)
    return obs


def run_tie_outs(documents: list[Document]) -> tuple[list[TieOutCheck], list[RedFlag]]:
    """Run deterministic cross-document numerical tie-outs and return checks + RedFlags."""
    checks: list[TieOutCheck] = []
    flags: list[RedFlag] = []

    for idx, (metric_key, label, unit_label, patterns, tol, severity) in enumerate(
        _METRIC_SPECS, start=1
    ):
        obs = _extract_observations(documents, metric_key, unit_label, patterns)
        if len(obs) < 2:
            checks.append(
                TieOutCheck(
                    metric=label,
                    sources=[
                        {"file": o.file, "location": o.location, "value": o.value, "unit": o.unit}
                        for o in obs
                    ],
                    discrepancy="Only 1 source found; cross-check skipped" if obs else "Not found",
                    passed=True,
                )
            )
            continue

        vals = [o.value for o in obs]
        lo, hi = min(vals), max(vals)
        rel_diff = (hi - lo) / max(abs(lo), 1e-9)

        if rel_diff > tol:
            lo_obs = min(obs, key=lambda o: o.value)
            hi_obs = max(obs, key=lambda o: o.value)
            flag_id = f"TIE-{idx:02d}"
            disc = (
                f"{hi_obs.value:g} {unit_label} ({hi_obs.file} {hi_obs.location}) "
                f"vs {lo_obs.value:g} {unit_label} ({lo_obs.file} {lo_obs.location}) "
                f"— {rel_diff * 100:.1f}% variance"
            )
            checks.append(
                TieOutCheck(
                    metric=label,
                    sources=[
                        {"file": o.file, "location": o.location, "value": o.value, "unit": o.unit}
                        for o in obs
                    ],
                    discrepancy=disc,
                    passed=False,
                    flag_id=flag_id,
                )
            )
            flags.append(
                RedFlag(
                    id=flag_id,
                    title=f"Cross-document mismatch: {label}",
                    category="tie_out_mismatch",
                    severity=severity,
                    summary=f"{label} does not tie across data-room documents: {disc}.",
                    impact=(
                        f"Material discrepancy of {hi_obs.value - lo_obs.value:g} {unit_label} "
                        f"({rel_diff * 100:.1f}%) directly affects valuation, quality of earnings, "
                        "or underwriting assumptions."
                    ),
                    citations=[
                        Citation(
                            file=hi_obs.file,
                            location=hi_obs.location,
                            quote=hi_obs.quote,
                        ),
                        Citation(
                            file=lo_obs.file,
                            location=lo_obs.location,
                            quote=lo_obs.quote,
                        ),
                    ],
                    source="tie_out",
                )
            )
        else:
            checks.append(
                TieOutCheck(
                    metric=label,
                    sources=[
                        {"file": o.file, "location": o.location, "value": o.value, "unit": o.unit}
                        for o in obs
                    ],
                    discrepancy=f"Tied within {rel_diff * 100:.1f}%",
                    passed=True,
                )
            )

    return checks, flags
