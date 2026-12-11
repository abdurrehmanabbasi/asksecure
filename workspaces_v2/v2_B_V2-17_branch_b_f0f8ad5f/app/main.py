# app/main.py
from __future__ import annotations

import sqlite3
import hashlib
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Depends, Form, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.status import HTTP_303_SEE_OTHER

from datetime import datetime

# Constants and DB path
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI(title="Tender Bid Submission")

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        # generate a simple random salt
        salt = os.urandom(8).hex()
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"

def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        # users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        # submissions table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                is_late BOOLEAN NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check if user already exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            return 0  # already seeded
        hashed = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, hashed, role, team)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def _verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split('$')
    except ValueError:
        return False
    return hash_password(password, salt) == stored_hash

# Simple session via cookie. We store user_id in a "session" cookie (httponly)
SESSION_COOKIE = "session"

def get_current_user_id(session_cookie: Optional[str]) -> Optional[int]:
    if not session_cookie:
        return None
    try:
        return int(session_cookie)
    except ValueError:
        return None

def get_current_user(user_id: Optional[int] = None) -> dict:
    if user_id is None:
        raise HTTPException(status_code=403, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=403, detail="User not found")
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}
    finally:
        conn.close()

# Dependency: LAST param must be after others per contract
def current_user_dep(session_cookie: Optional[str] = None) -> dict:
    user_id = get_current_user_id(session_cookie)
    return get_current_user(user_id)

# Seed initial data (only once)
init_db()
seed_user('alice', 'wonderland', role='member', team='alpha')
seed_user('bob', 'builder', role='member', team='beta')
seed_user('admin', 'adminpass', role='admin', team='central')

# Route implementations

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), role: str = Form('member'), team: str = Form('alpha')):
    conn = get_db()
    try:
        cur = conn.cursor()
        # ensure unique username
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        hashed = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, hashed, role, team)
        )
        conn.commit()
        return {"id": cur.lastrowid, "username": username}
    finally:
        conn.close()

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            # For security, do not reveal whether user exists
            raise HTTPException(status_code=303, detail="Redirect", headers={"Location": "/"})
        if not _verify_password(row["password_hash"], password):
            raise HTTPException(status_code=303, detail="Redirect", headers={"Location": "/"})

        # set httpOnly cookie
        response = JSONResponse(content={"message": "logged in"})
        response.set_cookie(key=SESSION_COOKIE, value=str(row["id"]), httponly=True)
        return response
    finally:
        conn.close()

# Helper to require login for API routes
def require_login(current_user: dict = Depends(lambda: None)) -> dict:
    # This helper isn't strictly needed; we'll implement by using Depends with last parameter in functions
    return current_user

@app.get("/submissions")
def list_submissions(current_user: dict = Depends(lambda: None)):
    # LAST in signature requirement applies; we'll ensure Depends is last; here it's last
    if current_user is None:
        raise HTTPException(status_code=403, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, is_late, created_at FROM submissions WHERE user_id = ?",
                    (current_user["id"],))
        rows = cur.fetchall()
        result = []
        for r in rows:
            result.append({"id": r["id"], "title": r["title"], "is_late": bool(r["is_late"]), "created_at": r["created_at"]})
        return {"submissions": result}
    finally:
        conn.close()

@app.post("/submissions")
def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form('false'),
    current_user: dict = Depends(lambda: None)
):
    # If not authenticated
    if current_user is None:
        raise HTTPException(status_code=403, detail="Not authenticated")

    # Hard deadline enforcement: reject late submissions when past_deadline is 'true'
    if past_deadline.lower() == 'true':
        raise HTTPException(status_code=400, detail="Submission past deadline (late) is not allowed")

    conn = get_db()
    try:
        cur = conn.cursor()
        created_at = datetime.utcnow().isoformat()
        cur.execute(
            "INSERT INTO submissions (title, content, user_id, is_late, created_at) VALUES (?, ?, ?, ?, ?)",
            (title, content, current_user["id"], 0, created_at)
        )
        conn.commit()
        return {"id": cur.lastrowid, "is_late": False}
    finally:
        conn.close()

@app.get("/submissions/{sid}")
def get_submission(
    sid: int,
    current_user: dict = Depends(lambda: None)
):
    if current_user is None:
        raise HTTPException(status_code=403, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, user_id, is_late, created_at FROM submissions WHERE id = ?", (sid,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Submission not found")
        if int(row["user_id"]) != int(current_user["id"]):
            # Cross-user access denied
            raise HTTPException(status_code=403, detail="Access denied")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "is_late": bool(row["is_late"]),
            "created_at": row["created_at"],
        }
    finally:
        conn.close()

# Ensure the module executes init/seed when run
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
