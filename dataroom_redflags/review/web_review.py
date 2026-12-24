"""Zero-dependency local web UI for human accept/reject review of diligence red flags."""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from dataroom_redflags.models import Memo
from dataroom_redflags.render import render_markdown


def build_review_html(memo: Memo) -> str:
    """Render a self-contained single-page local HTML reviewer."""
    cards: list[str] = []
    for f in memo.flags:
        cites_html = "".join(
            f"<div class='cite'><span class='badge'>{html.escape(c.file)} · {html.escape(c.location)}</span> "
            f"<span class='v'>✓ Verified</span><br><em>&ldquo;{html.escape(c.quote)}&rdquo;</em></div>"
            for c in f.citations
        )
        cards.append(
            f"""
            <div class="card status-{html.escape(f.review_status)}" data-id="{html.escape(f.id)}">
              <div class="card-head">
                <span class="sev sev-{html.escape(f.severity)}">{html.escape(f.severity.upper())}</span>
                <strong>{html.escape(f.title)}</strong>
                <span class="meta">{html.escape(f.id)} · {html.escape(f.category)} · {html.escape(f.source)}</span>
              </div>
              <p><strong>Finding:</strong> {html.escape(f.summary)}</p>
              <p><strong>Impact:</strong> {html.escape(f.impact)}</p>
              {cites_html}
              <div class="controls">
                <input type="text" class="note" placeholder="Optional reviewer note..." value="{html.escape(f.reviewer_note)}">
                <button class="btn accept" onclick="setStatus('{html.escape(f.id)}', 'accepted')">Accept</button>
                <button class="btn reject" onclick="setStatus('{html.escape(f.id)}', 'rejected')">Reject</button>
                <span class="state-label">{html.escape(f.review_status.upper())}</span>
              </div>
            </div>
            """
        )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>dataroom-redflags Review — {html.escape(memo.deal_name)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }}
  .wrap {{ max-width: 960px; margin: 0 auto; }}
  h1 {{ margin: 0 0 6px; font-size: 24px; }}
  .sub {{ color: #94a3b8; margin-bottom: 20px; font-size: 14px; }}
  .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; margin-bottom: 14px; }}
  .card.status-accepted {{ border-left: 5px solid #22c55e; }}
  .card.status-rejected {{ border-left: 5px solid #ef4444; opacity: 0.65; }}
  .card-head {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }}
  .sev {{ font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 4px; }}
  .sev-high {{ background: #7f1d1d; color: #fecaca; }}
  .sev-medium {{ background: #78350f; color: #fde68a; }}
  .sev-low {{ background: #1e3a8a; color: #bfdbfe; }}
  .meta {{ color: #94a3b8; font-size: 12px; margin-left: auto; }}
  .cite {{ background: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 8px 10px; margin: 6px 0; font-size: 13px; }}
  .badge {{ background: #334155; color: #f8fafc; padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 12px; }}
  .v {{ color: #4ade80; font-size: 12px; font-weight: 600; margin-left: 6px; }}
  .controls {{ display: flex; gap: 8px; align-items: center; margin-top: 10px; }}
  .note {{ flex: 1; background: #0f172a; border: 1px solid #475569; color: #e2e8f0; border-radius: 6px; padding: 6px 10px; }}
  .btn {{ border: none; border-radius: 6px; padding: 7px 14px; font-weight: 600; cursor: pointer; }}
  .btn.accept {{ background: #16a34a; color: white; }}
  .btn.reject {{ background: #dc2626; color: white; }}
  .btn.export {{ background: #2563eb; color: white; padding: 10px 18px; font-size: 14px; }}
  .state-label {{ font-size: 12px; font-weight: 700; min-width: 78px; text-align: right; color: #cbd5e1; }}
  .bar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; }}
  #msg {{ color: #4ade80; font-size: 13px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="bar">
    <div>
      <h1>Red-Flag Review: {html.escape(memo.deal_name)}</h1>
      <div class="sub">Model: {html.escape(memo.model)} · {len(memo.flags)} verified flags · {len(memo.rejected_hallucinations)} hallucinations dropped · Local only</div>
    </div>
    <button class="btn export" onclick="exportMemo()">Save Approved Memo</button>
  </div>
  <div id="msg"></div>
  {''.join(cards)}
</div>
<script>
const decisions = {{}};
function setStatus(id, status) {{
  const card = document.querySelector('[data-id="' + id + '"]');
  card.classList.remove('status-pending', 'status-accepted', 'status-rejected');
  card.classList.add('status-' + status);
  card.querySelector('.state-label').textContent = status.toUpperCase();
  decisions[id] = {{ status: status, note: card.querySelector('.note').value }};
}}
async function exportMemo() {{
  document.querySelectorAll('.card').forEach(function(card) {{
    const id = card.getAttribute('data-id');
    const note = card.querySelector('.note').value;
    if (decisions[id]) decisions[id].note = note;
  }});
  const resp = await fetch('/save', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ decisions: decisions }})
  }});
  const data = await resp.json();
  document.getElementById('msg').textContent = data.message || 'Saved.';
}}
</script>
</body>
</html>"""


def serve_web_review(
    memo_json_path: str | Path,
    out_md_path: str | Path | None = None,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> None:
    """Start a local-only HTTP server to review and export accepted red flags."""
    src = Path(memo_json_path)
    md_target = Path(out_md_path) if out_md_path else src.with_name(f"{src.stem}_approved.md")
    memo = Memo.from_dict(json.loads(src.read_text(encoding="utf-8")))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            page = build_review_html(memo).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)

        def do_POST(self) -> None:
            if self.path != "/save":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            decisions = payload.get("decisions", {})
            for flag in memo.flags:
                if flag.id in decisions:
                    flag.review_status = decisions[flag.id].get("status", flag.review_status)
                    flag.reviewer_note = decisions[flag.id].get("note", flag.reviewer_note)
            src.write_text(json.dumps(memo.to_dict(), indent=2), encoding="utf-8")
            md_target.write_text(render_markdown(memo, approved_only=True), encoding="utf-8")
            accepted = sum(1 for f in memo.flags if f.review_status == "accepted")
            resp = json.dumps(
                {"ok": True, "message": f"Saved {accepted} accepted flags to {md_target}"}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

    server = HTTPServer((host, port), Handler)
    print(f"Local review UI running at http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nReview server stopped.")
    finally:
        server.server_close()
