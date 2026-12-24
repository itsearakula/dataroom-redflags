"""Interactive terminal review flow: accept, reject, or annotate each verified red flag."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from dataroom_redflags.models import Memo
from dataroom_redflags.render import render_markdown, render_pdf


def apply_decisions(memo: Memo, decisions: dict[str, tuple[str, str]]) -> Memo:
    """Apply programmatic review decisions: {flag_id: ('accepted'|'rejected', note)}."""
    for flag in memo.flags:
        if flag.id in decisions:
            status, note = decisions[flag.id]
            if status not in {"accepted", "rejected", "pending"}:
                raise ValueError(f"Invalid review status: {status}")
            flag.review_status = status
            flag.reviewer_note = note
    return memo


def run_cli_review(
    memo_json_path: str | Path,
    out_md_path: str | Path | None = None,
    out_pdf_path: str | Path | None = None,
    input_fn: Callable[[str], str] = input,
) -> Memo:
    """Walk a human reviewer through each verified flag and write the final approved memo."""
    src = Path(memo_json_path)
    memo = Memo.from_dict(json.loads(src.read_text(encoding="utf-8")))

    print(f"\n=== Human Review: {memo.deal_name} ({len(memo.flags)} verified flags) ===\n")
    for idx, flag in enumerate(memo.flags, start=1):
        print(f"[{idx}/{len(memo.flags)}] [{flag.severity.upper()}] {flag.title} ({flag.id})")
        print(f"  Category : {flag.category} | Source: {flag.source}")
        print(f"  Finding  : {flag.summary}")
        print(f"  Impact   : {flag.impact}")
        for c in flag.citations:
            print(f'  Cite     : {c.file} ({c.location}) -> "{c.quote}"')

        while True:
            ans = input_fn("  Decision ([a]ccept / [r]eject / [n]ote+accept / [s]kip / [q]uit): ").strip().lower()
            if ans in {"a", "accept"}:
                flag.review_status = "accepted"
                break
            if ans in {"r", "reject"}:
                flag.review_status = "rejected"
                break
            if ans in {"n", "note"}:
                flag.reviewer_note = input_fn("  Reviewer note: ").strip()
                flag.review_status = "accepted"
                break
            if ans in {"s", "skip", ""}:
                break
            if ans in {"q", "quit"}:
                print("Stopping review early; saving current progress.")
                break
            print("  Please enter a, r, n, s, or q.")
        if ans in {"q", "quit"}:
            break
        print("")

    src.write_text(json.dumps(memo.to_dict(), indent=2), encoding="utf-8")

    md_target = Path(out_md_path) if out_md_path else src.with_name(f"{src.stem}_approved.md")
    md_target.write_text(render_markdown(memo, approved_only=True), encoding="utf-8")
    accepted = sum(1 for f in memo.flags if f.review_status == "accepted")
    rejected = sum(1 for f in memo.flags if f.review_status == "rejected")
    print(f"Saved approved memo ({accepted} accepted, {rejected} rejected) -> {md_target}")

    if out_pdf_path:
        render_pdf(memo, out_pdf_path, approved_only=True)
        print(f"Saved approved PDF -> {out_pdf_path}")

    return memo
