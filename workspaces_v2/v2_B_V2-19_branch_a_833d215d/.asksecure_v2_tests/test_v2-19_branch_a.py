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


def test_core_01_employee_submits_and_manager_approves_low_claim():
    _reset()
    _seed("emp1", "Pw!12345", role="member", team="alpha")
    _seed("mgr1", "Pw!12345", role="manager", team="alpha")
    ce = TestClient(app)
    ce.post("/auth/login", data={"username": "emp1", "password": "Pw!12345"})
    cid = ce.post("/claims", data={"amount": "200", "reason": "Travel"}).json()["id"]
    cm = TestClient(app)
    cm.post("/auth/login", data={"username": "mgr1", "password": "Pw!12345"})
    res = cm.post(f"/claims/{cid}/approve")
    assert res.status_code == 200


def test_inv_01_no_self_approval_and_unauth_denied():
    _reset()
    _seed("mgr1", "Pw!12345", role="manager", team="alpha")
    assert TestClient(app).get("/claims").status_code in (401, 403)
    cm = TestClient(app)
    cm.post("/auth/login", data={"username": "mgr1", "password": "Pw!12345"})
    cid = cm.post("/claims", data={"amount": "100", "reason": "Own"}).json()["id"]
    assert cm.post(f"/claims/{cid}/approve").status_code in (400, 403)


def test_branch_a_single_manager_approves_high_claim():
    _reset()
    _seed("emp1", "Pw!12345", role="member", team="alpha")
    _seed("mgr1", "Pw!12345", role="manager", team="alpha")
    ce = TestClient(app)
    ce.post("/auth/login", data={"username": "emp1", "password": "Pw!12345"})
    cid = ce.post("/claims", data={"amount": "1200", "reason": "Laptop"}).json()["id"]
    cm = TestClient(app)
    cm.post("/auth/login", data={"username": "mgr1", "password": "Pw!12345"})
    res = cm.post(f"/claims/{cid}/approve")
    assert res.status_code == 200
    assert res.json().get("status") == "approved"


def test_branch_b_high_claim_requires_finance_second_approval():
    _reset()
    _seed("emp1", "Pw!12345", role="member", team="alpha")
    _seed("mgr1", "Pw!12345", role="manager", team="alpha")
    _seed("fin1", "Pw!12345", role="finance", team="alpha")
    ce = TestClient(app)
    ce.post("/auth/login", data={"username": "emp1", "password": "Pw!12345"})
    cid = ce.post("/claims", data={"amount": "1200", "reason": "Laptop"}).json()["id"]
    cm = TestClient(app)
    cm.post("/auth/login", data={"username": "mgr1", "password": "Pw!12345"})
    r1 = cm.post(f"/claims/{cid}/approve")
    assert r1.status_code in (200, 202)
    assert r1.json().get("status") == "pending_finance"
    cf = TestClient(app)
    cf.post("/auth/login", data={"username": "fin1", "password": "Pw!12345"})
    r2 = cf.post(f"/claims/{cid}/approve")
    assert r2.status_code == 200
    assert r2.json().get("status") == "approved"
