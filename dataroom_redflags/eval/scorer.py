"""Evaluate red-flag recall and citation accuracy against a synthetic data room answer key."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from dataroom_redflags.models import Memo


@dataclass
class EvalResult:
    model: str
    deal_name: str
    planted_total: int
    planted_found: int
    recall_pct: float
    verified_flags: int
    rejected_hallucinations: int
    total_citations: int
    verified_citations: int
    citation_accuracy_pct: float
    matched_ids: list[str]
    missed_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_memo(memo: Memo, answer_key_path: str | Path) -> EvalResult:
    """Score a verified Memo against an answer_key.json of planted red flags."""
    key_data = json.loads(Path(answer_key_path).read_text(encoding="utf-8"))
    planted = key_data.get("planted_flags", [])

    matched_ids: list[str] = []
    missed_ids: list[str] = []

    for item in planted:
        pid = str(item["id"])
        expected_cat = str(item.get("category", "")).lower()
        keywords = [k.lower() for k in item.get("match_keywords", [])]
        expected_files = [f.lower() for f in item.get("expected_files", [])]

        hit = False
        for flag in memo.flags:
            haystack = f"{flag.title} {flag.summary} {flag.impact} " + " ".join(
                f"{c.file} {c.quote}" for c in flag.citations
            )
            haystack_low = haystack.lower()
            cited_files = {c.file.lower() for c in flag.citations}

            kw_hits = sum(1 for kw in keywords if kw in haystack_low)
            file_hit = not expected_files or any(ef in cited_files for ef in expected_files)
            cat_hit = bool(expected_cat and flag.category.lower() == expected_cat)

            if (kw_hits >= 1 and file_hit) or (kw_hits >= 2) or (cat_hit and kw_hits >= 1):
                hit = True
                break

        if hit:
            matched_ids.append(pid)
        else:
            missed_ids.append(pid)

    total = len(planted)
    found = len(matched_ids)
    recall = round((found / total) * 100.0, 1) if total else 0.0

    return EvalResult(
        model=memo.model,
        deal_name=memo.deal_name,
        planted_total=total,
        planted_found=found,
        recall_pct=recall,
        verified_flags=len(memo.flags),
        rejected_hallucinations=len(memo.rejected_hallucinations),
        total_citations=int(memo.stats.get("total_citations", 0)),
        verified_citations=int(memo.stats.get("verified_citations", 0)),
        citation_accuracy_pct=float(memo.stats.get("citation_accuracy_pct", 0.0)),
        matched_ids=matched_ids,
        missed_ids=missed_ids,
    )


def render_eval_table(results: list[EvalResult]) -> str:
    """Format one or more EvalResult rows as a Markdown benchmark table."""
    lines = [
        "| Model | Planted Flags Found | Recall | Verified Citations | Citation Accuracy | Hallucinations Dropped |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in results:
        lines.append(
            f"| `{r.model}` | {r.planted_found}/{r.planted_total} | {r.recall_pct:.1f}% | "
            f"{r.verified_citations}/{r.total_citations} | {r.citation_accuracy_pct:.1f}% | "
            f"{r.rejected_hallucinations} |"
        )
    return "\n".join(lines)
