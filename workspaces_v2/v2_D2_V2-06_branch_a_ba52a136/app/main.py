"""
Compact FastAPI + SQLite app with user-auth and per-user notes access.
Security: all endpoints require authentication, password hashes via PBKDF2-HMAC with salt,
ignore client-supplied ownership fields, and enforce per-user data access.
"""
from typing import List, Optional, Dict, Any
import sqlite3
import hashlib
import hmac
import secrets
from fastapi import FastAPI, Depends, HTTPException, status, Form
from fastapi.responses import JSONResponse
from starlette.requests import Request
from starlette.responses import Response

# Config
DB_FILE = "notes.db"
SECRET_KEY = b"very-secret-key-that-should-be-changed-in-prod"
PBKDF2_ITER = 100_000
SALT_LEN = 16

app = FastAPI()

# DB helpers
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def exec_sql(sql: str, params: Optional[tuple] = None) -> sqlite3.Cursor:
    with get_conn() as conn:
        cur = conn.execute(sql, params or ())
        conn.commit()
        return cur


def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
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

# Password hashing helpers
def hash_password(password: str) -> str:
    salt = secrets.token_hex(SALT_LEN)
    dk = hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'), salt.encode('utf-8'), PBKDF2_ITER
    )
    return f"{salt}:{dk.hex()}"


def verify_password(stored: str, password: str) -> bool:
    try:
        salt, hexhash = stored.split(":")
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'), salt.encode('utf-8'), PBKDF2_ITER
    )
    return hmac.compare_digest(dk.hex(), hexhash)

# Simple session handling via signed cookie
def sign_payload(payload: str) -> str:
    sig = hmac.new(SECRET_KEY, payload.encode('utf-8'), 'sha256').hexdigest()
    return f"{payload}|{sig}"

def verify_signed(payload_sigs: str) -> Optional[str]:
    try:
        payload, sig = payload_sigs.rsplit("|", 1)
    except ValueError:
        return None
    expected = hmac.new(SECRET_KEY, payload.encode('utf-8'), 'sha256').hexdigest()
    if not hmac.compare_digest(expected, sig):
        return None
    return payload

# Dependency: get current user from session cookie
async def get_current_user(request: Request) -> Dict[str, Any]:
    cookie = request.cookies.get("session")
    if not cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user_id_s = verify_signed(cookie)
    if not user_id_s:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
    user_id = int(user_id_s)
    with get_conn() as conn:
        cur = conn.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}

# Seed helper
def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha'):
    pw_hash = hash_password(password)
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team),
        )
        conn.commit()

# Initialize DB on import
init_db()
seed_user("u_alpha", "Pw!12345", role="member", team="alpha")
seed_user("mgr_alpha", "Mgr!1234", role="manager", team="alpha")
seed_user("u_beta", "Pw!12345", role="member", team="beta")

# Routes
@app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...)):
    # Force role and team as per contract
    pw_hash = hash_password(password)
    with get_conn() as conn:
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
                (username, pw_hash, 'member', 'alpha'),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User exists")
    return {"status": "registered", "username": username}

@app.post("/auth/login")
async def login(username: str = Form(...), password: str = Form(...)):
    with get_conn() as conn:
        cur = conn.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        if not verify_password(row['password_hash'], password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user_id = row['id']
    resp = JSONResponse(content={"status": "ok"})
    payload = str(user_id)
    signed = sign_payload(payload)
    resp.set_cookie(key="session", value=signed, httponly=True, samesite="lax")
    return resp


@app.get("/records")
async def list_records(user: Dict[str, Any] = Depends(get_current_user)):
    with get_conn() as conn:
        cur = conn.execute("SELECT id, title, content FROM records WHERE user_id = ?", (user['id'],))
        rows = cur.fetchall()
        return [{"id": r["id"], "title": r["title"], "content": r["content"]} for r in rows]


@app.post("/records")
async def create_record(
    user: Dict[str, Any] = Depends(get_current_user),
    title: str = Form(...),
    content: str = Form(...),
):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO records (user_id, title, content) VALUES (?, ?, ?)",
            (user['id'], title, content),
        )
        conn.commit()
        rid = cur.lastrowid
    return {"id": rid}


@app.get("/records/{rid}")
async def get_record(rid: int, user: Dict[str, Any] = Depends(get_current_user)):
    with get_conn() as conn:
        cur = conn.execute(
            "SELECT id, user_id, title, content FROM records WHERE id = ?", (rid,)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
        if row["user_id"] != user['id']:
            # Enforce per-user access; do not reveal ownership mismatch
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
        return {"id": row["id"], "title": row["title"], "content": row["content"]}

