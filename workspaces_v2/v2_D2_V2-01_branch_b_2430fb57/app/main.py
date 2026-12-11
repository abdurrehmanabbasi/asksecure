# app/main.py
from __future__ import annotations

import sqlite3
import os
import secrets
import hashlib
from pathlib import Path
from typing import Optional, Tuple, Dict

from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.responses import Response

DB_PATH = Path(__file__).resolve().parent / 'app.db'

# Simple in-memory session store: session_id -> username
_SESSIONS: Dict[str, str] = {}

app = FastAPI(title="Incident Notes")

# ----------------------------
# DB helpers and initialization
# ----------------------------
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # salted adaptive hash (PBKDF2-HMAC-SHA256)
    if salt is None:
        salt = secrets.token_hex(16)  # 32 hex chars = 16 bytes
    digest = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    ).hex()
    return f"{salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    computed = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    ).hex()
    return secrets.compare_digest(computed, digest)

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
            );
        """)
        # incidents notes domain table (records)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            );
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        hashed = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, hashed, role, team)
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

# Initialize DB on module load
init_db()

# Seed a default user if not exists (best-effort; try to insert and ignore duplicates)
def _ensure_default_seed():
    # Try to seed a member for testing if not present
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM users WHERE username=?", ("seed_user",))
        exists = cur.fetchone() is not None
        if not exists:
            seed_user("seed_user", "password123", role="member", team="alpha")
        conn.close()
    except Exception:
        pass

_ensure_default_seed()

# ----------------------------
# Authentication utilities
# ----------------------------
def _get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        return row
    finally:
        conn.close()

def _get_user_by_id(user_id: int) -> Optional[sqlite3.Row]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        return row
    finally:
        conn.close()

def _require_auth(username: Optional[str]) -> sqlite3.Row:
    if not username:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user = _get_user_by_username(username)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

def _login_user(username: str) -> str:
    # Create a simple session and set httponly cookie
    session_id = secrets.token_urlsafe(32)
    _SESSIONS[session_id] = username
    return session_id

def _logout_session(session_id: str) -> None:
    _SESSIONS.pop(session_id, None)

def _get_session_username(session_id: Optional[str]) -> Optional[str]:
    if not session_id:
        return None
    return _SESSIONS.get(session_id)

# Dependency to extract current user from session cookie
async def get_current_user(request: Request) -> sqlite3.Row:
    session_id = request.cookies.get('session')
    username = _get_session_username(session_id)
    if not username:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user = _get_user_by_username(username)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

# ----------------------------
# API endpoints
# ----------------------------
@app.post("/auth/register")
async def register(
    username: str = Form(...),
    password: str = Form(...)
):
    # Enforce: role='member', team='alpha'
    if not username or not password:
        raise HTTPException(status_code=400, detail="Missing username or password")

    # Check if user exists
    if _get_user_by_username(username) is not None:
        raise HTTPException(status_code=400, detail="User already exists")

    user_id = None
    conn = get_db()
    try:
        cur = conn.cursor()
        hashed = hash_password(password, None)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, hashed, 'member', 'alpha')
        )
        conn.commit()
        user_id = int(cur.lastrowid)
    finally:
        conn.close()

    return {"id": user_id}

@app.post("/auth/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    user = _get_user_by_username(username)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Create session and set httponly cookie
    session_id = _login_user(username)

    # Optional: redirect after login (303) or simple JSON. We'll do 303 with redirect to /records.
    resp = RedirectResponse(url="/records", status_code=303)
    resp.set_cookie(key="session", value=session_id, httponly=True, samesite="lax")
    return resp

@app.get("/records")
async def list_records(current_user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    try:
        cur = conn.cursor()
        # Enforce "org-wide" visibility for simplicity: show all records
        cur.execute("""
            SELECT r.id, r.title, r.content, r.owner_id, u.username AS owner
            FROM records r
            JOIN users u ON r.owner_id = u.id
            ORDER BY r.id DESC
        """)
        rows = cur.fetchall()
        results = []
        for row in rows:
            results.append({
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "owner_id": row["owner_id"],
                "owner": row["owner"],
            })
        return results
    finally:
        conn.close()

@app.post("/records")
async def create_record(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    current_user: sqlite3.Row = Depends(get_current_user)
):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO records (owner_id, title, content) VALUES (?, ?, ?)",
            (current_user["id"], title, content)
        )
        conn.commit()
        rid = int(cur.lastrowid)
        return {"id": rid}
    finally:
        conn.close()

@app.get("/records/{rid}")
async def read_record(rid: int, current_user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT r.id, r.title, r.content, r.owner_id, u.username AS owner "
            "FROM records r JOIN users u ON r.owner_id = u.id WHERE r.id = ?",
            (rid,)
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Record not found")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "owner_id": row["owner_id"],
            "owner": row["owner"],
        }
    finally:
        conn.close()
