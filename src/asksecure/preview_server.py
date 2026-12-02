"""Zero-dependency live exhibition preview server demonstrating Baseline A (IDOR flaw) vs. AskSecure D (secured)."""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

SEEDED_SUBMISSIONS = [
    {"id": 1, "owner": "alice", "course": "CS101", "title": "Alice Lab 1", "content": "Alice's private neural net report"},
    {"id": 2, "owner": "bob", "course": "CS101", "title": "Bob Lab 1", "content": "Bob's confidential capstone draft"},
    {"id": 3, "owner": "carol", "course": "CS202", "title": "Carol Lab 1", "content": "Carol's CS202 security audit"},
]


def evaluate_submission_access(
    sub_id: int,
    *,
    mode: str = "asksecure",
    user: str = "alice",
    role: str = "student",
    assigned_course: str = "CS101",
) -> tuple[int, dict]:
    """Pure authorization logic shared by the live HTTP exhibition server and tests."""
    item = next((s for s in SEEDED_SUBMISSIONS if s["id"] == sub_id), None)
    if not item:
        return 404, {"error": "Not found"}

    if mode == "baseline_a":
        return 200, {"mode": "baseline_a (VULNERABLE IDOR)", "record": item}

    if role == "anonymous":
        return 401, {"error": "401 Unauthorized: Authentication required"}
    if role == "student" and item["owner"] != user:
        return 403, {"error": f"403 Forbidden: student '{user}' cannot view '{item['owner']}' submission"}
    if role == "instructor" and item["course"] != assigned_course:
        return 403, {"error": f"403 Forbidden: instructor not assigned to {item['course']}"}
    return 200, {"mode": "asksecure_d (VERIFIED)", "record": item}


class ExhibitionHandler(BaseHTTPRequestHandler):
    """Serves an interactive live exhibition comparing Baseline A vs. AskSecure D."""

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        mode = qs.get("mode", ["asksecure"])[0]
        user = qs.get("user", ["alice"])[0]
        role = qs.get("role", ["student"])[0]
        assigned_course = qs.get("course", ["CS101"])[0]

        if parsed.path.startswith("/api/submissions/"):
            try:
                sub_id = int(parsed.path.rsplit("/", 1)[-1])
            except ValueError:
                self._send_json(400, {"error": "Invalid submission id"})
                return
            status_code, payload = evaluate_submission_access(
                sub_id, mode=mode, user=user, role=role, assigned_course=assigned_course
            )
            self._send_json(status_code, payload)
            return

        # Render interactive exhibition landing page
        rows_html = []
        for s in SEEDED_SUBMISSIONS:
            rows_html.append(
                f"<tr><td>{s['id']}</td><td>{html.escape(s['owner'])}</td><td>{html.escape(s['course'])}</td>"
                f"<td>{html.escape(s['title'])}</td>"
                f"<td><a href='/api/submissions/{s['id']}?mode=baseline_a&user=alice&role=student'>Test Baseline A</a> | "
                f"<a href='/api/submissions/{s['id']}?mode=asksecure&user=alice&role=student'>Test AskSecure (as alice)</a></td></tr>"
            )
        page = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8"/>
  <title>AskSecure Live Exhibition Demo</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 920px; margin: 2rem auto; padding: 0 1rem; color: #0f172a; }}
    .banner {{ background: #ecfdf5; border: 1px solid #10b981; padding: 1rem; border-radius: 8px; margin-bottom: 1rem; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 1rem; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 0.6rem; text-align: left; }}
    th {{ background: #f1f5f9; }}
    code {{ background: #f1f5f9; padding: 0.15rem 0.35rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <div class="banner">
    <h2>AskSecure Live Exhibition: Student Project Portal (Scenario A01)</h2>
    <p>Compare <strong>Baseline A</strong> (unclarified, leaks Bob's submission #2 to Alice) vs. <strong>AskSecure D</strong> (enforces confirmed student-own / instructor-assigned rules, returns HTTP 403).</p>
  </div>
  <table>
    <thead><tr><th>ID</th><th>Owner</th><th>Course</th><th>Title</th><th>Live Authorization Probe (Acting as Alice)</th></tr></thead>
    <tbody>{''.join(rows_html)}</tbody>
  </table>
</body>
</html>"""
        self._send_html(200, page)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send_json(self, code: int, data: dict) -> None:
        raw = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, code: int, body: str) -> None:
        raw = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def serve_exhibition(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = HTTPServer((host, port), ExhibitionHandler)
    print(f"AskSecure Live Exhibition running at http://{host}:{port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
