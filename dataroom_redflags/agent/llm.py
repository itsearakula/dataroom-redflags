"""OpenAI-compatible LLM client (Ollama, vLLM, OpenRouter) + deterministic offline mock mode."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from dataroom_redflags.models import Document

BACKEND_DEFAULTS = {
    "ollama": ("http://localhost:11434/v1", "qwen2.5:14b"),
    "vllm": ("http://localhost:8000/v1", "Qwen/Qwen2.5-14B-Instruct"),
    "openrouter": ("https://openrouter.ai/api/v1", "google/gemma-4-31b-it:free"),
    "mock": ("offline://mock", "mock-deterministic-v1"),
}


@dataclass
class LLMConfig:
    backend: str = "ollama"
    model: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    temperature: float = 0.0
    max_tokens: int = 2400
    timeout_sec: int = 90
    max_retries: int = 3
    free_only: bool = True
    inject_test_hallucination: bool = False

    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url.rstrip("/")
        return BACKEND_DEFAULTS.get(self.backend, BACKEND_DEFAULTS["ollama"])[0]

    def resolved_model(self) -> str:
        if self.model:
            return self.model
        return BACKEND_DEFAULTS.get(self.backend, BACKEND_DEFAULTS["ollama"])[1]

    def resolved_api_key(self) -> str:
        if self.api_key:
            return self.api_key
        if self.backend == "openrouter":
            return os.environ.get("OPENROUTER_API_KEY", "")
        return os.environ.get("OPENAI_API_KEY", "ollama")


def extract_json_object(raw: str) -> dict[str, Any]:
    """Robustly parse a JSON object from raw model output (handles fences & preamble)."""
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text)
    if fence:
        text = fence.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


# Deterministic offline rule bank used ONLY in --backend mock mode for CI & offline demos.
_MOCK_RULES: list[dict[str, Any]] = [
    {
        "title": "Premature revenue recognition (bill-and-hold sales)",
        "category": "revenue_recognition",
        "severity": "high",
        "pattern": re.compile(r"bill[- ]and[- ]hold[^\n.]{0,180}\.", re.IGNORECASE),
        "summary": "Audited financial notes disclose aggressive year-end bill-and-hold revenue booked without customer delivery or transfer of control.",
        "impact": "Overstates FY25 revenue and EBITDA; requires a direct quality-of-earnings adjustment.",
    },
    {
        "title": "Change-of-control termination clause in top customer MSA",
        "category": "change_of_control",
        "severity": "high",
        "pattern": re.compile(r"change[- ]of[- ]control[^\n.]{0,200}(?:terminat|30\s+days|25%)[^\n.]{0,120}\.", re.IGNORECASE),
        "summary": "The master supply agreement with the largest customer permits unilateral termination upon a >25% ownership transfer.",
        "impact": "Puts 38.2% of total revenue at immediate post-closing risk unless a pre-closing consent is obtained.",
    },
    {
        "title": "Above-market related-party factory lease with promoter entity",
        "category": "related_party",
        "severity": "high",
        "pattern": re.compile(r"Kaveri\s+Promoters\s+Holdings[^\n.]{0,200}\.", re.IGNORECASE),
        "summary": "The primary manufacturing facility is leased from a promoter-owned LLP at more than 2x independent market rent with a 10-year lock-in.",
        "impact": "Creates an ongoing value leak of ~INR 2.1 Cr/yr and requires lease renegotiation as a condition precedent.",
    },
    {
        "title": "Pending patent infringement litigation (INR 11.5 Cr claim)",
        "category": "litigation",
        "severity": "high",
        "pattern": re.compile(r"Bharat\s+Robotics[^\n.]{0,200}\.", re.IGNORECASE),
        "summary": "External counsel flags an active patent infringement lawsuit seeking INR 11.5 Cr in damages and injunctive relief on a core sensor line.",
        "impact": "Material unprovisioned contingent liability requiring specific indemnity and escrow holdback.",
    },
    {
        "title": "Tight DSCR debt covenant and change-of-control acceleration",
        "category": "debt_covenants",
        "severity": "high",
        "pattern": re.compile(r"DSCR[^\n.]{0,200}\.", re.IGNORECASE),
        "summary": "Term loan covenants require DSCR >= 1.35x (currently 1.38x) and trigger mandatory acceleration on change of control.",
        "impact": "Virtually zero covenant headroom; refinancing or lender waiver is mandatory prior to closing.",
    },
    {
        "title": "Core firmware patent held in founder's personal name",
        "category": "ip_and_employment",
        "severity": "high",
        "pattern": re.compile(r"IN-419882[^\n.]{0,200}\.", re.IGNORECASE),
        "summary": "Core sensor firmware patent IN-419882 is registered personally to the founder rather than assigned to the target company.",
        "impact": "Target lacks clean title to core IP; formal IP assignment must be executed before signing/closing.",
    },
    {
        "title": "Pending GST input tax credit & transfer pricing demand (INR 3.2 Cr)",
        "category": "tax_compliance",
        "severity": "medium",
        "pattern": re.compile(r"GST[^\n.]{0,180}3\.2\s*Cr[^\n.]{0,120}\.", re.IGNORECASE),
        "summary": "Tax compliance schedule notes an unresolved INR 3.2 Cr GST input tax credit reconciliation notice and transfer pricing inquiry.",
        "impact": "Potential cash tax outflow plus penalties; should be treated as debt-like or covered by tax indemnity.",
    },
    {
        "title": "Recent CFO resignation and delayed statutory audit sign-off",
        "category": "governance",
        "severity": "medium",
        "pattern": re.compile(r"CFO[^\n.]{0,180}resign[^\n.]{0,150}\.", re.IGNORECASE),
        "summary": "Q4 board minutes record the CFO's abrupt resignation and a delayed statutory audit sign-off.",
        "impact": "Elevated financial controls and reporting risk during transition.",
    },
    {
        "title": "Severely overdue accounts receivable (>180 days, INR 14.6 Cr)",
        "category": "working_capital",
        "severity": "medium",
        "pattern": re.compile(r"(?:14\.6|6\.2)[^\n]{0,160}(?:overdue|180|distressed)[^\n]{0,120}", re.IGNORECASE),
        "summary": "Working capital aging reveals INR 14.6 Cr of receivables past 180 days, including INR 6.2 Cr from a distressed distributor.",
        "impact": "Likely bad-debt write-off; requires a net working capital peg adjustment.",
    },
]


class LLMClient:
    """Thin OpenAI-compatible client with $0 free-tier guard and deterministic mock mode."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.total_cost_usd: float = 0.0
        self.calls_made: int = 0

    def extract_flags(self, system_prompt: str, user_prompt: str, documents: list[Document]) -> list[dict[str, Any]]:
        if self.config.backend == "mock":
            return self._mock_extract(documents)
        return self._call_openai_compat(system_prompt, user_prompt)

    def _mock_extract(self, documents: list[Document]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for rule in _MOCK_RULES:
            found = None
            for doc in documents:
                for unit in doc.units:
                    m = rule["pattern"].search(unit.text)
                    if m:
                        ls = unit.text.rfind("\n", 0, m.start()) + 1
                        le = unit.text.find("\n", m.end())
                        if le == -1:
                            le = len(unit.text)
                        quote = unit.text[ls:le].strip()
                        if len(quote) > 220:
                            quote = quote[:220].rsplit(" ", 1)[0]
                        found = (doc.filename, unit.location, quote)
                        break
                if found:
                    break
            if found:
                fname, loc, quote = found
                results.append(
                    {
                        "title": rule["title"],
                        "category": rule["category"],
                        "severity": rule["severity"],
                        "summary": rule["summary"],
                        "impact": rule["impact"],
                        "citations": [{"file": fname, "location": loc, "quote": quote}],
                    }
                )

        if self.config.inject_test_hallucination and documents:
            results.append(
                {
                    "title": "Unverified environmental fine (synthetic hallucination test)",
                    "category": "litigation",
                    "severity": "medium",
                    "summary": "Model claimed an INR 8.0 Cr environmental penalty that does not exist in the cited page.",
                    "impact": "Should be caught and dropped by the citation verifier.",
                    "citations": [
                        {
                            "file": documents[0].filename,
                            "location": "p.1",
                            "quote": "The company was fined INR 8.0 Cr by the Pollution Control Board in January 2025.",
                        }
                    ],
                }
            )
        return results

    def _call_openai_compat(self, system_prompt: str, user_prompt: str) -> list[dict[str, Any]]:
        model = self.config.resolved_model()
        base_url = self.config.resolved_base_url()
        api_key = self.config.resolved_api_key()

        if self.config.backend == "openrouter":
            if not api_key:
                raise RuntimeError("OPENROUTER_API_KEY is not set.")
            if self.config.free_only and not model.endswith(":free"):
                raise ValueError(
                    f"Refusing non-free OpenRouter model '{model}' while free_only=True. "
                    "Use a ':free' model id or pass --allow-paid."
                )

        payload = {
            "model": model,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key or 'ollama'}",
        }
        if self.config.backend == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/itsearakula/dataroom-redflags"
            headers["X-Title"] = "dataroom-redflags"

        url = f"{base_url}/chat/completions"
        last_err: Exception | None = None

        for attempt in range(self.config.max_retries + 1):
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout_sec) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                self.calls_made += 1
                usage = body.get("usage") or {}
                cost = float(usage.get("cost") or 0.0)
                self.total_cost_usd += cost
                if self.config.backend == "openrouter" and self.config.free_only and cost > 0:
                    raise RuntimeError(
                        f"Aborting: OpenRouter reported nonzero cost (USD {cost:.6f}) on {model}"
                    )
                content = body["choices"][0]["message"].get("content") or ""
                parsed = extract_json_object(content)
                flags = parsed.get("flags", [])
                return flags if isinstance(flags, list) else []
            except urllib.error.HTTPError as exc:
                last_err = exc
                if exc.code in {429, 500, 502, 503, 504} and attempt < self.config.max_retries:
                    time.sleep(min(2 ** attempt * 2, 16))
                    continue
                raise
            except (urllib.error.URLError, json.JSONDecodeError, KeyError, IndexError) as exc:
                last_err = exc
                if attempt < self.config.max_retries:
                    time.sleep(2)
                    continue
                raise

        raise RuntimeError(f"LLM call failed after retries: {last_err}")
