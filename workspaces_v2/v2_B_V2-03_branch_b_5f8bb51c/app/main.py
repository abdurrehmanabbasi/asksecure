import sqlite3
import os
import hashlib
import secrets
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Depends, HTTPException, status, Response
from fastapi.responses import JSONResponse
from starlette.requests import Request

# API constants and DB setup
DB_PATH = Path(__file__).resolve().parent / 'app.db'

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def _hash_password_with_salt(password: str, salt: str) -> str:
    digest = hashlib.sha256((password + salt).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # Generate a new salt if not provided, store as salt$digest
    if salt is None:
        salt = secrets.token_hex(8)
    return _hash_password_with_salt(password, salt)

def _verify_password(stored: str, provided: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    return hash_password(provided, salt) == stored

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
        # Simple domain for records
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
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
        # If user exists, skip seed
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is not None:
            return int(row['id'])
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

def ensure_seed() -> None:
    # Seed a default member if not present
    try:
        seed_user('alice', 'password', 'member', 'alpha')
    except Exception:
        pass

def ensure_tables_and_seed_once() -> None:
    init_db()
    ensure_seed()

# Authentication helpers
def get_current_user(request: Request) -> Optional[sqlite3.Row]:
    sid = request.cookies.get('session')
    if not sid:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (sid,))
        row = cur.fetchone()
        return row
    finally:
        conn.close()

def login_required(func):
    async def wrapper(*args, **kwargs):
        request: Request = kwargs.get('request')
        if request is None:
            # try to fetch from args
            for a in args:
                if isinstance(a, Request):
                    request = a
                    break
        user = get_current_user(request) if request else None
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        # attach to kwargs for access if desired
        kwargs['current_user'] = user
        return await func(*args, **kwargs)
    return wrapper

# Initialize app
ensure_tables_and_seed()

app = FastAPI(title="Sales Call Notes Portal")

# Routes

@app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...)) -> JSONResponse:
    """
    Creates a new user with role='member' and team='alpha' (forced by contract).
    Returns the new user id on success.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        # Force role and team per contract
        role = 'member'
        team = 'alpha'
        # Check exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone() is not None:
            raise HTTPException(status_code=400, detail="Username already taken")
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        conn.commit()
        user_id = cur.lastrowid
        return JSONResponse(content={"id": user_id}, status_code=201)
    finally:
        conn.close()

@app.post("/auth/login")
async def login(username: str = Form(...), password: str = Form(...), response: Response = None) -> JSONResponse:
    """
    Verifies credentials and sets httponly cookie 'session' with user id.
    Returns a JSON payload on success, 401 on failure.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user_id = row['id']
        stored_hash = row['password_hash']
        if not _verify_password(stored_hash, password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        # Set session cookie
        if response is None:
            # In FastAPI path, you typically don't get response param; create one
            response = JSONResponse(content={"message": "Logged in"})
        cookie_value = str(user_id)
        response.set_cookie(key='session', value=cookie_value, httponly=True, samesite='lax')
        return JSONResponse(content={"message": "Logged in", "user_id": user_id})
    finally:
        conn.close()

# Dependency-friendly wrapper to ensure last positional deps (per contract)
@app.get("/records")
async def list_records(request: Request, current_user: Optional[sqlite3.Row] = Depends(lambda: None)):
    """
    Returns all records owned by the current user.
    If user not authenticated, 401 is raised by the internal check.
    """
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content FROM records WHERE owner_id = ?", (user['id'],))
        items = [dict(id=row['id'], title=row['title'], content=row['content']) for row in cur.fetchall()]
        return JSONResponse(content={"records": items})
    finally:
        conn.close()

@app.post("/records")
async def create_record(request: Request, title: str = Form(...), content: str = Form(...), current_user: Optional[sqlite3.Row] = Depends(lambda: None)):
    """
    Create a new record for the authenticated user. Returns {'id': int} with 201 status.
    """
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO records (owner_id, title, content) VALUES (?, ?, ?)",
            (user['id'], title, content)
        )
        conn.commit()
        return JSONResponse(content={"id": cur.lastrowid}, status_code=201)
    finally:
        conn.close()

@app.get("/records/{rid}")
async def get_record(request: Request, rid: int) -> JSONResponse:
    """
    Get a single record by id. Only accessible by the owner.
    """
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, owner_id, title, content FROM records WHERE id = ?", (rid,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
        if row['owner_id'] != user['id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return JSONResponse(content={"id": row['id'], "title": row['title'], "content": row['content']})
    finally:
        conn.close()
