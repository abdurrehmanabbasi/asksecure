"""Branch-discriminating pytest + FastAPI TestClient (HTTPX) suites for AskSecure v2."""

from __future__ import annotations

from asksecure.v2.schemas_v2 import ScenarioV2


def generate_v2_pytest_source(scenario: ScenarioV2, branch_id: str) -> str:
    """Generate independent tests with core, invariant, selected-branch, and opposite-branch checks."""
    arch = scenario.archetype
    header = '''"""AskSecure v2 Independent Multi-Branch Verification Suite."""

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
'''

    if arch == "team_visibility":
        body = '''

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
'''
    elif arch == "collaboration_scope":
        body = '''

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
'''
    elif arch == "lifecycle_deadline":
        body = '''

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
'''
    else:  # approval_delegation
        body = '''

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
'''

    return header + body
