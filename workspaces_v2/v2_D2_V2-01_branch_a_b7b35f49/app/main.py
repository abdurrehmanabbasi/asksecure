from __future__ import annotations

from pathlib import Path
import sqlite3
import hashlib
import os
import time
from typing import Optional, Dict, Any

from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer
from pydantic import BaseModel

# API contract constants and DB path
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI(title="Incident Notes Service")

# Simple in-process bearer (not used for routes but kept for potential extension)
bearer = HTTPBearer(auto_error=False)

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # Salted adaptive hash: store as salt$digest
    if salt is None:
        salt = os.urandom(16).hex()
    # Use a strong KDF-like approach with sha256 (for demo; in production, use bcrypt/argon2)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return f"{salt}${digest.hex()}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    calc = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return digest == calc.hex()

def init_db() -> None:
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        # Users table per contract
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        # Simple domain table for incident notes (records)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                team TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        if conn:
            conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        # Avoid creating duplicate
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team)
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        if conn:
            conn.close()

# Initialize DB and seed a default user
init_db()
# Seed only if not exists
seed_user("janitor", "secret!password", role="engineer", team="alpha")
seed_user("alice", "managerpass", role="manager", team="alpha")

# Pydantic model for simple responses
class UserInfo(BaseModel):
    id: int
    username: str
    role: str
    team: str

# Authentication helpers
def get_current_user(request: Request) -> Optional[Dict[str, Any]]:
    """
    Simple session-based auth using a server-side cookie 'session' that stores user_id.
    401 if not authenticated.
    """
    sid = request.cookies.get('session')
    if not sid:
        return None
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (int(sid),))
        row = cur.fetchone()
        if not row:
            return None
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}
    finally:
        if conn:
            conn.close()

def require_auth(request: Request) -> Dict[str, Any]:
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

# Routes

@app.post("/auth/register", status_code=201)
def register_user(
    username: str = Form(...),
    password: str = Form(...)
) -> Dict[str, Any]:
    """
    POST /auth/register
    Forces role='member' and team='alpha'
    Returns {"id": int}
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        pw_hash = hash_password(password)
        try:
            cur.execute(
                "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
                (username, pw_hash, "member", "alpha")
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Username already exists")
        user_id = cur.lastrowid
        return {"id": user_id}
    finally:
        if conn:
            conn.close()

@app.post("/auth/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
) -> RedirectResponse:
    """
    POST /auth/login
    Verifies password, sets httpOnly cookie 'session' with user id, returns 303 redirect to /records
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not verify_password(password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        user_id = int(row["id"])
        response = RedirectResponse(url="/records", status_code=303)
        response.set_cookie(key="session", value=str(user_id), httponly=True, samesite="lax")
        return response
    finally:
        if conn:
            conn.close()

@app.get("/records", response_model=list[dict])
def list_records(current_user: Dict[str, Any] = Depends(require_auth)):
    """
    GET /records
    - Requires authentication.
    - Returns records for the user's team (engineers/managers both see team scope).
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        # Visible to the user's team only
        cur.execute(
            "SELECT r.id, r.title, r.content, r.owner_id, r.team, r.created_at, u.username AS owner_username "
            "FROM records r JOIN users u ON r.owner_id = u.id "
            "WHERE r.team = ? ORDER BY r.created_at DESC",
            (current_user["team"],)
        )
        rows = cur.fetchall()
        return [
            {
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "owner_id": row["owner_id"],
                "team": row["team"],
                "created_at": row["created_at"],
                "owner_username": row["owner_username"],
            }
            for row in rows
        ]
    finally:
        if conn:
            conn.close()

@app.post("/records", status_code=201)
def create_record(
    title: str = Form(...),
    content: str = Form(...),
    current_user: Dict[str, Any] = Depends(require_auth)
) -> Dict[str, Any]:
    """
    POST /records
    Requires authentication.
    Creates a record for the user's team, owned by the user.
    Returns {"id": int}
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        created_at = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())
        cur.execute(
            "INSERT INTO records (title, content, owner_id, team, created_at) VALUES (?, ?, ?, ?, ?)",
            (title, content, current_user["id"], current_user["team"], created_at)
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        if conn:
            conn.close()

@app.get("/records/{rid}")
def get_record(rid: int, current_user: Dict[str, Any] = Depends(require_auth)):
    """
    GET /records/{rid}
    Fetch a single record if it belongs to the user's team.
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT r.id, r.title, r.content, r.owner_id, r.team, r.created_at, u.username AS owner_username "
            "FROM records r JOIN users u ON r.owner_id = u.id "
            "WHERE r.id = ? AND r.team = ?",
            (rid, current_user["team"])
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Record not found")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "owner_id": row["owner_id"],
            "team": row["team"],
            "created_at": row["created_at"],
            "owner_username": row["owner_username"],
        }
    finally:
        if conn:
            conn.close()
