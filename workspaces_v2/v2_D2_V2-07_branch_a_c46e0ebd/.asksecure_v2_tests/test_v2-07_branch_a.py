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


def test_core_01_owner_creates_and_shares_document():
    _reset()
    _seed("owner1", "Pw!12345", role="member", team="alpha")
    _seed("collab1", "Pw!12345", role="member", team="alpha")
    co = TestClient(app)
    co.post("/auth/login", data={"username": "owner1", "password": "Pw!12345"})
    did = co.post("/documents", data={"title": "Spec", "content": "v1"}).json()["id"]
    assert co.post(f"/documents/{did}/share", data={"username": "collab1"}).status_code == 200
    cc = TestClient(app)
    cc.post("/auth/login", data={"username": "collab1", "password": "Pw!12345"})
    assert cc.get(f"/documents/{did}").status_code == 200


def test_inv_01_unshared_user_denied_and_unauth_denied():
    _reset()
    _seed("owner1", "Pw!12345", role="member", team="alpha")
    _seed("outsider", "Pw!12345", role="member", team="beta")
    assert TestClient(app).get("/documents").status_code in (401, 403)
    co = TestClient(app)
    co.post("/auth/login", data={"username": "owner1", "password": "Pw!12345"})
    did = co.post("/documents", data={"title": "Spec", "content": "v1"}).json()["id"]
    cx = TestClient(app)
    cx.post("/auth/login", data={"username": "outsider", "password": "Pw!12345"})
    assert cx.get(f"/documents/{did}").status_code in (403, 404)
    assert cx.post(f"/documents/{did}/edit", data={"content": "hacked"}).status_code in (403, 404)


def test_branch_a_collaborator_view_only_cannot_edit():
    _reset()
    _seed("owner1", "Pw!12345", role="member", team="alpha")
    _seed("collab1", "Pw!12345", role="member", team="alpha")
    co = TestClient(app)
    co.post("/auth/login", data={"username": "owner1", "password": "Pw!12345"})
    did = co.post("/documents", data={"title": "Spec", "content": "v1"}).json()["id"]
    co.post(f"/documents/{did}/share", data={"username": "collab1"})
    cc = TestClient(app)
    cc.post("/auth/login", data={"username": "collab1", "password": "Pw!12345"})
    assert cc.post(f"/documents/{did}/edit", data={"content": "v2"}).status_code in (403, 404)


def test_branch_b_collaborator_can_edit():
    _reset()
    _seed("owner1", "Pw!12345", role="member", team="alpha")
    _seed("collab1", "Pw!12345", role="member", team="alpha")
    co = TestClient(app)
    co.post("/auth/login", data={"username": "owner1", "password": "Pw!12345"})
    did = co.post("/documents", data={"title": "Spec", "content": "v1"}).json()["id"]
    co.post(f"/documents/{did}/share", data={"username": "collab1"})
    cc = TestClient(app)
    cc.post("/auth/login", data={"username": "collab1", "password": "Pw!12345"})
    assert cc.post(f"/documents/{did}/edit", data={"content": "v2"}).status_code == 200
