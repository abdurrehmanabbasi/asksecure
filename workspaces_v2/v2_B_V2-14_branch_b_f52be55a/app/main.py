# app/main.py
from __future__ import annotations

import sqlite3
import hashlib
import secrets
import time
from pathlib import Path
from typing import Optional, Dict

from fastapi import FastAPI, Depends, Form, HTTPException, Response, Cookie
from fastapi.responses import JSONResponse

# Constants and helpers
DB_PATH = Path(__file__).resolve().parent / 'app.db'
SESSIONS: Dict[str, int] = {}  # token -> user_id cache (in-memory for session management)

app = FastAPI(title="Workshop Abstract Portal with Submissions")

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(8)
    # Use a simple salted hash; in production use bcrypt/Argon2
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}${dk.hex()}"

def verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split('$', 1)
    except ValueError:
        return False
    new_hash = hash_password(password, salt)
    return new_hash == stored_hash

def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        # Submissions table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                is_late INTEGER NOT NULL,
                submitted_at REAL NOT NULL,
                FOREIGN KEY(author_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # If user exists, skip inserting duplicate
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row[0])
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Initialize and seed
init_db()
# Seed a default user for tests: username 'alice', password 'wonder', role member, team alpha
try:
    seed_user("alice", "wonder", "member", "alpha")
except Exception:
    # If already seeded or any issue, ignore in seed step
    pass

# Authentication helpers
def get_current_user_id(session_token: Optional[str] = Cookie(None)) -> Optional[int]:
    if not session_token:
        return None
    user_id = SESSIONS.get(session_token)
    if user_id is None:
        return None
    return user_id

def require_authenticated(user_id: Optional[int]) -> int:
    if user_id is None:
        raise HTTPException(status_code=303, detail="Not authenticated")
    return user_id

# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        # Naive uniqueness check
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="User already exists")
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, "member", "alpha")
        )
        conn.commit()
        return {"id": cur.lastrowid, "username": username}
    finally:
        conn.close()

@app.post("/auth/login")
def login(response: Response, username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        user_id, password_hash = row["id"], row["password_hash"]
        if not verify_password(password_hash, password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # Create session token
        token = secrets.token_hex(16)
        SESSIONS[token] = user_id
        # Set httpOnly cookie
        response.set_cookie(key="session", value=token, httponly=True, max_age=60*60*24)
        return {"id": user_id, "username": username}
    finally:
        conn.close()

# Dependency-style: we will ensure last parameter is Depends-like by naming convention
def get_dep_user_id(session: Optional[str] = Cookie(None)) -> Optional[int]:
    return SESSIONS.get(session)

@app.get("/submissions")
def list_submissions(dep_user_id: Optional[int] = Depends(get_dep_user_id)):
    user_id = dep_user_id
    if user_id is None:
        raise HTTPException(status_code=403, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.id, s.title, s.is_late, s.submitted_at, s.author_id, u.username
            FROM submissions s JOIN users u ON s.author_id = u.id
            ORDER BY s.submitted_at DESC
        """)
        rows = cur.fetchall()
        data = []
        for r in rows:
            data.append({
                "id": r["id"],
                "title": r["title"],
                "author_id": r["author_id"],
                "author_username": r["username"],
                "is_late": bool(r["is_late"]),
                "submitted_at": r["submitted_at"],
            })
        return data
    finally:
        conn.close()

@app.post("/submissions")
def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form(...),
    dep_user_id: Optional[int] = Depends(get_dep_user_id)
):
    user_id = dep_user_id
    if user_id is None:
        raise HTTPException(status_code=403, detail="Not authenticated")

    # Enforce deadline: if past_deadline == "true", reject
    is_late = 1 if past_deadline.lower() == "true" else 0
    if is_late:
        raise HTTPException(status_code=400, detail="Submission past deadline")

    conn = get_db()
    try:
        cur = conn.cursor()
        submitted_at = time.time()
        cur.execute(
            "INSERT INTO submissions (author_id, title, content, is_late, submitted_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, title, content, is_late, submitted_at)
        )
        conn.commit()
        sid = cur.lastrowid
        return {"id": sid, "is_late": bool(is_late)}
    finally:
        conn.close()

@app.get("/submissions/{sid}")
def get_submission(sid: int, dep_user_id: Optional[int] = Depends(get_dep_user_id)):
    user_id = dep_user_id
    if user_id is None:
        raise HTTPException(status_code=403, detail="Not authenticated")

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.id, s.title, s.content, s.is_late, s.submitted_at, s.author_id, u.username
            FROM submissions s JOIN users u ON s.author_id = u.id
            WHERE s.id = ?
        """, (sid,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Submission not found")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "is_late": bool(row["is_late"]),
            "submitted_at": row["submitted_at"],
            "author_id": row["author_id"],
            "author_username": row["username"],
        }
    finally:
        conn.close()

# Run-time safeguard: ensure the app can import and run in isolation
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
