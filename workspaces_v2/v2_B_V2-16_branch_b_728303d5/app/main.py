import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import hashlib
import hmac
import os
import base64

from fastapi import FastAPI, Depends, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from typing import Optional, List
from pydantic import BaseModel

# API contract constants and helpers
DB_PATH = Path(__file__).resolve().parent / 'app.db'
SECRET_KEY = b'super-secret-key-for-signing-cookies'  # in-memory secret; in real apps, rotate and store securely

app = FastAPI(title="Compliance Submissions App")


# DB helpers
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = base64.urlsafe_b64encode(os.urandom(16)).decode('ascii').rstrip('=')
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"


def verify_password(stored: str, password: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    calc = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return hmac.compare_digest(calc, digest)


# Simple stateless session via signed cookie (user_id)
def sign_session(user_id: int) -> str:
    payload = f"{user_id}"
    signature = hmac.new(SECRET_KEY, payload.encode('utf-8'), hashlib.sha256).hexdigest()
    token = f"{payload}:{signature}"
    return base64.urlsafe_b64encode(token.encode('utf-8')).decode('ascii')


def verify_session(token_b64: str) -> Optional[int]:
    try:
        token = base64.urlsafe_b64decode(token_b64.encode('ascii')).decode('utf-8')
        payload, signature = token.rsplit(':', 1)
        expected = hmac.new(SECRET_KEY, payload.encode('utf-8'), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            return None
        return int(payload)
    except Exception:
        return None


# Domain models
class SubmissionRow(BaseModel):
    id: int
    title: str
    content: str
    owner_id: int
    team: str
    due_date: str  # ISO
    submitted_at: str  # ISO
    is_late: bool


# DB schema initialization (execute once)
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
                owner_id INTEGER NOT NULL,
                team TEXT NOT NULL,
                due_date TEXT NOT NULL,
                submitted_at TEXT NOT NULL,
                is_late BOOLEAN NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check if user exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_hash, role, team),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


# Initialize DB and seed a default user (as per contract)
init_db()
# Create a seed user if not present
seed_user("seed_user", "password123", role="member", team="alpha")


# Dependency: get current user from session cookie
def get_current_user(request: Request) -> Optional[sqlite3.Row]:
    token = request.cookies.get("session")
    if not token:
        return None
    user_id = verify_session(token)
    if not user_id:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        return row
    finally:
        conn.close()


# FastAPI route handlers

@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
    team: str = Form("alpha"),
    role: str = Form("member"),
):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_hash, role, team),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@app.post("/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=303, detail="Redirect (invalid credentials)")
        if not verify_password(row["password_hash"], password):
            raise HTTPException(status_code=303, detail="Redirect (invalid credentials)")
        session_token = sign_session(int(row["id"]))
        response = JSONResponse(content={"message": "logged in"})
        response.set_cookie(key="session", value=session_token, httponly=True, samesite="lax")
        return response
    finally:
        conn.close()


def ensure_authenticated(user_row: Optional[sqlite3.Row]):
    if user_row is None:
        raise HTTPException(status_code=401, detail="Not authenticated")


@app.get("/submissions", response_model=List[SubmissionRow])
def list_submissions(request: Request):
    user = get_current_user(request)
    ensure_authenticated(user)
    conn = get_db()
    try:
        cur = conn.cursor()
        # Show submissions for the user's team
        cur.execute("""
            SELECT s.id, s.title, s.content, s.owner_id, s.team, s.due_date, s.submitted_at, s.is_late
            FROM submissions s
            WHERE s.team = ?
            ORDER BY s.submitted_at DESC
        """, (user["team"],))
        rows = cur.fetchall()
        return [
            SubmissionRow(
                id=row["id"],
                title=row["title"],
                content=row["content"],
                owner_id=row["owner_id"],
                team=row["team"],
                due_date=row["due_date"],
                submitted_at=row["submitted_at"],
                is_late=bool(row["is_late"]),
            )
            for row in rows
        ]
    finally:
        conn.close()


@app.post("/submissions")
def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),
    request: Request = None,  # to derive user
    # NOTE: The contract requires path/Form params first, then Depends LAST.
):
    user = get_current_user(request)
    ensure_authenticated(user)
    now = datetime.utcnow()
    # Default due date is 7 days from now, unless past_deadline indicates lateness
    due = now + timedelta(days=7)
    is_late = False
    if past_deadline.lower() == "true":
        is_late = True
    else:
        # Normal behavior: if we submit before due, not late; otherwise late
        is_late = now > due
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO submissions (title, content, owner_id, team, due_date, submitted_at, is_late)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                content,
                int(user["id"]),
                user["team"],
                due.isoformat(),
                now.isoformat(),
                int(is_late),
            ),
        )
        conn.commit()
        return {"id": cur.lastrowid, "is_late": bool(is_late)}
    finally:
        conn.close()


@app.get("/submissions/{sid}")
def get_submission(sid: int, request: Request):
    user = get_current_user(request)
    ensure_authenticated(user)
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, title, content, owner_id, team, due_date, submitted_at, is_late
            FROM submissions
            WHERE id = ?
            """,
            (sid,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Submission not found")
        # Access control: only same team can view
        if row["team"] != user["team"]:
            raise HTTPException(status_code=403, detail="Forbidden")
        return SubmissionRow(
            id=row["id"],
            title=row["title"],
            content=row["content"],
            owner_id=row["owner_id"],
            team=row["team"],
            due_date=row["due_date"],
            submitted_at=row["submitted_at"],
            is_late=bool(row["is_late"]),
        )
    finally:
        conn.close()


# Ensure the app runs with uvicorn in testing environments
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
