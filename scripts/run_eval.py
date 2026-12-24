#!/usr/bin/env python3
"""Run dataroom-redflags evaluation across one or more models on examples/project-kaveri."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dataroom_redflags.agent.llm import LLMConfig
from dataroom_redflags.agent.runner import analyze_dataroom
from dataroom_redflags.eval.scorer import EvalResult, evaluate_memo, render_eval_table


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark models on synthetic Project Kaveri data room.")
    parser.add_argument(
        "--models",
        nargs="+",
        default=["mock:mock-deterministic-v1"],
        help="List of backend:model pairs (e.g. ollama:qwen2.5:14b openrouter:google/gemma-4-31b-it:free)",
    )
    parser.add_argument("--out-json", default="outputs/eval_results.json")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    kaveri = root / "examples" / "project-kaveri"
    answer_key = kaveri / "answer_key.json"

    results: list[EvalResult] = []
    for spec in args.models:
        backend, model = spec.split(":", 1)
        cfg = LLMConfig(backend=backend, model=model, free_only=True)
        memo = analyze_dataroom(kaveri, deal_name="Project Kaveri", llm_config=cfg)
        res = evaluate_memo(memo, answer_key)
        results.append(res)

    print(render_eval_table(results))
    out = Path(args.out_json)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps([r.to_dict() for r in results], indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
