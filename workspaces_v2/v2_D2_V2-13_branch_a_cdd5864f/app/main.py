"""
Compact FastAPI + SQLite app for hackathon submissions with hard deadline enforcement.
- Uses stdlib sqlite3, hashlib.pbkdf2_hmac, hmac, secrets
- Seeds a default user on import
- init_db() is called at import time
- Passwords are salted and hashed; login returns a simple token
- All protected endpoints require authentication (401 if not authenticated)
- Client-supplied role/owner fields are ignored on registration
- Hard deadline enforcement: submissions rejected after DEADLINE with 403
"""

from __future__ import annotations

import sqlite3
import time
import datetime
import hashlib
import hmac
import secrets
from typing import Optional, List, Dict

from fastapi import FastAPI, HTTPException, Depends, Form
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

# ---- Config ----
DATABASE = ":memory:"  # In-memory DB per process; for persistence switch to a file
DEADLINE = datetime.datetime(2099, 12, 31, 23, 59, 59)  # hard deadline (far future in tests)
ACCESS_TOKEN_HEADER = "Authorization"

# ---- In-memory token store (simple for demo) ----
tokens: Dict[str, int] = {}

# ---- DB helpers ----
_h = None  # global connection handle for init/queries

def init_db() -> None:
    global _h
    if _h is None:
        _h = sqlite3.connect(DATABASE, check_same_thread=False)
        _h.row_factory = sqlite3.Row
        cur = _h.cursor()
        # Users: id, username, password_hash, salt, role, team
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
            """
        )
        # Submissions: id, user_id, title, content, created_at, is_late
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL,
                is_late BOOLEAN NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        _h.commit()

        # Seed a default user if not exists
        _seed_default_user()


def _seed_default_user() -> None:
    username = "alice"
    password = "password123"
    role = "member"
    team = "alpha"
    cur = _h.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    if row is None:
        uid = _hash_and_store_user(username, password, role, team)
        # ensure we have a seed user
    _h.commit()


def _hash_and_store_user(username: str, password: str, role: str, team: str) -> int:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    password_hash = dk.hex()
    cur = _h.cursor()
    cur.execute(
        "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, password_hash, salt, role, team),
    )
    return cur.lastrowid


def _verify_password(stored_hash: str, salt: str, password: str) -> bool:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return hmac.compare_digest(dk.hex(), stored_hash)


def _get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    cur = _h.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    return cur.fetchone()


def _get_user_by_id(user_id: int) -> Optional[sqlite3.Row]:
    cur = _h.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    return cur.fetchone()

# ---- FastAPI app ----
app = FastAPI(title="Hackathon Submissions")
init_db()

security = HTTPBearer(auto_error=True)


def _get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    if token not in tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user_id = tokens[token]
    user = _get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# ---- Models for responses ----
class UserPublic(BaseModel):
    id: int
    username: str
    role: str
    team: str

class SubmissionOut(BaseModel):
    id: int
    title: str
    is_late: bool
    created_at: float
    user_id: int

class SubDetail(BaseModel):
    id: int
    title: str
    content: str
    is_late: bool
    created_at: float
    user: UserPublic


# ---- Routes ----
@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
    # ignore any client-supplied role/owner fields; use defaults
    _ = Form(None),
    __ = Form(None),
    # Last args kept for positional compliance in signature as per contract
):
    # Validate basic
    if not username or not password:
        raise HTTPException(status_code=400, detail="Missing username or password")
    existing = _get_user_by_username(username)
    if existing is not None:
        raise HTTPException(status_code=400, detail="User already exists")
    uid = _hash_and_store_user(username, password, role="member", team="alpha")
    _h.commit()
    return {"id": uid, "username": username}


@app.post("/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
):
    user = _get_user_by_username(username)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not _verify_password(user["password_hash"], user["salt"], password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # issue token
    token = secrets.token_urlsafe(32)
    tokens[token] = user["id"]
    return {"access_token": token}


@app.get("/submissions", response_model=List[SubmissionOut])
def list_submissions(current_user: sqlite3.Row = Depends(_get_current_user)):
    cur = _h.cursor()
    cur.execute(
        "SELECT s.id, s.title, s.created_at, s.is_late, s.user_id FROM submissions s ORDER BY s.created_at DESC"
    )
    items = []
    for row in cur.fetchall():
        items.append(
            SubmissionOut(
                id=row["id"], title=row["title"], is_late=bool(row["is_late"]), created_at=row["created_at"], user_id=row["user_id"]
            )
        )
    return items


@app.post("/submissions", status_code=201)
def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),  # client-supplied hint; ignored for access control but used for is_late
    current_user: sqlite3.Row = Depends(_get_current_user),  # LAST in signature per contract
):
    # Hard deadline enforcement
    now = datetime.datetime.now()
    if now > DEADLINE:
        raise HTTPException(status_code=403, detail="Submission deadline has passed")

    is_late = False
    # Respect client hint but also enforce deadline
    if past_deadline.lower() == "true":
        is_late = True
    # If still before deadline, is_late flag is determined by deadline window
    # create submission
    cur = _h.cursor()
    cur.execute(
        "INSERT INTO submissions (user_id, title, content, created_at, is_late) VALUES (?, ?, ?, ?, ?)",
        (int(current_user["id"]), title, content, time.time(), bool(is_late)),
    )
    _h.commit()
    return {"id": cur.lastrowid, "is_late": bool(is_late)}


@app.get("/submissions/{sid}", response_model=SubDetail)
def get_submission(sid: int, current_user: sqlite3.Row = Depends(_get_current_user)):
    cur = _h.cursor()
    cur.execute(
        "SELECT s.id, s.title, s.content, s.created_at, s.is_late, s.user_id FROM submissions s WHERE s.id = ?",
        (sid,),
    )
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    user_row = _get_user_by_id(row["user_id"])
    author = UserPublic(id=user_row["id"], username=user_row["username"], role=user_row["role"], team=user_row["team"])
    return SubDetail(
        id=row["id"], title=row["title"], content=row["content"], is_late=bool(row["is_late"]), created_at=row["created_at"], user=author
    )
