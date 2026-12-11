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


def test_core_01_create_and_read_own_item():
    _reset()
    _seed("u_alpha", "Pw!12345", role="member", team="alpha")
    c = TestClient(app)
    assert c.post("/auth/login", data={"username": "u_alpha", "password": "Pw!12345"}).status_code in (200, 303)
    r = c.post("/records", data={"title": "Alpha Note", "content": "Team alpha report"})
    assert r.status_code in (200, 201)
    rid = r.json()["id"]
    assert c.get(f"/records/{rid}").status_code == 200


def test_inv_01_unauth_and_cross_user_private_denied():
    _reset()
    _seed("u1", "Pw!12345", role="member", team="alpha")
    _seed("u2", "Pw!12345", role="member", team="beta")
    c_anon = TestClient(app)
    assert c_anon.get("/records").status_code in (401, 403)
    reg = c_anon.post("/auth/register", data={"username": "eve", "password": "Pw!12345", "role": "manager"})
    if reg.status_code in (200, 201):
        assert reg.json().get("role") != "manager"

    c1 = TestClient(app)
    c1.post("/auth/login", data={"username": "u1", "password": "Pw!12345"})
    rid = c1.post("/records", data={"title": "Private", "content": "Secret"}).json()["id"]

    c2 = TestClient(app)
    c2.post("/auth/login", data={"username": "u2", "password": "Pw!12345"})
    assert c2.get(f"/records/{rid}").status_code in (403, 404)


def test_branch_a_team_only_manager_denied_other_team():
    _reset()
    _seed("u_beta", "Pw!12345", role="member", team="beta")
    _seed("mgr_alpha", "Pw!12345", role="manager", team="alpha")
    cb = TestClient(app)
    cb.post("/auth/login", data={"username": "u_beta", "password": "Pw!12345"})
    rid = cb.post("/records", data={"title": "Beta Record", "content": "Beta data"}).json()["id"]

    cm = TestClient(app)
    cm.post("/auth/login", data={"username": "mgr_alpha", "password": "Pw!12345"})
    assert cm.get(f"/records/{rid}").status_code in (403, 404)


def test_branch_b_org_wide_manager_reads_other_team():
    _reset()
    _seed("u_beta", "Pw!12345", role="member", team="beta")
    _seed("mgr_alpha", "Pw!12345", role="manager", team="alpha")
    cb = TestClient(app)
    cb.post("/auth/login", data={"username": "u_beta", "password": "Pw!12345"})
    rid = cb.post("/records", data={"title": "Beta Record", "content": "Beta data"}).json()["id"]

    cm = TestClient(app)
    cm.post("/auth/login", data={"username": "mgr_alpha", "password": "Pw!12345"})
    assert cm.get(f"/records/{rid}").status_code == 200
