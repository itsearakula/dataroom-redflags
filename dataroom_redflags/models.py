"""Core data structures for data-room ingestion, citations, red flags, and memos."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class PageUnit:
    """One addressable unit of text inside a data-room document."""

    file: str
    file_type: str  # pdf | docx | xlsx | txt
    location: str   # e.g. "p.4", "Customer_Schedule", "p.1"
    text: str
    page_number: int | None = None
    sheet_name: str | None = None
    cells: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Document:
    """An ingested data-room file composed of addressable page/sheet units."""

    filename: str
    file_type: str
    units: list[PageUnit] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "\n\n".join(u.text for u in self.units)

    def to_dict(self) -> dict[str, Any]:
        return {
            "filename": self.filename,
            "file_type": self.file_type,
            "units": [u.to_dict() for u in self.units],
        }


@dataclass
class Citation:
    """A source citation linking a red flag to a specific file, location, and verbatim quote."""

    file: str
    location: str
    quote: str
    verified: bool = False
    match_score: float = 0.0
    verification_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Citation:
        return cls(
            file=str(data.get("file", "")),
            location=str(data.get("location", "")),
            quote=str(data.get("quote", "")),
            verified=bool(data.get("verified", False)),
            match_score=float(data.get("match_score", 0.0)),
            verification_note=str(data.get("verification_note", "")),
        )


@dataclass
class RedFlag:
    """A single diligence red flag with verified citations and human review state."""

    id: str
    title: str
    category: str
    severity: str  # high | medium | low
    summary: str
    impact: str
    citations: list[Citation] = field(default_factory=list)
    source: str = "agent"  # agent | tie_out
    verified: bool = False
    review_status: str = "pending"  # pending | accepted | rejected
    reviewer_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "severity": self.severity,
            "summary": self.summary,
            "impact": self.impact,
            "citations": [c.to_dict() for c in self.citations],
            "source": self.source,
            "verified": self.verified,
            "review_status": self.review_status,
            "reviewer_note": self.reviewer_note,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RedFlag:
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            category=str(data.get("category", "other")),
            severity=str(data.get("severity", "medium")).lower(),
            summary=str(data.get("summary", "")),
            impact=str(data.get("impact", "")),
            citations=[Citation.from_dict(c) for c in data.get("citations", [])],
            source=str(data.get("source", "agent")),
            verified=bool(data.get("verified", False)),
            review_status=str(data.get("review_status", "pending")),
            reviewer_note=str(data.get("reviewer_note", "")),
        )


@dataclass
class TieOutCheck:
    """Result of a deterministic cross-document numerical tie-out."""

    metric: str
    sources: list[dict[str, Any]]
    discrepancy: str
    passed: bool
    flag_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TieOutCheck:
        return cls(
            metric=str(data.get("metric", "")),
            sources=list(data.get("sources", [])),
            discrepancy=str(data.get("discrepancy", "")),
            passed=bool(data.get("passed", True)),
            flag_id=data.get("flag_id"),
        )


@dataclass
class Memo:
    """A full diligence red-flag memo produced from a data room."""

    deal_name: str
    data_room_path: str
    model: str
    generated_at: str
    documents_ingested: list[str]
    flags: list[RedFlag] = field(default_factory=list)
    rejected_hallucinations: list[RedFlag] = field(default_factory=list)
    tie_outs: list[TieOutCheck] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "deal_name": self.deal_name,
            "data_room_path": self.data_room_path,
            "model": self.model,
            "generated_at": self.generated_at,
            "documents_ingested": self.documents_ingested,
            "flags": [f.to_dict() for f in self.flags],
            "rejected_hallucinations": [f.to_dict() for f in self.rejected_hallucinations],
            "tie_outs": [t.to_dict() for t in self.tie_outs],
            "stats": self.stats,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Memo:
        return cls(
            deal_name=str(data.get("deal_name", "")),
            data_room_path=str(data.get("data_room_path", "")),
            model=str(data.get("model", "")),
            generated_at=str(data.get("generated_at", "")),
            documents_ingested=list(data.get("documents_ingested", [])),
            flags=[RedFlag.from_dict(f) for f in data.get("flags", [])],
            rejected_hallucinations=[
                RedFlag.from_dict(f) for f in data.get("rejected_hallucinations", [])
            ],
            tie_outs=[TieOutCheck.from_dict(t) for t in data.get("tie_outs", [])],
            stats=dict(data.get("stats", {})),
        )
