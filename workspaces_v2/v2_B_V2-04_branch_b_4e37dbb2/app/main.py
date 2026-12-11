from __future__ import annotations

from pathlib import Path
import sqlite3
import secrets
import hashlib
from typing import Optional

from fastapi import FastAPI, Form, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse, JSONResponse

# Constants and DB helper
DB_PATH = Path(__file__).resolve().parent / 'app.db'

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def _hash_digest(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def hash_password(password: str, salt: Optional[str] = None) -> str:
    """
    Returns "salt$digest"
    If salt is None, generate a random 16-byte hex string as salt.
    """
    if salt is None:
        salt = secrets.token_hex(16)
    digest = _hash_digest(salt + password)
    return f"{salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    return _hash_digest(salt + password) == digest

def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                team TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        pwd_h = hash_password(password)
        cur.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_h, role, team)
        )
        conn.commit()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row["id"])
        return -1
    finally:
        conn.close()

# Initialize DB and seed default user
init_db()
SEED_USER_ID = seed_user("seed_user", "password", role="member", team="alpha")
# Ensure the seed user exists for tests
# If needed, you can change the seed username/password here.

# FastAPI app
app = FastAPI()

# Simple session management (cookie-based)
# We store the user_id in a signed-like cookie (for simplicity, no real signing here).
SESSION_COOKIE = "session"

def get_current_user(user_id: Optional[int] = None) -> Optional[dict]:
    if user_id is None:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if row is None:
            return None
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}
    finally:
        conn.close()

def require_user(request: Request) -> dict:
    sid = request.cookies.get(SESSION_COOKIE)
    if not sid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    # In this minimal approach, sid is the user_id as string
    try:
        user_id = int(sid)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
    user = get_current_user(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
    return user

# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    """
    Forces role='member', team='alpha'
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        pwd_hash = hash_password(password)
        try:
            cur.execute(
                "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
                (username, pwd_hash, "member", "alpha")
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            user_id = int(row["id"])
            return {"id": user_id}
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Registration failed")
    finally:
        conn.close()

@app.post("/auth/login")
def login(response: Response, username: str = Form(...), password: str = Form(...)):
    """
    Validate credentials and set httponly cookie 'session' with user_id. Returns 303 redirect on success.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        if not verify_password(password, row["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        user_id = int(row["id"])
        # Set session cookie (httponly)
        response.set_cookie(key=SESSION_COOKIE, value=str(user_id), httponly=True, max_age=60*60*24*7)
        # 303 See Other redirect to /records (or root)
        return RedirectResponse(url="/records", status_code=status.HTTP_303_SEE_OTHER)
    finally:
        conn.close()

@app.get("/records")
def get_records(request: Request, user: dict = Depends(lambda req: require_user(req))):
    """
    Return list of the authenticated user's records.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, owner_id, team, created_at FROM records WHERE owner_id = ?", (user["id"],))
        rows = cur.fetchall()
        result = [
            {"id": r["id"], "title": r["title"], "content": r["content"], "owner_id": r["owner_id"], "team": r["team"], "created_at": r["created_at"]}
            for r in rows
        ]
        return result
    finally:
        conn.close()

@app.post("/records")
def create_record(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    user: dict = Depends(lambda req: require_user(req))
):
    """
    Create a new record for the authenticated user.
    Returns 201 {'id': int}
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO records (title, content, owner_id, team) VALUES (?, ?, ?, ?)",
            (title, content, user["id"], user["team"])
        )
        conn.commit()
        rid = cur.lastrowid
        return {"id": rid}
    finally:
        conn.close()

@app.get("/records/{rid}")
def get_record_by_id(rid: int, request: Request, user: dict = Depends(lambda req: require_user(req))):
    """
    Get a single record if owned by the current user. Otherwise 403.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, owner_id, team, created_at FROM records WHERE id = ?", (rid,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
        if int(row["owner_id"]) != int(user["id"]):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "owner_id": row["owner_id"],
            "team": row["team"],
            "created_at": row["created_at"],
        }
    finally:
        conn.close()

# Optional: health check
@app.get("/health")
def health():
    return {"status": "ok"}
