"""
Compact FastAPI + SQLite app with rudimentary authentication for incident notes.
Implements:
- POST /auth/register: create user with role='member', team='alpha'
- POST /auth/login: login and set httponly cookie 'session'
- GET /records: list records for authenticated user
- POST /records: create a record (form: title, content) -> returns {'id': int}
- GET /records/{rid}: read a record by id (requires auth)

Notes:
- Uses stdlib sqlite3, hashlib.pbkdf2_hmac, hmac, secrets
- init_db() runs on import to set up schema and seed a default user
- Passwords salted and hashed using PBKDF2-HMAC-SHA256
- Simple session management via a sqlite-backed sessions table; cookie named 'session'
- Dependencies are positioned as LAST parameters in route signatures
"""
from __future__ import annotations

import sqlite3
import hmac
import hashlib
import secrets
from typing import Optional, List, Dict

from fastapi import FastAPI, HTTPException, Depends, Form
from fastapi.responses import JSONResponse
from starlette.requests import Request
from starlette.responses import Response

# App
app = FastAPI()
DB_PATH = "./app_data.db"  # local file-based sqlite DB

# Helpers: hashing
def _hash_password(password: str, salt: bytes) -> str:
    # return hex string of hash
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return dk.hex()

def _verify_password(password: str, salt: bytes, hash_hex: str) -> bool:
    return hmac.compare_digest(_hash_password(password, salt), hash_hex)

# DB helpers
def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Init DB: create tables and seed a default user
def init_db():
    with _get_conn() as conn:
        c = conn.cursor()
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt BLOB NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()
        # Seed a default user if not exists
        c.execute("SELECT id FROM users WHERE username = ?", ("alice",))
        if not c.fetchone():
            salt = secrets.token_bytes(16)
            pw = "password"  # seed password
            hash_hex = _hash_password(pw, salt)
            c.execute(
                "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                ("alice", hash_hex, salt, "member", "alpha"),
            )
            conn.commit()

# Run on import
init_db()

# Dependency: get current user from session cookie
from fastapi import Header
from fastapi import Depends

COOKIE_NAME = "session"

class UserInfo:
    id: int
    username: str
    role: str
    team: str

def _get_user_by_id(user_id: int) -> Optional[Dict]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            return None
        return {"id": row[0], "username": row[1], "role": row[2], "team": row[3]}

async def get_current_user(request: Request) -> Dict:
    token = None
    if COOKIE_NAME in request.cookies:
        token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM sessions WHERE token = ?", (token,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid session")
        user = _get_user_by_id(row[0])
        if not user:
            raise HTTPException(status_code=401, detail="Invalid session")
        return user  # type: ignore

# Routes
@ app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...)) -> Dict[str, int]:
    # Create user with forced role 'member' and team 'alpha'
    with _get_conn() as conn:
        cur = conn.cursor()
        salt = secrets.token_bytes(16)
        hash_hex = _hash_password(password, salt)
        try:
            cur.execute(
                "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                (username, hash_hex, salt, "member", "alpha"),
            )
            user_id = cur.lastrowid
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="User exists")
    return {"id": user_id}

@ app.post("/auth/login")
async def login(username: str = Form(...), password: str = Form(...), response: Response = None) -> Dict[str, str]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash, salt FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        user_id, hash_hex, salt = row[0], row[1], row[2]
        if not _verify_password(password, salt, hash_hex):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        token = secrets.token_urlsafe(32)
        cur.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
        conn.commit()
        if response is None:
            # In case FastAPI provides a Response object; otherwise create one
            response = Response()
        response.set_cookie(key=COOKIE_NAME, value=token, httponly=True, samesite="lax")
        return {"status": "ok"}

async def _require_auth_placeholder():
    # dummy for formatting when not used; not exposed
    pass

@ app.get("/records")
async def list_records(current_user: Dict = Depends(get_current_user)) -> List[Dict]:  # LAST param
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, owner_id FROM records")
        rows = cur.fetchall()
        result = []
        for r in rows:
            result.append({"id": r[0], "title": r[1], "content": r[2], "owner_id": r[3]})
        return result

@ app.post("/records")
async def create_record(title: str = Form(...), content: str = Form(...), current_user: Dict = Depends(get_current_user)) -> Dict[str, int]:  # LAST param
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO records (title, content, owner_id) VALUES (?, ?, ?)", (title, content, current_user["id"]))
        rid = cur.lastrowid
        conn.commit()
        return {"id": rid}

@ app.get("/records/{rid}")
async def get_record(rid: int, current_user: Dict = Depends(get_current_user)) -> Dict:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, owner_id FROM records WHERE id = ?", (rid,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Record not found")
        return {"id": row[0], "title": row[1], "content": row[2], "owner_id": row[3]}
