# dataroom-redflags

**A local open-model diligence agent that reads a data room and writes a citation-verified red-flag memo — with cross-document tie-outs and a human review gate.**

[![CI](https://github.com/itsearakula/dataroom-redflags/actions/workflows/ci.yml/badge.svg)](https://github.com/itsearakula/dataroom-redflags/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![GitHub stars](https://img.shields.io/github/stars/itsearakula/dataroom-redflags?style=flat)](https://github.com/itsearakula/dataroom-redflags/stargazers)

![dataroom-redflags demo](assets/demo.gif)

---

## Why this exists

Generic AI document summaries are dangerous in M&A, PE, and credit diligence: models paraphrase clauses, invent page numbers, and miss when the CIM contradicts the Excel model.

`dataroom-redflags` is built around three hard rules:
1. **Runs locally on open models** (Ollama or vLLM — or any OpenAI-compatible endpoint such as OpenRouter `:free`), so confidential deal files never have to leave your machine.
2. **Strict citation verification:** every red flag must cite `file + page/sheet/cell + verbatim quote`. Any flag whose quote does not exist on that exact page or sheet is **dropped** and logged as a rejected hallucination.
3. **Human approval gate:** nothing becomes a final memo until a deal reviewer explicitly **Accepts** or **Rejects** each flag in the terminal or local web UI.

---

## Quickstart (Ollama, Local & Offline)

```bash
git clone https://github.com/itsearakula/dataroom-redflags.git
cd dataroom-redflags
pip install -e ".[pdf]"

# 1. Start a local open model in Ollama
ollama pull qwen2.5:14b

# 2. Scan the included 12-file synthetic data room ("Project Kaveri")
dataroom-redflags scan examples/project-kaveri \
  --deal-name "Project Kaveri" \
  --backend ollama \
  --model qwen2.5:14b \
  --out-dir outputs --pdf

# 3. Review each verified flag (terminal CLI or local web UI)
dataroom-redflags review outputs/memo.json --out-md outputs/memo_approved.md
# Or open the zero-dependency local web reviewer at http://127.0.0.1:8765:
dataroom-redflags review outputs/memo.json --web --out-md outputs/memo_approved.md
```

### Other Backends

```bash
# vLLM (local OpenAI-compatible server)
dataroom-redflags scan examples/project-kaveri --backend vllm --model Qwen/Qwen2.5-14B-Instruct

# OpenRouter (:free models enforced by default — aborts on any nonzero cost)
export OPENROUTER_API_KEY="sk-or-..."
dataroom-redflags scan examples/project-kaveri --backend openrouter --model google/gemma-4-31b-it:free

# Deterministic offline mode (zero LLM calls — used for CI & reproducibility)
dataroom-redflags scan examples/project-kaveri --backend mock --test-hallucination --out-dir outputs
```

---

## Sample Memo

See the generated sample memo for synthetic **Project Kaveri**:
- [Sample Memo (PDF)](assets/sample-memo-project-kaveri.pdf)
- [Sample Memo (Markdown)](assets/sample-memo-project-kaveri.md)

Excerpt:
> **1. [HIGH] Cross-document mismatch: Top Customer Concentration (`TIE-03`)**  
> - **Finding:** Top Customer Concentration does not tie across data-room documents: `38.2%` (`03_Financial_Model_FY23_FY26.xlsx Customer_Schedule!C2`) vs `31%` (`01_CIM_Project_Kaveri.pdf p.4`) — 23.2% variance.  
> - **Verified Citations:**  
>   - `03_Financial_Model_FY23_FY26.xlsx` (`Customer_Schedule!C2`): *"A2: Apex Auto Systems | B2: 51.3 | C2: 38.2% | D2: 2027-06-30"*  
>   - `01_CIM_Project_Kaveri.pdf` (`p.4`): *"Customer concentration remains manageable: our top customer, Apex Auto Systems, accounts for 31.0% of FY25 revenue."*

---

## How Citations Are Verified

Every proposed flag passes through `dataroom_redflags.verify.citations.verify_flags`:

1. **File check:** cited filename must exist in the ingested data room.
2. **Location check:** cited page (`p.4`) or Excel sheet/cell (`Customer_Schedule!C2`) must exist in that document.
3. **Verbatim quote check:** after whitespace and typographic punctuation normalization, the quote must match verbatim on that **exact** page or sheet/row.
4. **Wrong-page detection:** if the quote exists on `p.7` instead of the cited `p.4`, the verifier **rejects** it with `"Wrong location: quote not on p.4 (found on p.7 instead)"`.
5. **Hard isolation:** any flag with an unverified citation is moved to `rejected_hallucinations` and never appears in the verified flag list or final approved memo.

---

## Cross-Document Tie-Out Checks

Before the LLM even runs, `dataroom_redflags/checks/tie_outs.py` deterministically extracts and cross-checks key diligence numbers across PDF, DOCX, XLSX, and TXT files:

| Metric | Cross-Checked Across | Planted Variance in Project Kaveri |
| --- | --- | --- |
| **FY25 Revenue** | CIM vs Audited P&L vs Excel Model | INR 142.0 Cr vs 134.2 Cr (5.8%) |
| **FY25 EBITDA** | CIM Adjusted vs Audited GAAP | INR 28.4 Cr vs 21.8 Cr (30.3%) |
| **Top Customer Concentration** | CIM vs Excel Customer Schedule | 38.2% vs 31.0% (23.2%) |
| **Total Debt** | CIM vs Audited Balance Sheet / Debt Schedule | INR 26.4 Cr vs 18.5 Cr (42.7%) |
| **Total Headcount** | CIM vs HR Payroll Roster XLSX | 215 vs 188 employees (14.4%) |

---

## Human Review Step

`dataroom-redflags` never treats draft output as final. Every run produces `memo.json` + `memo_draft.md` marked **DRAFT — PENDING HUMAN REVIEW**.

A deal team member then runs either:
- **Terminal CLI:** `dataroom-redflags review outputs/memo.json` — inspect each flag, its severity, and its verified source quotes, then press `a` (accept), `r` (reject), or `n` (add reviewer note + accept).
- **Local Web UI:** `dataroom-redflags review outputs/memo.json --web` — launches a zero-dependency `127.0.0.1:8765` page with Accept/Reject toggles, reviewer notes, and **Save Approved Memo**.

The final `memo_approved.md` (and optional PDF) contains **only accepted flags**.

---

## Synthetic Data Room: Project Kaveri

`examples/project-kaveri/` contains a **100% synthetic, fictional 12-file data room** for *Kaveri Precision Components Pvt. Ltd.* (generated reproducibly by `scripts/generate_kaveri.py`) with **10 planted red flags** and `answer_key.json`:

- `01_CIM_Project_Kaveri.pdf` — 4-page CIM with overstated revenue/EBITDA, understated debt, headcount, and customer concentration
- `02_Audited_Financials_FY25.pdf` — Audited P&L + Note 4 (INR 9.8 Cr bill-and-hold revenue), Note 11 (related-party lease), Note 14 (patent suit)
- `03_Financial_Model_FY23_FY26.xlsx` — 4-sheet workbook (`P&L`, `Balance_Sheet`, `Customer_Schedule`, `Debt_Schedule`)
- `04_Top_Customer_MSA_ApexAuto.docx` — Section 11.3 Change-of-Control 30-day termination right (>25% equity transfer)
- `05_Related_Party_Lease_Agreement.pdf` — 10-year lock-in promoter lease at 2.4x market rent
- `06_Litigation_Summary_Memo.docx` — INR 11.5 Cr Bharat Robotics patent infringement suit + INR 3.2 Cr GST notice
- `07_Debt_Facility_Term_Sheet.pdf` — DSCR >= 1.35x (actual 1.38x) + CoC acceleration clause
- `08_HR_Headcount_and_ESOP_Roster.xlsx` — Actual headcount 188 + expired non-competes / no retention agreements
- `09_IP_and_Patent_Register.txt` — Core firmware patent `IN-419882` held in founder's personal name
- `10_Tax_Compliance_Status.pdf` — Pending INR 3.2 Cr GST ITC demand & transfer pricing review
- `11_Board_Minutes_Q4_FY25.docx` — Abrupt CFO resignation + 45-day audit sign-off delay
- `12_Working_Capital_Aging.xlsx` — INR 14.6 Cr AR >180 days overdue (INR 6.2 Cr from distressed distributor)

---

## Evaluation (Project Kaveri Answer Key)

Run the benchmark harness against `examples/project-kaveri/answer_key.json`:

```bash
python3 scripts/run_eval.py --models mock:mock-deterministic-v1
# With local Ollama:
python3 scripts/run_eval.py --models ollama:qwen2.5:14b ollama:llama3.1:8b
# With OpenRouter (:free models only):
OPENROUTER_API_KEY=... python3 scripts/run_eval.py --models openrouter:google/gemma-4-31b-it:free
```

### Measured Baseline Results (25 Dec 2026)

| Mode / Model | Type | Planted Flags Found | Recall | Verified Citations | Citation Accuracy | Hallucinations Dropped |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `tie-outs-only` (`--skip-llm`) | Deterministic | 3/10 | 30.0% | 10/10 | **100.0%** | 0 |
| `mock-deterministic-v1` | Offline mock (CI) | 10/10 | 100.0% | 18/18 | **100.0%** | 0 |
| `mock-deterministic-v1 --test-hallucination` | Offline verifier test | 10/10 | 100.0% | 18/19 | **94.7%** | **1** (caught & dropped) |

> **Note on live LLM runs:** OpenRouter `:free` and local Ollama/vLLM backends are fully wired and guarded (`free_only=True` enforces `:free` model IDs and aborts on any nonzero reported cost). Live OpenRouter `:free` benchmark rows are not yet populated because OpenRouter's 50/day free-tier request cap was exhausted on the build key at release time; PRs adding reproducible local Ollama / vLLM / OpenRouter `:free` rows via `scripts/run_eval.py` are welcome.

---

## Privacy & Security

- **100% offline with Ollama or vLLM:** zero outbound network calls, zero telemetry, zero third-party storage.
- **Strict $0 guard for OpenRouter:** `--backend openrouter` rejects non-`:free` models by default and aborts if the API reports any nonzero cost.
- **Synthetic examples only:** no real client, deal, or confidential data is included anywhere in this repository.

---

## Limits & Disclaimer

- **Not professional advice:** `dataroom-redflags` is an automated diligence triage aid, not legal, financial, tax, or investment advice. Always verify findings against original executed documents with qualified counsel and accountants.
- **Scanned PDFs:** `pypdf` extracts embedded text layers; image-only scanned PDFs require OCR preprocessing (e.g. `ocrmypdf`) before ingestion.
- **Tie-out heuristics:** deterministic tie-outs cover standard English/INR/USD metric phrasings and structured Excel tables; bespoke schedules still rely on the LLM pass and human review.

---

## Related repos

Private, auditable AI agents for finance and deal teams, by [Srinal Earakula](https://github.com/itsearakula).

**Safety rails**

- [agent-pay-guard](https://github.com/itsearakula/agent-pay-guard): Spend caps, approval holds, idempotency ledger and signed receipts for AI agents that move money.
- [dealroom-injection-bench](https://github.com/itsearakula/dealroom-injection-bench): Benchmark of whether AI models follow harmless hidden instructions planted in synthetic deal documents.
- [private-llm-gateway](https://github.com/itsearakula/private-llm-gateway): OpenAI-compatible proxy for private or client-owned models, with PII redaction, audit log, caps and approval hooks.

**Diligence**

- [deal-model-audit](https://github.com/itsearakula/deal-model-audit): One-command audit of Excel deal models: hardcoded cells, broken formulas, circular refs and balance sheets that don't balance.
- [dataroom-redflags](https://github.com/itsearakula/dataroom-redflags) (this repo): Local open-model diligence agent that writes a red-flag memo with every flag cited to a source page.
- [india-dataroom-parser](https://github.com/itsearakula/india-dataroom-parser): Turns Indian deal-room files (GST, ITR, MCA, Tally, bank statements) into cited JSON/CSV with cross-checks.

**Infra**

- [box-sizer](https://github.com/itsearakula/box-sizer): Estimates how many finance users one DGX Spark, Mac Studio or rented GPU can serve, and the cost per seat.
- [teams-deal-agent-starter](https://github.com/itsearakula/teams-deal-agent-starter): Starter kit for a Microsoft Teams deal agent on open models, with progress updates and approval cards (in progress).

## License

MIT — see [LICENSE](LICENSE).
