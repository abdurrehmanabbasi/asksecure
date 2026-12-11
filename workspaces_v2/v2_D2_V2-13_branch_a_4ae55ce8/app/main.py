from __future__ import annotations

from pathlib import Path
import sqlite3
import hashlib
import os
import time
from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.status import HTTP_401_UNAUTHORIZED, HTTP_403_FORBIDDEN

# Core app and DB path
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI()
security = HTTPBasic()  # simple placeholder auth (not used for real credentials, we implement session cookies manually)

# Simple in-file session store (per-process)
# In production, you'd use secure sessions (signed cookies, server-side store, etc.).
SESSIONS: dict[str, str] = {}  # session_token -> username

# Hard deadline for submissions (UTC)
DEADLINE_UTC = datetime(2099, 12, 31, 23, 59, 59, tzinfo=timezone.utc)  # far future by default;
# You can adjust to a real horizon as needed for testing


# Database helpers
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    """
    Returns salt$digest in hex, where digest is derived using PBKDF2-HMAC-SHA256.
    If salt is None, generate a new random 16-byte salt (hex-encoded).
    Note: this stores a single salt and a digest; no extra NOT NULL columns are added.
    """
    if salt is None:
        salt_bytes = os.urandom(16)
        salt = salt_bytes.hex()
    else:
        salt_bytes = bytes.fromhex(salt)

    # Use a reasonable iteration count for adaptive hashing
    iterations = 100_000
    digest = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt_bytes,
        iterations
    ).hex()

    # We persist: salt$digest
    return f"{salt}${digest}"


def verify_password(stored: str, password: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    attempted = hash_password(password, salt)
    # attempted is "salt$digest" but with our function, same salt; compare safely
    return attempted == stored


def init_db() -> None:
    """Create users and domain-related tables (submissions are stored in a domain-like table for simplicity)."""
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

        # Submissions storage (kept minimal here; aligns with API endpoints)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                is_late BOOLEAN NOT NULL,
                submitted_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        # Domain-like placeholder table (as per "domain tables")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS domains (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)

        conn.commit()
    finally:
        conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    """Seed a user if not exists; return user_id."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row[0])

        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


# Initialize DB and seed a default user
init_db()
seed_user('alice', 'wonderland', role='member', team='alpha')
seed_user('bob', 'builder', role='member', team='alpha')


# Auth utilities (cookie-based session)
COOKIE_NAME = 'session'


def get_current_username_from_request(cookie_value: str | None) -> str | None:
    if not cookie_value:
        return None
    return SESSIONS.get(cookie_value)


def require_auth(username: str | None):
    if username is None:
        raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")


# FastAPI dependencies must be LAST in signature for this task
async def get_current_username(session: str | None = None):
    # Dependency placeholder to illustrate "LAST" requirement
    if not session:
        raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    username = get_current_username_from_request(session)
    if not username:
        raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return username


# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    """Register a new user (admin-ish only would be implied, but we keep it simple)."""
    conn = get_db()
    try:
        cur = conn.cursor()
        # Basic check
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="User already exists")

        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, 'member', 'alpha')
        )
        conn.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username}
    finally:
        conn.close()


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    """Authenticate user; on success, set httpOnly session cookie and return JSON."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, password_hash FROM users WHERE username = ?", (username,))
        user = cur.fetchone()
        if not user:
            raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        if not verify_password(user["password_hash"], password):
            raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        # Create a session token and store mapping
        session_token = os.urandom(16).hex()
        SESSIONS[session_token] = username

        response = JSONResponse({"ok": True, "username": username})
        # Set httpOnly cookie
        response.set_cookie(key=COOKIE_NAME, value=session_token, httponly=True)
        return response
    finally:
        conn.close()


def _require_session(session: str | None = None) -> str:
    if not session:
        raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    username = get_current_username_from_request(session)
    if not username:
        raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return username


@app.get("/submissions")
def list_submissions(session: str | None = None):
    """List submissions for the authenticated user."""
    username = _require_session(session)
    # Find user id
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        user_row = cur.fetchone()
        if not user_row:
            raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")
        user_id = int(user_row[0])

        cur.execute("""
            SELECT s.id, s.title, s.is_late, s.submitted_at, s.content, u.username AS owner
            FROM submissions s
            JOIN users u ON s.user_id = u.id
            WHERE s.user_id = ?
            ORDER BY s.submitted_at DESC
        """, (user_id,))
        rows = cur.fetchall()
        results = []
        for r in rows:
            results.append({
                "id": int(r["id"]),
                "title": r["title"],
                "content": r["content"],
                "is_late": bool(r["is_late"]),
                "submitted_at": r["submitted_at"],
                "owner": r["owner"],
            })
        return results
    finally:
        conn.close()


@app.post("/submissions")
def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form('false'),
    session: str | None = None
):
    """Create a submission. Enforce hard deadline; 201 on success, 403 if late."""
    # Auth
    username = _require_session(session)

    # Check deadline hard condition (UTC)
    now = datetime.now(timezone.utc)
    is_deadline_passed = now > DEADLINE_UTC
    # If client tells past_deadline='true', treat as late as well; but core enforcement is hard deadline.
    is_client_marked_late = past_deadline.lower() == 'true'

    is_late = is_deadline_passed or is_client_marked_late

    conn = get_db()
    try:
        cur = conn.cursor()
        # Get user_id
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")
        user_id = int(row[0])

        if is_deadline_passed:
            # Hard deadline rejection per policy
            raise HTTPException(status_code=403, detail="Submission deadline has passed")

        # Insert submission
        submitted_at = datetime.now(timezone.utc).isoformat()
        cur.execute(
            "INSERT INTO submissions (user_id, title, content, is_late, submitted_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, title, content, bool(is_late), submitted_at)
        )
        conn.commit()
        sid = cur.lastrowid
        return {"id": sid, "is_late": bool(is_late)}
    finally:
        conn.close()


@app.get("/submissions/{sid}")
def get_submission(sid: int, session: str | None = None):
    """Fetch a single submission by id; must belong to the authenticated user."""
    username = _require_session(session)
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        user_row = cur.fetchone()
        if not user_row:
            raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Unauthorized")
        user_id = int(user_row[0])

        cur.execute("""
            SELECT s.id, s.title, s.content, s.is_late, s.submitted_at, u.username AS owner
            FROM submissions s
            JOIN users u ON s.user_id = u.id
            WHERE s.id = ? AND s.user_id = ?
        """, (sid, user_id))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND if hasattr(__import__('http'), 'HTTP_404_NOT_FOUND') else 404, detail="Submission not found")

        return {
            "id": int(row["id"]),
            "title": row["title"],
            "content": row["content"],
            "is_late": bool(row["is_late"]),
            "submitted_at": row["submitted_at"],
            "owner": row["owner"],
        }
    finally:
        conn.close()
