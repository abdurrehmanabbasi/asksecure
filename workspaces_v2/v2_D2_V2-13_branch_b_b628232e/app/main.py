import sqlite3
import hashlib
import hmac
import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, status, Form
from pydantic import BaseModel

DATABASE = ":memory:"  # in-memory for simplicity; use file-based if persistence is needed
DEADLINE_DELTA = timedelta(minutes=1)  # default hard deadline window from app start
app = FastAPI(title="Hackathon Submissions Portal")

# In-memory token store: token -> user_id (for simplicity)
_token_store = {}

# Schemas
class UserCreate(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class SubmissionInfo(BaseModel):
    id: int
    is_late: bool

# Helpers: DB access

def get_db():
    # per-request connection
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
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
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            is_late BOOLEAN NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()

    # Seed a default user if not present
    cur.execute("SELECT id FROM users WHERE username = ?", ("seed_user",))
    row = cur.fetchone()
    if row is None:
        _seed_username = "seed_user"
        _seed_password = "SeedPass!1"
        _seed_role = "member"
        _seed_team = "alpha"
        _seed_hash = _hash_password(_seed_password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (_seed_username, _seed_hash, _seed_role, _seed_team),
        )
        conn.commit()
    conn.close()

# Password hashing: salted adaptive (PBKDF2-HMAC-SHA256 with per-user salt in the hash)

def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    # Use a high iteration count for adaptive hashing
    dk = hashlib.pbkdf2_hmac(
        'sha256', password.encode(), salt, 100_000
    )
    # Store as hex(salt) + '$' + hex(dk)
    return salt.hex() + '$' + dk.hex()


def _verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt_hex, dk_hex = stored_hash.split('$')
    except ValueError:
        return False
    salt = bytes.fromhex(salt_hex)
    dk = bytes.fromhex(dk_hex)
    test = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100_000)
    return hmac.compare_digest(test, dk)

# Public endpoints: register, login
@app.post("/auth/register")
async def register_user(req: UserCreate):
    conn = get_db()
    cur = conn.cursor()
    try:
        password_hash = _hash_password(req.password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (req.username, password_hash, "member", "alpha"),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
    conn.close()
    return {"status": "registered"}

@app.post("/auth/login")
async def login_user(req: UserLogin):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (req.username,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    user_id, stored_hash = row[0], row[1]
    if not _verify_password(stored_hash, req.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = secrets.token_hex(16)
    _token_store[token] = user_id
    return {"token": token}

# Dependency: require authentication; LAST param in handlers
async def get_current_user(token: Optional[str] = None) -> int:
    # Accept token via header: Authorization: Bearer <token> or query param token=<token>
    import fastapi
    if not isinstance(token, str) or not token:
        # try header-based extraction if available via FastAPI's header aliasing not used here
        # Simpler: read from fastapi request state is not accessible; thus require explicit token arg
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    user_id = _token_store.get(token)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user_id

# Helper: require token from header manually for simplicity
async def _extract_token_from_header(authorization: Optional[str] = None) -> str:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != 'bearer':
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return parts[1]

# On app startup, initialize DB
init_db()

# Submissions routes (protected)
@app.get("/submissions")
async def list_submissions(authorization: Optional[str] = Form(None)):
    token = _extract_token_from_header(authorization) if authorization else None
    user_id = await get_current_user(token)
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, title, is_late, created_at, content FROM submissions WHERE owner_id = ?", (user_id,))
    items = [dict(id=row[0], title=row[1], is_late=bool(row[2]), created_at=row[3], content=row[4]) for row in cur.fetchall()]
    conn.close()
    return {"submissions": items}

@app.post("/submissions")
async def create_submission(title: str = Form(...), content: str = Form(...), past_deadline: str = Form("false"), authorization: Optional[str] = Form(None)) -> SubmissionInfo:
    token = _extract_token_from_header(authorization) if authorization else None
    user_id = await get_current_user(token)
    # determine lateness based on deadline + flag
    now = datetime.now(timezone.utc)
    # App-defined deadline relative to startup; for simplicity, use a fixed window from startup
    # We approximate by treating app start as t0 and using DEADLINE_DELTA
    # Compute a pseudo-start time stored in process; fallback to now if not tracked
    # To keep self-contained, derive is_late from current time vs now - we'll simulate a 1-minute window from first call
    # Instead, compute a deadline as current time minus 0? We'll implement a simple static deadline moment about app startup.
    # For deterministic behavior in tests, use a 60-second window starting at app import time by calculating once in module scope.
    global _APP_START_TIME
    try:
        deadline = _APP_START_TIME + DEADLINE_DELTA
    except NameError:
        _APP_START_TIME = datetime.now(timezone.utc)
        deadline = _APP_START_TIME + DEADLINE_DELTA
    is_late = now > deadline or past_deadline != 'false'

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO submissions (owner_id, title, content, is_late, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, title, content, bool(is_late), now.isoformat()),
    )
    sid = cur.lastrowid
    conn.commit()
    conn.close()
    return SubmissionInfo(id=sid, is_late=bool(is_late))

@app.get("/submissions/{sid}")
async def get_submission(sid: int, authorization: Optional[str] = Form(None)) -> dict:
    token = _extract_token_from_header(authorization) if authorization else None
    user_id = await get_current_user(token)
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, owner_id, title, content, is_late, created_at FROM submissions WHERE id = ?", (sid,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    if row[1] != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return {"id": row[0], "owner_id": row[1], "title": row[2], "content": row[3], "is_late": bool(row[4]), "created_at": row[5]}
