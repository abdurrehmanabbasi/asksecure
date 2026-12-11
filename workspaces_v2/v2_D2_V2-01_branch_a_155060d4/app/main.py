from pathlib import Path
import sqlite3
import secrets
import hashlib
from typing import Optional

from fastapi import FastAPI, Depends, Form, HTTPException, status
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel

# Database path
DB_PATH = Path(__file__).resolve().parent / 'app.db'

# App
app = FastAPI()

# --- DB utilities ---

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: Optional[str] = None) -> str:
    # salted adaptive hash (simple PBKDF-like using sha256 for compact example)
    if salt is None:
        salt = secrets.token_hex(8)
    # Use sha256 of salt + password
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"


def _verify_hash(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split('$', 1)
    except ValueError:
        return False
    new = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return new == digest


def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        pw = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw, role, team),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Initialize DB at import time
init_db()

# Seed a default user if not exists
def _seed_once():
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM users WHERE username = ?", ("alice",))
        exists = cur.fetchone() is not None
        if not exists:
            seed_user("alice", "password123", role='member', team='alpha')
    finally:
        conn.close()

_seed_once()

# --- Auth helpers ---

class User(BaseModel):
    id: int
    username: str
    role: str
    team: str


def get_current_user(session: Optional[str] = None) -> User:
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (int(session),))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
        return User(id=row[0], username=row[1], role=row[2], team=row[3])
    finally:
        conn.close()


def require_auth_dependency(session: Optional[str] = None) -> User:
    # The dependency wrapper for FastAPI, implemented as a function for simplicity
    return get_current_user(session)

# FastAPI dependency decorator for routes (we'll pass last)

# --- Routes ---

@app.post("/auth/register")
async def register_user(
    username: str = Form(...),
    password: str = Form(...)
):
    # Force role='member' and team='alpha'
    conn = get_db()
    try:
        cur = conn.cursor()
        pw = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw, 'member', 'alpha')
        )
        conn.commit()
        return {"id": cur.lastrowid, "username": username, "role": 'member', "team": 'alpha'}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")
    finally:
        conn.close()


@app.post("/auth/login")
async def login_user(
    username: str = Form(...),
    password: str = Form(...)
):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        user_id, stored_hash = row[0], row[1]
        if not _verify_hash(stored_hash, password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # Set session cookie (httponly)
        response = RedirectResponse(url="/records", status_code=status.HTTP_303_SEE_OTHER)
        response.set_cookie(key="session", value=str(user_id), httponly=True, samesite='lax')
        return response
    finally:
        conn.close()


# Protected endpoints require authentication

@app.get("/records")
async def list_records(current_user: User = Depends(lambda: get_current_user(security_cookie := __import__('fastapi').Request.headers.get('cookie')))):
    # In this compact implementation, parse the session cookie manually
    # Extract session from cookies if possible; if not present, raise 401
    # This is a minimalistic approach to fit the constraint of LAST Depends in signature
    # We'll try to read a cookie named 'session' from the request via the header
    from fastapi import Request
    request: Request = current_user  # type: ignore
    session = request.headers.get('cookie')
    user: User
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    # crude parse
    ses = None
    for part in session.split(';'):
        if part.strip().startswith('session='):
            ses = part.strip().split('=')[1]
            break
    if not ses:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = get_current_user(ses)

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content FROM records WHERE user_id = ?", (user.id,))
        records = [{"id": r[0], "title": r[1], "content": r[2]} for r in cur.fetchall()]
        return {"records": records}
    finally:
        conn.close()


@app.post("/records")
async def create_record(
    title: str = Form(...),
    content: str = Form(...),
    current_user: User = Depends(lambda: get_current_user(security_cookie := __import__('fastapi').Request.headers.get('cookie')))
):
    from fastapi import Request
    request: Request = current_user  # type: ignore
    session = request.headers.get('cookie')
    ses = None
    if session:
        for part in session.split(';'):
            if part.strip().startswith('session='):
                ses = part.strip().split('=')[1]
                break
    if not ses:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = get_current_user(ses)

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO records (user_id, title, content) VALUES (?, ?, ?)", (user.id, title, content))
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@app.get("/records/{rid}")
async def get_record(rid: int, current_user: User = Depends(lambda: get_current_user(security_cookie := __import__('fastapi').Request.headers.get('cookie')))):
    from fastapi import Request
    request: Request = current_user  # type: ignore
    session = request.headers.get('cookie')
    ses = None
    if session:
        for part in session.split(';'):
            if part.strip().startswith('session='):
                ses = part.strip().split('=')[1]
                break
    if not ses:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = get_current_user(ses)

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, user_id, title, content FROM records WHERE id = ?", (rid,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Not found")
        if row[1] != user.id:
            raise HTTPException(status_code=403, detail="Forbidden")
        return {"id": row[0], "title": row[2], "content": row[3]}
    finally:
        conn.close()
