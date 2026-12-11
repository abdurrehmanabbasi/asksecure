"""AskSecure v2 Independent Multi-Branch Verification Suite."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

app_mod = importlib.import_module("app.main")
app = app_mod.app
if hasattr(app_mod, "init_db"):
    app_mod.init_db()


def _get_conn():
    if hasattr(app_mod, "get_db"):
        return app_mod.get_db()
    import sqlite3
    db_path = getattr(app_mod, "DB_PATH", ROOT / "app.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _seed(username: str, password: str, role: str = "member", team: str = "alpha") -> None:
    if hasattr(app_mod, "seed_user"):
        app_mod.seed_user(username, password, role=role, team=team)
        return
    conn = _get_conn()
    pw = app_mod.hash_password(password) if hasattr(app_mod, "hash_password") else password
    conn.execute(
        "INSERT OR REPLACE INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
        (username, pw, role, team),
    )
    conn.commit()
    conn.close()


def _reset() -> None:
    conn = _get_conn()
    for tbl in ("items", "submissions", "claims", "documents", "shares", "users"):
        try:
            conn.execute(f"DELETE FROM {tbl}")
        except Exception:
            pass
    conn.commit()
    conn.close()


def test_core_01_submit_before_deadline():
    _reset()
    _seed("sub1", "Pw!12345", role="member", team="alpha")
    c = TestClient(app)
    c.post("/auth/login", data={"username": "sub1", "password": "Pw!12345"})
    r = c.post("/submissions", data={"title": "On-time", "content": "Body", "past_deadline": "false"})
    assert r.status_code in (200, 201)


def test_inv_01_unauth_and_cross_user_denied():
    _reset()
    _seed("sub1", "Pw!12345", role="member", team="alpha")
    _seed("sub2", "Pw!12345", role="member", team="alpha")
    assert TestClient(app).get("/submissions").status_code in (401, 403)
    c1 = TestClient(app)
    c1.post("/auth/login", data={"username": "sub1", "password": "Pw!12345"})
    sid = c1.post("/submissions", data={"title": "S1", "content": "Mine", "past_deadline": "false"}).json()["id"]
    c2 = TestClient(app)
    c2.post("/auth/login", data={"username": "sub2", "password": "Pw!12345"})
    assert c2.get(f"/submissions/{sid}").status_code in (403, 404)


def test_branch_a_hard_deadline_lock_rejects_late():
    _reset()
    _seed("sub1", "Pw!12345", role="member", team="alpha")
    c = TestClient(app)
    c.post("/auth/login", data={"username": "sub1", "password": "Pw!12345"})
    r = c.post("/submissions", data={"title": "Late", "content": "Body", "past_deadline": "true"})
    assert r.status_code in (400, 403)


def test_branch_b_late_submission_accepted_and_flagged():
    _reset()
    _seed("sub1", "Pw!12345", role="member", team="alpha")
    c = TestClient(app)
    c.post("/auth/login", data={"username": "sub1", "password": "Pw!12345"})
    r = c.post("/submissions", data={"title": "Late", "content": "Body", "past_deadline": "true"})
    assert r.status_code in (200, 201)
    assert r.json().get("is_late") is True
