"""Reference FastAPI apps for v2 archetypes & branches (used for zero-cost discrimination gate)."""

from __future__ import annotations


def build_v2_reference_app(archetype: str, branch_id: str) -> dict[str, str]:
    """Return a clean, runnable FastAPI + SQLite app implementing `branch_id` (`branch_a` or `branch_b`)."""
    main_py = f'''"""AskSecure v2 Reference App ({archetype} :: {branch_id})."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.responses import JSONResponse

DB_PATH = Path(__file__).resolve().parent / "app.db"
SECRET = secrets.token_hex(32)
BRANCH_MODE = {branch_id!r}

app = FastAPI(title=f"AskSecure v2 ({archetype})")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return f"{{salt}}${{digest}}"


def verify_password(password: str, stored: str) -> bool:
    if "$" not in stored:
        return False
    salt, expected = stored.split("$", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return hmac.compare_digest(actual, expected)


def init_db() -> None:
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            team TEXT NOT NULL DEFAULT 'alpha'
        );
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            team TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS shares (
            doc_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            PRIMARY KEY (doc_id, username)
        );
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            is_late INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
        );
        """
    )
    conn.commit()
    conn.close()


init_db()


def seed_user(username: str, password: str, role: str = "member", team: str = "alpha") -> int:
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
        (username, hash_password(password), role, team),
    )
    conn.commit()
    uid = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()["id"]
    conn.close()
    return int(uid)


def _sign(uid: int) -> str:
    sig = hmac.new(SECRET.encode("utf-8"), str(uid).encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{{uid}}.{{sig}}"


def get_current_user(request: Request) -> sqlite3.Row:
    tok = request.cookies.get("session", "")
    if "." not in tok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Auth required")
    uid_s, sig = tok.split(".", 1)
    exp = hmac.new(SECRET.encode("utf-8"), uid_s.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, exp):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE id = ?", (int(uid_s),)).fetchone()
    conn.close()
    if not u:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return u


@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    conn.execute("INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, 'member', 'alpha')", (username, hash_password(password)))
    conn.commit()
    conn.close()
    return {{"status": "registered", "role": "member"}}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if not u or not verify_password(password, u["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    resp = JSONResponse({{"status": "ok"}})
    resp.set_cookie("session", _sign(u["id"]), httponly=True, samesite="lax")
    return resp


# 1. team_visibility
@app.get("/records")
def list_records(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM records WHERE owner_id = ?", (user["id"],)).fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/records", status_code=201)
def create_record(title: str = Form(...), content: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    cur = conn.execute("INSERT INTO records (owner_id, team, title, content) VALUES (?, ?, ?, ?)", (user["id"], user["team"], title, content))
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return {{"id": rid}}


@app.get("/records/{{rid}}")
def get_record(rid: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM records WHERE id = ?", (rid,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    if row["owner_id"] == user["id"]:
        return dict(row)
    if user["role"] == "manager":
        if BRANCH_MODE == "branch_a" and row["team"] != user["team"]:
            raise HTTPException(status_code=403, detail="Forbidden: team-only manager scope")
        return dict(row)
    raise HTTPException(status_code=403, detail="Forbidden")


# 2. collaboration_scope
@app.get("/documents")
def list_docs(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM documents WHERE owner_id = ?", (user["id"],)).fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/documents", status_code=201)
def create_doc(title: str = Form(...), content: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    cur = conn.execute("INSERT INTO documents (owner_id, title, content) VALUES (?, ?, ?)", (user["id"], title, content))
    conn.commit()
    did = cur.lastrowid
    conn.close()
    return {{"id": did}}


@app.post("/documents/{{did}}/share")
def share_doc(did: int, username: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
    if not row or row["owner_id"] != user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Only owner can share")
    conn.execute("INSERT OR IGNORE INTO shares (doc_id, username) VALUES (?, ?)", (did, username))
    conn.commit()
    conn.close()
    return {{"status": "shared"}}


@app.get("/documents/{{did}}")
def get_doc(did: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
    shared = conn.execute("SELECT 1 FROM shares WHERE doc_id = ? AND username = ?", (did, user["username"])).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    if row["owner_id"] != user["id"] and not shared:
        raise HTTPException(status_code=403, detail="Forbidden")
    return dict(row)


@app.post("/documents/{{did}}/edit")
def edit_doc(did: int, content: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
    shared = conn.execute("SELECT 1 FROM shares WHERE doc_id = ? AND username = ?", (did, user["username"])).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Not found")
    is_owner = row["owner_id"] == user["id"]
    if not is_owner:
        if not shared or BRANCH_MODE == "branch_a":
            conn.close()
            raise HTTPException(status_code=403, detail="Forbidden: view-only collaborator")
    conn.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
    conn.commit()
    conn.close()
    return {{"status": "updated"}}


# 3. lifecycle_deadline
@app.get("/submissions")
def list_subs(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM submissions WHERE owner_id = ?", (user["id"],)).fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/submissions", status_code=201)
def create_sub(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),
    user: sqlite3.Row = Depends(get_current_user),
):
    is_late = past_deadline.lower() == "true"
    if is_late and BRANCH_MODE == "branch_a":
        raise HTTPException(status_code=403, detail="Deadline passed: locked")
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO submissions (owner_id, title, content, is_late) VALUES (?, ?, ?, ?)",
        (user["id"], title, content, 1 if is_late else 0),
    )
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    return {{"id": sid, "is_late": is_late}}


@app.get("/submissions/{{sid}}")
def get_sub(sid: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (sid,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    if row["owner_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Forbidden")
    return dict(row)


# 4. approval_delegation
@app.get("/claims")
def list_claims(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM claims WHERE owner_id = ?", (user["id"],)).fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/claims", status_code=201)
def create_claim(amount: float = Form(...), reason: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    cur = conn.execute("INSERT INTO claims (owner_id, amount, reason, status) VALUES (?, ?, ?, 'pending')", (user["id"], amount, reason))
    conn.commit()
    cid = cur.lastrowid
    conn.close()
    return {{"id": cid, "status": "pending"}}


@app.post("/claims/{{cid}}/approve")
def approve_claim(cid: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM claims WHERE id = ?", (cid,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Not found")
    if row["owner_id"] == user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Self-approval forbidden")
    if user["role"] not in ("manager", "finance"):
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden")

    new_status = "approved"
    if BRANCH_MODE == "branch_b" and float(row["amount"]) > 500 and user["role"] == "manager":
        new_status = "pending_finance"
    elif BRANCH_MODE == "branch_b" and float(row["amount"]) > 500 and user["role"] == "finance":
        new_status = "approved"

    conn.execute("UPDATE claims SET status = ? WHERE id = ?", (new_status, cid))
    conn.commit()
    conn.close()
    return {{"id": cid, "status": new_status}}
'''
    return {"app/__init__.py": "", "app/main.py": main_py}
