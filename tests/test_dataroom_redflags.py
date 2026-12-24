"""Comprehensive test suite for dataroom-redflags."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dataroom_redflags.agent.llm import LLMClient, LLMConfig, extract_json_object
from dataroom_redflags.agent.runner import analyze_dataroom
from dataroom_redflags.checks.tie_outs import run_tie_outs
from dataroom_redflags.cli import main as cli_main
from dataroom_redflags.eval.scorer import evaluate_memo, render_eval_table
from dataroom_redflags.ingest.loader import ingest_dataroom
from dataroom_redflags.models import Citation, Memo, RedFlag
from dataroom_redflags.render import render_markdown, render_pdf
from dataroom_redflags.review.cli_review import apply_decisions, run_cli_review
from dataroom_redflags.review.web_review import build_review_html
from dataroom_redflags.verify.citations import verify_citation, verify_flags

KAVERI_DIR = Path(__file__).resolve().parent.parent / "examples" / "project-kaveri"
ANSWER_KEY = KAVERI_DIR / "answer_key.json"


# --- 1. Ingestion tests ---

def test_ingest_project_kaveri_all_12_files():
    docs = ingest_dataroom(KAVERI_DIR)
    assert len(docs) == 12
    types = {d.file_type for d in docs}
    assert types == {"pdf", "docx", "xlsx", "txt"}


def test_pdf_ingestion_preserves_page_numbers():
    docs = ingest_dataroom(KAVERI_DIR)
    cim = next(d for d in docs if d.filename == "01_CIM_Project_Kaveri.pdf")
    assert len(cim.units) == 4
    assert [u.location for u in cim.units] == ["p.1", "p.2", "p.3", "p.4"]
    assert "31.0%" in cim.units[3].text


def test_xlsx_ingestion_preserves_sheets_and_cells():
    docs = ingest_dataroom(KAVERI_DIR)
    model = next(d for d in docs if d.filename == "03_Financial_Model_FY23_FY26.xlsx")
    sheet_names = [u.sheet_name for u in model.units]
    assert sheet_names == ["P&L", "Balance_Sheet", "Customer_Schedule", "Debt_Schedule"]
    cust = next(u for u in model.units if u.sheet_name == "Customer_Schedule")
    assert cust.cells.get("C2") == "38.2%"


def test_docx_and_txt_ingestion():
    docs = ingest_dataroom(KAVERI_DIR)
    msa = next(d for d in docs if d.filename == "04_Top_Customer_MSA_ApexAuto.docx")
    assert "Change-of-Control" in msa.full_text
    ip = next(d for d in docs if d.filename == "09_IP_and_Patent_Register.txt")
    assert "IN-419882" in ip.full_text


def test_ingest_missing_dir_raises():
    with pytest.raises(FileNotFoundError):
        ingest_dataroom(KAVERI_DIR / "does-not-exist")


# --- 2. Cross-document tie-out tests ---

def test_tie_outs_catch_all_5_planted_mismatches():
    docs = ingest_dataroom(KAVERI_DIR)
    checks, flags = run_tie_outs(docs)
    assert len(checks) == 5
    failed = [c for c in checks if not c.passed]
    assert len(failed) == 5
    assert len(flags) == 5

    # Verify customer concentration mismatch explicitly (38.2% vs 31%)
    cc = next(c for c in checks if c.metric == "Top Customer Concentration")
    assert not cc.passed
    assert "38.2" in cc.discrepancy and "31" in cc.discrepancy


def test_tie_out_citations_verify_at_100_pct():
    docs = ingest_dataroom(KAVERI_DIR)
    _, flags = run_tie_outs(docs)
    verified, rejected, stats = verify_flags(flags, docs)
    assert len(verified) == 5
    assert len(rejected) == 0
    assert stats["citation_accuracy_pct"] == 100.0


# --- 3. Citation verifier tests ---

def test_verify_citation_exact_pdf_match():
    docs = ingest_dataroom(KAVERI_DIR)
    cit = Citation(
        file="01_CIM_Project_Kaveri.pdf",
        location="p.4",
        quote="Apex Auto Systems, accounts for 31.0% of FY25 revenue",
    )
    verify_citation(cit, docs)
    assert cit.verified is True
    assert cit.match_score >= 0.98


def test_verify_citation_xlsx_cell_match():
    docs = ingest_dataroom(KAVERI_DIR)
    cit = Citation(
        file="03_Financial_Model_FY23_FY26.xlsx",
        location="Customer_Schedule!C2",
        quote="38.2%",
    )
    verify_citation(cit, docs)
    assert cit.verified is True


def test_verify_citation_rejects_wrong_page():
    docs = ingest_dataroom(KAVERI_DIR)
    cit = Citation(
        file="01_CIM_Project_Kaveri.pdf",
        location="p.1",  # Actually on p.4!
        quote="Apex Auto Systems, accounts for 31.0% of FY25 revenue",
    )
    verify_citation(cit, docs)
    assert cit.verified is False
    assert "p.4" in cit.verification_note


def test_verify_citation_rejects_fabricated_quote():
    docs = ingest_dataroom(KAVERI_DIR)
    cit = Citation(
        file="01_CIM_Project_Kaveri.pdf",
        location="p.1",
        quote="The company was fined INR 50 Cr for environmental violations.",
    )
    verify_citation(cit, docs)
    assert cit.verified is False


def test_verify_citation_rejects_missing_file():
    docs = ingest_dataroom(KAVERI_DIR)
    cit = Citation(
        file="99_Nonexistent_File.pdf",
        location="p.1",
        quote="Some quote text here",
    )
    verify_citation(cit, docs)
    assert cit.verified is False
    assert "not found" in cit.verification_note.lower()


def test_verify_flags_drops_hallucinations():
    docs = ingest_dataroom(KAVERI_DIR)
    good = RedFlag(
        id="RF-1",
        title="Valid flag",
        category="ip_and_employment",
        severity="high",
        summary="Patent held personally",
        impact="IP title risk",
        citations=[
            Citation(
                file="09_IP_and_Patent_Register.txt",
                location="p.1",
                quote="Patent IN-419882",
            )
        ],
    )
    bad = RedFlag(
        id="RF-2",
        title="Hallucinated flag",
        category="litigation",
        severity="high",
        summary="Fake fine",
        impact="None",
        citations=[
            Citation(
                file="01_CIM_Project_Kaveri.pdf",
                location="p.1",
                quote="Completely fabricated quote that is not in the PDF.",
            )
        ],
    )
    verified, rejected, stats = verify_flags([good, bad], docs)
    assert [f.id for f in verified] == ["RF-1"]
    assert [f.id for f in rejected] == ["RF-2"]
    assert stats["citation_accuracy_pct"] == 50.0


# --- 4. Agent & LLM guard tests ---

def test_openrouter_free_only_guard_blocks_paid_models():
    cfg = LLMConfig(backend="openrouter", model="openai/gpt-4o", api_key="sk-test", free_only=True)
    client = LLMClient(cfg)
    with pytest.raises(ValueError, match="Refusing non-free OpenRouter model"):
        client._call_openai_compat("sys", "user")


def test_extract_json_object_handles_fences_and_preamble():
    raw = 'Here is the JSON:\n```json\n{"flags": [{"title": "Test"}]}\n```'
    parsed = extract_json_object(raw)
    assert parsed["flags"][0]["title"] == "Test"


def test_full_mock_pipeline_and_hallucination_filter():
    cfg = LLMConfig(backend="mock", inject_test_hallucination=True)
    memo = analyze_dataroom(KAVERI_DIR, deal_name="Project Kaveri", llm_config=cfg)
    assert len(memo.documents_ingested) == 12
    assert len(memo.flags) >= 12
    assert len(memo.rejected_hallucinations) == 1
    assert all(f.verified for f in memo.flags)


# --- 5. Eval harness tests ---

def test_eval_scorer_on_project_kaveri():
    cfg = LLMConfig(backend="mock", inject_test_hallucination=False)
    memo = analyze_dataroom(KAVERI_DIR, deal_name="Project Kaveri", llm_config=cfg)
    res = evaluate_memo(memo, ANSWER_KEY)
    assert res.planted_total == 10
    assert res.planted_found == 10
    assert res.recall_pct == 100.0
    assert res.citation_accuracy_pct == 100.0
    table = render_eval_table([res])
    assert "mock-deterministic-v1" in table


# --- 6. Human review & rendering tests ---

def test_cli_review_outputs_only_accepted_flags(tmp_path: Path):
    cfg = LLMConfig(backend="mock")
    memo = analyze_dataroom(KAVERI_DIR, deal_name="Project Kaveri", llm_config=cfg)
    memo_json = tmp_path / "memo.json"
    memo_json.write_text(json.dumps(memo.to_dict(), indent=2), encoding="utf-8")

    # Accept first flag, reject all remaining flags
    answers = iter(["a"] + ["r"] * (len(memo.flags) - 1))
    out_md = tmp_path / "approved.md"
    reviewed = run_cli_review(memo_json, out_md_path=out_md, input_fn=lambda _: next(answers))

    accepted = [f for f in reviewed.flags if f.review_status == "accepted"]
    assert len(accepted) == 1
    md_text = out_md.read_text(encoding="utf-8")
    assert "FINAL APPROVED MEMO" in md_text
    assert accepted[0].title in md_text
    assert reviewed.flags[1].title not in md_text


def test_apply_decisions_and_web_review_html():
    cfg = LLMConfig(backend="mock")
    memo = analyze_dataroom(KAVERI_DIR, deal_name="Project Kaveri", llm_config=cfg)
    first_id = memo.flags[0].id
    apply_decisions(memo, {first_id: ("accepted", "Escalate to IC")})
    assert memo.flags[0].review_status == "accepted"
    assert memo.flags[0].reviewer_note == "Escalate to IC"
    html_doc = build_review_html(memo)
    assert "Project Kaveri" in html_doc
    assert "Save Approved Memo" in html_doc
    assert "Escalate to IC" in html_doc


def test_render_markdown_and_pdf(tmp_path: Path):
    cfg = LLMConfig(backend="mock")
    memo = analyze_dataroom(KAVERI_DIR, deal_name="Project Kaveri", llm_config=cfg)
    md = render_markdown(memo, approved_only=False)
    assert "## 1. Cross-Document Numerical Tie-Outs" in md
    assert "38.2" in md
    pdf_out = tmp_path / "memo.pdf"
    render_pdf(memo, pdf_out, approved_only=False)
    assert pdf_out.exists() and pdf_out.stat().st_size > 1500


def test_cli_scan_and_eval_commands(tmp_path: Path):
    out_dir = tmp_path / "out"
    rc = cli_main([
        "scan",
        str(KAVERI_DIR),
        "--backend",
        "mock",
        "--out-dir",
        str(out_dir),
    ])
    assert rc == 0
    assert (out_dir / "memo.json").exists()
    assert (out_dir / "memo_draft.md").exists()

    rc_eval = cli_main(["eval", str(out_dir / "memo.json"), str(ANSWER_KEY)])
    assert rc_eval == 0
