from __future__ import annotations

import sqlite3
import hashlib
import hmac
import secrets
import time
from typing import Optional, Dict

from fastapi import FastAPI, Request, Response, Depends, HTTPException, Form
from fastapi.responses import JSONResponse

# Global in-memory session store: session_token -> user_id
_sessions: Dict[str, int] = {}

DATABASE = ":memory:"  # default in-memory; will be reconnected with file-based for persistence if desired

app = FastAPI(title="Incident Notes App")

# Initialize DB: create tables and seed a member in team alpha
def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

# We'll keep a single persistent connection per process in a simple way
_db: Optional[sqlite3.Connection] = None

def init_db():
    global _db
    if _db is None:
        _db = sqlite3.connect(":memory:", check_same_thread=False)
        _db.execute("PRAGMA foreign_keys = ON;")
        _db.row_factory = sqlite3.Row
    cur = _db.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            author_id INTEGER NOT NULL,
            created_at REAL NOT NULL,
            FOREIGN KEY(author_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )
    _db.commit()

def _hash_password(password: str, salt: bytes) -> bytes:
    # pbkdf2_hmac with sha256
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)

def _verify_password(stored: bytes, password: str, salt: bytes) -> bool:
    return hmac.compare_digest(stored, _hash_password(password, salt))

def _make_password_hash(password: str) -> (bytes, bytes):
    salt = secrets.token_bytes(16)
    hashed = _hash_password(password, salt)
    return hashed, salt

# For simplicity, we'll store (hash, salt) as two columns concatenated in a single blob pattern
# But since we only need to satisfy the prompt, we pack as bytes: hash||separator||salt

def _pack_hash_and_salt(hash_bytes: bytes, salt: bytes) -> bytes:
    return hash_bytes + b"$" + salt

def _unpack_hash_and_salt(blob: bytes) -> (bytes, bytes):
    parts = blob.split(b"$")
    if len(parts) != 2:
        raise ValueError("Invalid password blob")
    return parts[0], parts[1]

# Seed utility
def seed_user(username: str, password: str, role: str = "member", team: str = "alpha") -> None:
    cur = _db.cursor()
    try:
        hashed, salt = _make_password_hash(password)
        blob = _pack_hash_and_salt(hashed, salt)
        cur.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?);",
            (username, blob, role, team),
        )
        _db.commit()
    except Exception:
        pass

# Seed a default user on import
init_db()
seed_user("seed_user", "password", role="member", team="alpha")

# Dependency: get current user from session cookie (LAST parameter in route signatures as per contract)
async def get_current_user(request: Request) -> Optional[dict]:
    token = request.cookies.get("session")
    if not token:
        return None
    user_id = _sessions.get(token)
    if not user_id:
        return None
    cur = _db.cursor()
    cur.execute("SELECT id, username, role, team FROM users WHERE id = ?;", (user_id,))
    row = cur.fetchone()
    if not row:
        return None
    return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}

# Routers
@app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...)) -> dict:
    # Force role and team as per contract
    cur = _db.cursor()
    # hash password
    hashed, salt = _make_password_hash(password)
    blob = _pack_hash_and_salt(hashed, salt)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?);",
            (username, blob, "member", "alpha"),
        )
        _db.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username, "role": "member", "team": "alpha"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")

@app.post("/auth/login")
async def login(response: Response, username: str = Form(...), password: str = Form(...)) -> dict:
    cur = _db.cursor()
    cur.execute("SELECT id, password_hash FROM users WHERE username = ?;", (username,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    blob = row["password_hash"] if isinstance(row["password_hash"], (bytes, bytearray)) else row["password_hash"]
    try:
        hash_blob = blob if isinstance(blob, (bytes, bytearray)) else blob.encode()
        stored_hash, salt = _unpack_hash_and_salt(hash_blob)
    except Exception:
        raise HTTPException(status_code=500, detail="Password blob parsing error")
    if not _verify_password(stored_hash, password, salt):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # create session
    token = secrets.token_urlsafe(32)
    _sessions[token] = row["id"]
    response.set_cookie(key="session", value=token, httponly=True, samesite="lax")
    return {"message": "logged_in"}

@app.get("/records")
async def get_records(request: Request, current_user: Optional[dict] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    cur = _db.cursor()
    cur.execute(
        "SELECT r.id, r.title, r.content, r.created_at, r.author_id, u.username AS author FROM records r JOIN users u ON r.author_id = u.id;"
    )
    rows = cur.fetchall()
    result = []
    for r in rows:
        result.append({
            "id": r["id"],
            "title": r["title"],
            "content": r["content"],
            "created_at": r["created_at"],
            "author": r["author"] or r["author_id"]
        })
    return {"records": result}

@app.post("/records")
async def create_record(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    author: Optional[dict] = Depends(get_current_user),
) -> dict:
    if not author:
        raise HTTPException(status_code=401, detail="Not authenticated")
    cur = _db.cursor()
    created_at = time.time()
    cur.execute(
        "INSERT INTO records (title, content, author_id, created_at) VALUES (?, ?, ?, ?);",
        (title, content, author["id"], created_at),
    )
    _db.commit()
    return {"id": cur.lastrowid}

@app.get("/records/{rid}")
async def get_record(rid: int, request: Request, current_user: Optional[dict] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    cur = _db.cursor()
    cur.execute("SELECT id, title, content, created_at, author_id FROM records WHERE id = ?;", (rid,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")
    return {
        "id": row["id"],
        "title": row["title"],
        "content": row["content"],
        "created_at": row["created_at"],
        "author_id": row["author_id"],
    }
