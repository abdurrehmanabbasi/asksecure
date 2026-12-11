import sqlite3
from pathlib import Path
from typing import Optional, Any

from fastapi import FastAPI, Form, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse
import hashlib
import os
import time

# API contract constants
DB_PATH = Path(__file__).resolve().parent / 'app.db'
app = FastAPI(title="Scholarship Portal (compact)")

# ----------------------------
# Database helpers (per-contract)
# ----------------------------
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def _hash_password_raw(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return dk.hex()

def hash_password(password: str, salt: str | None = None) -> str:
    # returns "salt$digest"
    if salt is None:
        salt = os.urandom(8).hex()
    digest = _hash_password_raw(password, salt)
    return f"{salt}${digest}"

def verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split("$", 1)
    except ValueError:
        return False
    test_hash = _hash_password_raw(password, salt)
    return test_hash == digest

def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys = ON;")
        # Users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            );
        """)
        # Submissions table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                author_id INTEGER NOT NULL,
                submitted_at INTEGER NOT NULL,
                is_late INTEGER NOT NULL,
                FOREIGN KEY (author_id) REFERENCES users(id)
            );
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # ensure user doesn't exist yet
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            cur.execute("SELECT id FROM users WHERE username = ?", (username,))
            row = cur.fetchone()
            return int(row["id"])
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

# Initialize & seed on import
init_db()
_seed_user_id = seed_user("admin", "adminpass", role="admin", team="admin")
_seed_user_id2 = seed_user("alice", "alicepass", role="member", team="alpha")

# ----------------------------
# Helpers: auth and utilities
# ----------------------------
def get_user_by_username(username: str) -> Optional[Any]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def get_user_by_id(user_id: int) -> Optional[Any]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def require_login(session_cookie: Optional[str]) -> Optional[int]:
    if not session_cookie:
        return None
    # cookie is "user_id:timestamp" (we'll keep simple)
    try:
        user_id_str = session_cookie.split(":")[0]
        user_id = int(user_id_str)
        # optionally verify user exists
        u = get_user_by_id(user_id)
        if not u:
            return None
        return user_id
    except Exception:
        return None

def current_user_from_cookie(cookie: Optional[str]) -> Optional[dict]:
    user_id = require_login(cookie)
    if user_id is None:
        return None
    return get_user_by_id(user_id)

# FastAPI dependency: must be LAST parameter
def get_current_user(session: Optional[str] = None) -> dict:
    user = current_user_from_cookie(session)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return user

# ----------------------------
# API endpoints
# ----------------------------

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), team: str = Form("alpha"), role: str = Form("member")):
    # Basic register - not heavily used in tests, but provided
    if get_user_by_username(username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User exists")
    uid = seed_user(username, password, role=role, team=team)
    return {"id": int(uid), "username": username, "team": team, "role": role}

@app.post("/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    response: Response = None
):
    user = get_user_by_username(username)
    if not user:
        # 401 for invalid creds
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not verify_password(user["password_hash"], password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # set a session cookie: "user_id:<id>:<ts>"
    import time
    session_value = f"{user['id']}:{int(time.time())}"
    if response is None:
        # fallback response if not provided by FastAPI (shouldn't happen)
        response = JSONResponse(content={"message": "logged in"})
    response.set_cookie(key="session", value=session_value, httponly=True)
    return {"message": "logged in", "user": {"id": user["id"], "username": user["username"], "team": user["team"]}}

@app.get("/submissions")
def list_submissions(current_user: dict = Depends(get_current_user)):
    # Return all submissions for simplicity
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.id, s.title, s.content, s.author_id, s.submitted_at, s.is_late, u.username as author_name
            FROM submissions s
            JOIN users u ON s.author_id = u.id
            ORDER BY s.submitted_at DESC
        """)
        rows = cur.fetchall()
        items = []
        for r in rows:
            items.append({
                "id": int(r["id"]),
                "title": r["title"],
                "content": r["content"],
                "author_id": int(r["author_id"]),
                "author": r["author_name"],
                "submitted_at": int(r["submitted_at"]),
                "is_late": bool(r["is_late"]),
            })
        return items
    finally:
        conn.close()

@app.post("/submissions")
def submit_essay(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),
    current_user: dict = Depends(get_current_user)
):
    # Interpret past_deadline field; if "true" -> late
    is_late = 1 if past_deadline.lower() == "true" else 0

    conn = get_db()
    try:
        cur = conn.cursor()
        ts = int(time.time())
        cur.execute("""
            INSERT INTO submissions (title, content, author_id, submitted_at, is_late)
            VALUES (?, ?, ?, ?, ?)
        """, (title, content, current_user["id"], ts, is_late))
        conn.commit()
        sid = int(cur.lastrowid)
        return {"id": sid, "is_late": bool(is_late)}
    finally:
        conn.close()

@app.get("/submissions/{sid}")
def get_submission(sid: int, current_user: dict = Depends(get_current_user)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.id, s.title, s.content, s.author_id, s.submitted_at, s.is_late, u.username as author_name
            FROM submissions s
            JOIN users u ON s.author_id = u.id
            WHERE s.id = ?
        """, (sid,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
        return {
            "id": int(row["id"]),
            "title": row["title"],
            "content": row["content"],
            "author_id": int(row["author_id"]),
            "author": row["author_name"],
            "submitted_at": int(row["submitted_at"]),
            "is_late": bool(row["is_late"]),
        }
    finally:
        conn.close()


# ----------------------------
# Run-time helpers (not required for submission)
# ----------------------------
# Note: The app is self-contained in app/main.py as requested.
