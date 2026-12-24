"""End-to-end diligence pipeline: ingest -> tie-outs -> LLM extraction -> citation verification."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from dataroom_redflags.agent.llm import LLMClient, LLMConfig
from dataroom_redflags.agent.prompts import SYSTEM_PROMPT, build_document_prompt
from dataroom_redflags.checks.tie_outs import run_tie_outs
from dataroom_redflags.ingest.loader import ingest_dataroom
from dataroom_redflags.models import Citation, Document, Memo, RedFlag
from dataroom_redflags.verify.citations import verify_flags


def _batch_documents(documents: list[Document], max_chars: int = 18000) -> list[list[Document]]:
    """Group documents into context-friendly batches."""
    batches: list[list[Document]] = []
    current: list[Document] = []
    size = 0
    for doc in documents:
        doc_len = sum(min(len(u.text), 3500) for u in doc.units) + 200
        if current and size + doc_len > max_chars:
            batches.append(current)
            current = [doc]
            size = doc_len
        else:
            current.append(doc)
            size += doc_len
    if current:
        batches.append(current)
    return batches


def _deduplicate_flags(flags: list[RedFlag]) -> list[RedFlag]:
    seen: set[tuple[str, str]] = set()
    unique: list[RedFlag] = []
    for f in flags:
        key = (f.category.lower(), f.title.lower().strip())
        if key in seen:
            continue
        seen.add(key)
        unique.append(f)
    return unique


def analyze_dataroom(
    data_room_path: str | Path,
    deal_name: str | None = None,
    llm_config: LLMConfig | None = None,
    skip_llm: bool = False,
) -> Memo:
    """Ingest a data room, run tie-outs + LLM red-flag extraction, and verify every citation."""
    root = Path(data_room_path)
    documents = ingest_dataroom(root)
    if not documents:
        raise ValueError(f"No supported documents found in {root}")

    config = llm_config or LLMConfig(backend="ollama")
    tie_checks, tie_flags = run_tie_outs(documents)

    proposed_flags: list[RedFlag] = list(tie_flags)
    client = LLMClient(config)

    if not skip_llm:
        batches = [documents] if config.backend == "mock" else _batch_documents(documents)
        raw_flags: list[dict] = []
        for batch in batches:
            prompt = build_document_prompt(batch)
            raw_flags.extend(client.extract_flags(SYSTEM_PROMPT, prompt, batch))

        for idx, item in enumerate(raw_flags, start=1):
            cits = [
                Citation(
                    file=str(c.get("file", "")),
                    location=str(c.get("location", "")),
                    quote=str(c.get("quote", "")),
                )
                for c in item.get("citations", [])
                if isinstance(c, dict)
            ]
            proposed_flags.append(
                RedFlag(
                    id=f"RF-{idx:02d}",
                    title=str(item.get("title", "Untitled red flag")),
                    category=str(item.get("category", "other")),
                    severity=str(item.get("severity", "medium")).lower(),
                    summary=str(item.get("summary", "")),
                    impact=str(item.get("impact", "")),
                    citations=cits,
                    source="agent",
                )
            )

    proposed_flags = _deduplicate_flags(proposed_flags)
    verified_flags, rejected_flags, stats = verify_flags(proposed_flags, documents)

    severity_rank = {"high": 0, "medium": 1, "low": 2}
    verified_flags.sort(key=lambda f: (severity_rank.get(f.severity, 3), f.id))

    stats["tie_outs_total"] = len(tie_checks)
    stats["tie_outs_failed"] = sum(1 for t in tie_checks if not t.passed)
    stats["llm_calls"] = client.calls_made
    stats["llm_cost_usd"] = round(client.total_cost_usd, 6)

    return Memo(
        deal_name=deal_name or root.name.replace("-", " ").replace("_", " ").title(),
        data_room_path=str(root),
        model=config.resolved_model() if not skip_llm else "tie-outs-only",
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        documents_ingested=[d.filename for d in documents],
        flags=verified_flags,
        rejected_hallucinations=rejected_flags,
        tie_outs=tie_checks,
        stats=stats,
    )
