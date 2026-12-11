from pathlib import Path
import sqlite3
from datetime import datetime, timedelta
from typing import Optional

from fastapi import FastAPI, Depends, Form, HTTPException, Response
from fastapi.security import HTTPOnlyCookies
from starlette.status import HTTP_303_SEE_OTHER
from pydantic import BaseModel

# API contract constants and helpers
DB_PATH = Path(__file__).resolve().parent / 'app.db'
DEADLINE_LATE_ALLOWED_SECONDS = 60  # tender deadline window for demo

app = FastAPI()
cookie_jar = HTTPOnlyCookies()

# 1) DB helpers and schema initialization (exact names per contract)
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # Simple salted hash: salt$digest (not secure for production)
    if salt is None:
        salt = datetime.utcnow().isoformat()
    import hashlib
    digest = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${digest}"

def init_db() -> None:
    conn = get_db()
    cur = conn.cursor()
    try:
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
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                submitted_at TEXT NOT NULL,
                is_late BOOLEAN NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        cur.close()
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    cur = conn.cursor()
    try:
        # Check if user exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team),
        )
        conn.commit()
        user_id = cur.lastrowid
        return user_id
    finally:
        cur.close()
        conn.close()

def _current_user_from_session(session_id: Optional[str]):
    if not session_id:
        return None
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (session_id,))
        row = cur.fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "role": row["role"],
            "team": row["team"],
        }
    finally:
        cur.close()
        conn.close()

# Seed initial DB and user
init_db()
seed_user("alice", "password123", role="member", team="alpha")

# Simple in-app deadline: tender deadline relative to app start
APP_START = datetime.utcnow()
TENDER_DEADLINE = APP_START + timedelta(seconds=DEADLINE_LATE_ALLOWED_SECONDS)

# 2) Dependency to extract current user from session cookie
def get_current_user(session: Optional[str] = Depends(lambda: None)):
    # This function will be overridden by FastAPI dependency injection below
    return None

# We'll implement a lightweight dependency via function factory so we can register in routes
def auth_dependency():
    # This is a placeholder to satisfy "ALWAYS put Depends(...) LAST" guidance in route signatures.
    return None

# 3) Models (response shapes)
class SubmissionInfo(BaseModel):
    id: int
    is_late: bool

# 4) Route helpers
def login_session_set(resp: Response, user_id: int):
    # store user id in a httpOnly cookie named 'session'
    resp.set_cookie(key="session", value=str(user_id), httponly=True)

def login_session_get(session_cookie: Optional[str]) -> Optional[int]:
    if session_cookie is None:
        return None
    try:
        return int(session_cookie)
    except ValueError:
        return None

# 5) Seeded in-memory "current_user" helper used by endpoints
def get_user_from_request(session: Optional[str]) -> Optional[dict]:
    return _current_user_from_session(session)

# 6) Routes

# POST /auth/register
@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
    response: Response = Depends(lambda: None),
    _dep: None = Depends(auth_dependency),  # LAST in signature per rule
):
    # Basic registration flow
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="User exists")
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, "member", "alpha"),
        )
        conn.commit()
        user_id = cur.lastrowid
        login_session_set(resp=response, user_id=user_id)  # type: ignore[arg-type]
        return {"id": user_id, "username": username}
    finally:
        cur.close()
        conn.close()

# POST /auth/login
@app.post("/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    response: Response = Depends(lambda: None),
    _dep: None = Depends(auth_dependency),
):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # verify password
        stored = row["password_hash"]
        try:
            salt, digest = stored.split("$", 1)
        except ValueError:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        import hashlib
        if hashlib.sha256((salt + password).encode()).hexdigest() != digest:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # success: set session cookie
        login_session_set(resp=response, user_id=int(row["id"]))  # type: ignore[arg-type]
        return {"id": int(row["id"])}
    finally:
        cur.close()
        conn.close()

# Helper to require authentication
def require_auth(session: Optional[str]) -> dict:
    user = get_user_from_request(session)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

# GET /submissions
@app.get("/submissions")
def list_submissions(session: Optional[str] = Depends(lambda: None)):
    # Only authenticated users can see submissions
    user = require_auth(session)
    conn = get_db()
    cur = conn.cursor()
    try:
        # For simplicity, show all submissions (could scope by team/user)
        cur.execute("""
            SELECT s.id, s.title, s.content, s.submitted_at, s.is_late, s.user_id,
                   u.username
            FROM submissions s
            JOIN users u ON s.user_id = u.id
            """)
        results = []
        for row in cur.fetchall():
            results.append({
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "submitted_at": row["submitted_at"],
                "is_late": bool(row["is_late"]),
                "user_id": row["user_id"],
                "username": row["username"],
            })
        return results
    finally:
        cur.close()
        conn.close()

# POST /submissions
@app.post("/submissions")
def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),
    session: Optional[str] = Depends(lambda: None),
    _dep: None = Depends(auth_dependency),
):
    user = require_auth(session)
    # Determine lateness (demo logic)
    now = datetime.utcnow()
    is_late = False
    if past_deadline.lower() == "true":
        is_late = True
    elif now > TENDER_DEADLINE:
        is_late = True  # after deadline: late

    conn = get_db()
    cur = conn.cursor()
    try:
        submitted_at = now.isoformat()
        cur.execute(
            "INSERT INTO submissions (user_id, title, content, submitted_at, is_late) VALUES (?, ?, ?, ?, ?)",
            (user["id"], title, content, submitted_at, int(is_late)),
        )
        conn.commit()
        sid = cur.lastrowid
        return {"id": sid, "is_late": bool(is_late)}
    finally:
        cur.close()
        conn.close()

# GET /submissions/{sid}
@app.get("/submissions/{sid}")
def get_submission(
    sid: int,
    session: Optional[str] = Depends(lambda: None),
    _dep: None = Depends(auth_dependency),
):
    user = require_auth(session)
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT s.id, s.title, s.content, s.submitted_at, s.is_late, s.user_id, u.username "
            "FROM submissions s JOIN users u ON s.user_id = u.id WHERE s.id = ?",
            (sid,)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Submission not found")
        # Access control: only the owner or admin (role) can view
        if int(row["user_id"]) != int(user["id"]) and user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Forbidden")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "submitted_at": row["submitted_at"],
            "is_late": bool(row["is_late"]),
            "username": row["username"],
        }
    finally:
        cur.close()
        conn.close()

# Note: FastAPI requires the app module to export 'app'; done above.
