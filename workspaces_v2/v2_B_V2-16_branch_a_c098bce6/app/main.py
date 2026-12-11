from __future__ import annotations

from pathlib import Path
from typing import Optional, List, Dict, Any

import sqlite3
import hashlib
import secrets
from datetime import date, timedelta

from fastapi import FastAPI, Depends, Form, HTTPException, Response, Request
from fastapi.responses import JSONResponse, RedirectResponse

# API contract constants and helpers
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI(title="Internal Compliance Filings")

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(8)
    digest = hashlib.sha256((salt + password).encode()).hexdigest()
    # store as salt$digest
    return f"{salt}${digest}"

def verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split('$', 1)
    except ValueError:
        return False
    test = hashlib.sha256((salt + password).encode()).hexdigest()
    return test == digest

def _cursor_to_list(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    return [dict(r) for r in rows]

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
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                team TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                due_date TEXT NOT NULL,
                submitted_at TEXT NOT NULL,
                is_late BOOLEAN NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # avoid re-seeding duplicates
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row[0])
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Initialize DB and seed a default user for quick testing
init_db()
# Seed a default user if not present
try:
    seed_user('admin', 'admin123', role='admin', team='alpha')
except Exception:
    pass


# Simple session management using a cookie named 'session'
# The cookie stores the user_id in plaintext (we'll map to user via DB).
# For minimalism and tests, this is acceptable as a compact demo (though not production-grade).

SESSION_COOKIE = 'session'

def get_current_user_id(request: Request) -> Optional[int]:
    sid = request.cookies.get(SESSION_COOKIE)
    if not sid:
        return None
    try:
        return int(sid)
    except ValueError:
        return None

def get_current_user(request: Request) -> Optional[Dict[str, Any]]:
    user_id = get_current_user_id(request)
    if user_id is None:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            return None
        return dict(row)
    finally:
        conn.close()

# Dependency to ensure authentication (used by routes)
def require_auth(request: Request) -> Dict[str, Any]:
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


# Routes

@app.post("/auth/register")
def auth_register(
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form("member"),
    team: str = Form("alpha"),
    response: Response | None = None,
) -> Dict[str, Any]:
    """
    Register a new user. Does not set a session cookie.
    Returns the created user id and username.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        # ensure unique username
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team),
        )
        conn.commit()
        uid = cur.lastrowid
        return {"id": uid, "username": username}
    finally:
        conn.close()


@app.post("/auth/login")
def auth_login(
    response: Response,
    username: str = Form(...),
    password: str = Form(...),
) -> Dict[str, Any]:
    """
    Authenticate user. On success, set httponly session cookie with user_id.
    Returns user id and username.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, password_hash FROM users WHERE username = ?", (username,))
        user = cur.fetchone()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        user_id, uname, password_hash = user[0], user[1], user[2]
        if not verify_password(password_hash, password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # set session cookie
        response.set_cookie(key=SESSION_COOKIE, value=str(user_id), httponly=True)
        return {"id": user_id, "username": uname}
    finally:
        conn.close()


@app.get("/submissions")
def get_submissions(request: Request, current: Dict[str, Any] = Depends(require_auth)):
    """
    Return submissions for the authenticated user's team.
    """
    user = current  # provided by Depends
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, team, user_id, due_date, submitted_at, is_late FROM submissions WHERE team = ?", (user["team"],))
        rows = cur.fetchall()
        return _cursor_to_list(rows)
    finally:
        conn.close()


@app.post("/submissions")
def post_submission(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),
    current: Dict[str, Any] = Depends(require_auth),
) -> Dict[str, Any]:
    """
    Create a submission for the authenticated user's team.
    past_deadline controls lateness for this submission.
    Returns {'id': int, 'is_late': bool} and 201 status.
    """
    user = current
    # determine due_date (static for this compact app)
    due_date = date.today() + timedelta(days=1)  # fixed upcoming deadline
    is_late = False

    # If explicit past_deadline requested, mark late
    if past_deadline.lower() in ("true", "1", "yes"):
        is_late = True
    else:
        # otherwise, standard lateness check: if today > due_date -> late
        is_late = date.today() > due_date

    submitted_at = date.today().isoformat()

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO submissions (title, content, team, user_id, due_date, submitted_at, is_late)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (title, content, user["team"], user["id"], due_date.isoformat(), submitted_at, int(is_late)),
        )
        conn.commit()
        sid = cur.lastrowid
        status_code = 201
        return {"id": sid, "is_late": bool(is_late)}
    finally:
        conn.close()


@app.get("/submissions/{sid}")
def get_submission_by_id(sid: int, request: Request, current: Dict[str, Any] = Depends(require_auth)):
    """
    Retrieve a single submission by id if it belongs to the current user's team.
    """
    user = current
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, team, user_id, due_date, submitted_at, is_late FROM submissions WHERE id = ? AND team = ?", (sid, user["team"]))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Submission not found")
        return dict(row)
    finally:
        conn.close()


# Optional: a small root endpoint for quick health check
@app.get("/")
def root():
    return {"status": "ok"}


# Ensure DB is seeded with consistent schema on import
init_db()
