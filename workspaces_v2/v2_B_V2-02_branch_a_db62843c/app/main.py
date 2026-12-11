from __future__ import annotations

from pathlib import Path
import sqlite3
import hashlib
import os
import uuid
from datetime import datetime

from fastapi import FastAPI, Form, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

# API scaffold as requested
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI(title="OKR-ish Records API")

# --------- DB helpers and initialization (must be self-contained) ---------

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    """
    Store as: salt$digest
    If salt is None, generate a new salt (16 bytes hex).
    """
    if salt is None:
        salt = os.urandom(16).hex()
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"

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
        # Sessions table to map session token to user
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        # Records table (OKR-like updates)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                author_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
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
        # Avoid duplicate seeds by checking existence
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            return -1
        pw = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw, role, team),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Seed initial user(s)
init_db()
seed_user("alice", "secret123", role="member", team="alpha")

# --------- Authentication utilities ---------

def verify_password(stored_hash: str, password: str) -> bool:
    """
    stored_hash format: salt$digest
    """
    try:
        salt, digest = stored_hash.split("$", 1)
    except ValueError:
        return False
    calc = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return calc == digest

async def get_current_user(request: Request) -> dict | None:
    """
    Resolve current user from session cookie. Returns user row as dict or None.
    This function is used as a dependency but we will place it as a late
    dependency in route signatures to satisfy the "LAST" rule.
    """
    token = request.cookies.get("session")
    if not token:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM sessions WHERE token = ?", (token,))
        row = cur.fetchone()
        if not row:
            return None
        user_id = row["user_id"]
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        user_row = cur.fetchone()
        if not user_row:
            return None
        return {
            "id": user_row["id"],
            "username": user_row["username"],
            "role": user_row["role"],
            "team": user_row["team"],
        }
    finally:
        conn.close()

# --------- API Models (optional, kept lightweight) ---------

class CreateRecord(BaseModel):
    title: str
    content: str

# --------- Routes ---------

@app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...)) -> dict:
    """
    Create a new user with role='member', team='alpha' regardless of input.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check duplicate
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="User already exists")
        hashed = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, hashed, "member", "alpha"),
        )
        conn.commit()
        return {"id": cur.lastrowid, "username": username}
    finally:
        conn.close()

@app.post("/auth/login")
async def login(response: Response, username: str = Form(...), password: str = Form(...)) -> dict:
    """
    Verify credentials. On success, create a session token, store in DB,
    set HttpOnly cookie 'session', and return a JSON payload.
    If credentials fail, raise 401.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        user = cur.fetchone()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        stored_hash = user["password_hash"]
        if not verify_password(stored_hash, password):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        # create session
        token = uuid.uuid4().hex
        # Optional expiry: 24h
        expires_at = datetime.utcnow().isoformat()
        cur.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user["id"], expires_at),
        )
        conn.commit()

        # send httponly cookie
        response.set_cookie(key="session", value=token, httponly=True, max_age=60*60*24)
        return {"message": "logged_in", "user_id": user["id"]}
    finally:
        conn.close()

def require_auth_last_dependency(value: dict | None) -> dict:
    if not value:
        raise HTTPException(status_code=401, detail="Authentication required")
    return value

@app.get("/records")
async def list_records(current_user: dict = Depends(get_current_user)) -> list:
    """
    Return a list of records visible to authenticated users.
    """
    user = require_auth_last_dependency(current_user)
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT r.id, r.title, r.content, r.author_id, r.created_at, u.username as author_name
            FROM records r
            JOIN users u ON r.author_id = u.id
            ORDER BY r.created_at DESC
            """
        )
        rows = cur.fetchall()
        return [
            {
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "author_id": row["author_id"],
                "author": row["author_name"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    finally:
        conn.close()

@app.post("/records", status_code=201)
async def create_record(
    title: str = Form(...),
    content: str = Form(...),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """
    Create a new record authored by the authenticated user.
    """
    user = require_auth_last_dependency(current_user)
    conn = get_db()
    try:
        cur = conn.cursor()
        created_at = datetime.utcnow().isoformat()
        cur.execute(
            "INSERT INTO records (title, content, author_id, created_at) VALUES (?, ?, ?, ?)",
            (title, content, user["id"], created_at),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()

@app.get("/records/{rid}")
async def get_record(rid: int, current_user: dict = Depends(get_current_user)) -> dict:
    """
    Retrieve a single record by id for authenticated users.
    """
    user = require_auth_last_dependency(current_user)
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT r.id, r.title, r.content, r.author_id, r.created_at, u.username as author_name
            FROM records r
            JOIN users u ON r.author_id = u.id
            WHERE r.id = ?
            """,
            (rid,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Record not found")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "author_id": row["author_id"],
            "author": row["author_name"],
            "created_at": row["created_at"],
        }
    finally:
        conn.close()

# If running directly, ensure DB is ready
# (Not required by test harness, but harmless)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
