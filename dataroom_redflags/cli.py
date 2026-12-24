"""Command-line interface for dataroom-redflags."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dataroom_redflags.agent.llm import LLMConfig
from dataroom_redflags.agent.runner import analyze_dataroom
from dataroom_redflags.eval.scorer import evaluate_memo, render_eval_table
from dataroom_redflags.render import render_markdown, render_pdf
from dataroom_redflags.review.cli_review import run_cli_review
from dataroom_redflags.review.web_review import serve_web_review


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dataroom-redflags",
        description="Local open-model diligence agent that writes a citation-verified red-flag memo.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # scan
    p_scan = sub.add_parser("scan", help="Ingest a data room, run tie-outs + model, verify citations.")
    p_scan.add_argument("dataroom", help="Path to data-room directory (PDF/DOCX/XLSX/TXT)")
    p_scan.add_argument("--deal-name", default=None, help="Deal name shown in memo header")
    p_scan.add_argument(
        "--backend",
        choices=["ollama", "vllm", "openrouter", "openai-compat", "mock"],
        default="ollama",
        help="Model backend (default: ollama)",
    )
    p_scan.add_argument("--model", default=None, help="Model ID (e.g. qwen2.5:14b or google/gemma-4-31b-it:free)")
    p_scan.add_argument("--base-url", default=None, help="Custom OpenAI-compatible base URL")
    p_scan.add_argument("--allow-paid", action="store_true", help="Allow non-:free OpenRouter models")
    p_scan.add_argument("--skip-llm", action="store_true", help="Run deterministic cross-document tie-outs only")
    p_scan.add_argument("--test-hallucination", action="store_true", help="(mock mode) Inject 1 bad citation to test verifier")
    p_scan.add_argument("--out-dir", default="outputs", help="Output directory for memo JSON/MD/PDF")
    p_scan.add_argument("--pdf", action="store_true", help="Also render a PDF memo (requires reportlab)")

    # review
    p_rev = sub.add_parser("review", help="Human review step: accept/reject each verified flag.")
    p_rev.add_argument("memo_json", help="Path to memo.json produced by scan")
    p_rev.add_argument("--web", action="store_true", help="Launch local web review UI instead of terminal CLI")
    p_rev.add_argument("--port", type=int, default=8765, help="Port for --web UI (default: 8765)")
    p_rev.add_argument("--out-md", default=None, help="Path for final approved Markdown memo")
    p_rev.add_argument("--out-pdf", default=None, help="Optional path for final approved PDF memo")

    # eval
    p_eval = sub.add_parser("eval", help="Score a scan memo against a synthetic answer_key.json.")
    p_eval.add_argument("memo_json", help="Path to memo.json produced by scan")
    p_eval.add_argument("answer_key", help="Path to answer_key.json")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "scan":
        cfg = LLMConfig(
            backend=args.backend,
            model=args.model,
            base_url=args.base_url,
            free_only=not args.allow_paid,
            inject_test_hallucination=args.test_hallucination,
        )
        memo = analyze_dataroom(
            args.dataroom,
            deal_name=args.deal_name,
            llm_config=cfg,
            skip_llm=args.skip_llm,
        )
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        json_path = out_dir / "memo.json"
        md_path = out_dir / "memo_draft.md"
        json_path.write_text(json.dumps(memo.to_dict(), indent=2), encoding="utf-8")
        md_path.write_text(render_markdown(memo, approved_only=False), encoding="utf-8")

        print(f"Deal              : {memo.deal_name}")
        print(f"Model             : {memo.model}")
        print(f"Documents         : {len(memo.documents_ingested)}")
        print(f"Tie-outs failed   : {memo.stats.get('tie_outs_failed', 0)}/{memo.stats.get('tie_outs_total', 0)}")
        print(f"Verified flags    : {len(memo.flags)}")
        print(f"Dropped (unverif) : {len(memo.rejected_hallucinations)}")
        print(f"Citation accuracy : {memo.stats.get('citation_accuracy_pct', 0)}%")
        print(f"Draft JSON        : {json_path}")
        print(f"Draft Markdown    : {md_path}")
        if args.pdf:
            pdf_path = out_dir / "memo_draft.pdf"
            render_pdf(memo, pdf_path, approved_only=False)
            print(f"Draft PDF         : {pdf_path}")
        return 0

    if args.command == "review":
        if args.web:
            serve_web_review(args.memo_json, out_md_path=args.out_md, port=args.port)
        else:
            run_cli_review(args.memo_json, out_md_path=args.out_md, out_pdf_path=args.out_pdf)
        return 0

    if args.command == "eval":
        from dataroom_redflags.models import Memo

        memo = Memo.from_dict(json.loads(Path(args.memo_json).read_text(encoding="utf-8")))
        res = evaluate_memo(memo, args.answer_key)
        print(render_eval_table([res]))
        print(f"\nMatched: {', '.join(res.matched_ids) or 'none'}")
        print(f"Missed : {', '.join(res.missed_ids) or 'none'}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
