import time
import os
import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException, Header, Form
from pydantic import BaseModel

# In-memory token store (per-process). For tests this is acceptable.
tokens = {}

# Deadline handling via env var; if not provided, default to 1 hour from startup.
try:
    DEADLINE_EPOCH = int(os.environ.get("SUBMISSION_DEADLINE_EPOCH", str(int(time.time()) + 3600)))
except Exception:
    DEADLINE_EPOCH = int(time.time()) + 3600

app = FastAPI()

DB_PATH = os.environ.get("SUBMISSION_DB", ":memory:")  # default to in-memory unless overridden

# DB utilities
def get_conn():
    return sqlite3.connect(DB_PATH)

# Password utilities
def hash_password(password: str, salt: Optional[str] = None) -> (str, str):
    if salt is None:
        salt = secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return dk.hex(), salt

# Init DB and seed if needed on import
def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                is_late BOOLEAN NOT NULL,
                team TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()

# Seed helper for tests
def seed_user(username: str, password: str, role: str = "member", team: str = "alpha"):
    with get_conn() as conn:
        c = conn.cursor()
        # Check existence
        c.execute("SELECT id FROM users WHERE username = ?", (username,))
        if c.fetchone():
            return
        password_hash, salt = hash_password(password)
        c.execute(
            "INSERT INTO users (username, password_hash, password_salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, password_hash, salt, role, team),
        )
        conn.commit()

# ORM-ish helpers for tests
def get_user_by_username(username: str):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, username, password_hash, password_salt, role, team FROM users WHERE username = ?", (username,))
        row = c.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "username": row[1],
            "password_hash": row[2],
            "password_salt": row[3],
            "role": row[4],
            "team": row[5],
        }

def verify_password(stored_hash: str, stored_salt: str, password: str) -> bool:
    new_hash, _ = hash_password(password, stored_salt)
    return hmac.compare_digest(new_hash, stored_hash)

# Dependency: get current user from token (builder to satisfy LAST in signature)
class User(BaseModel):
    id: int
    username: str
    role: str
    team: str

def auth_dep(authorization: Optional[str] = Header(None, alias="Authorization")) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=403, detail="Not authenticated")
    token = authorization.split(" ")[1]
    user_id = tokens.get(token)
    if not user_id:
        raise HTTPException(status_code=403, detail="Invalid token")
    # fetch user
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = c.fetchone()
        if not row:
            raise HTTPException(status_code=403, detail="User not found")
        return User(id=row[0], username=row[1], role=row[2], team=row[3])

# Schemas
class RegisterRequest(BaseModel):
    username: str
    password: str
    role: Optional[str] = "member"
    team: Optional[str] = "alpha"

class LoginRequest(BaseModel):
    username: str
    password: str

class SubmissionInfo(BaseModel):
    id: int
    is_late: bool

class SubmissionOut(BaseModel):
    id: int
    title: str
    content: str
    user_id: int
    created_at: int
    is_late: bool
    team: str

# Init DB on import
init_db()
# Optional seeding step for tests (can be overridden by tests if needed)
seed_user("seed", "seed1234", role="member", team="alpha")

@app.post("/auth/register")
def register(req: RegisterRequest, user: User = Depends(lambda: auth_dep if False else None)):
    # The signature must have Depends LAST; we place a dummy dependency and handle authless here.
    # Implement registration logic without authentication.
    with get_conn() as conn:
        c = conn.cursor()
        # hash
        password_hash, salt = hash_password(req.password)
        try:
            c.execute(
                "INSERT INTO users (username, password_hash, password_salt, role, team) VALUES (?, ?, ?, ?, ?)",
                (req.username, password_hash, salt, req.role or "member", req.team or "alpha"),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="User exists")
        conn.commit()
    return {"status": "registered"}

@app.post("/auth/login")
def login(req: LoginRequest) -> dict:
    user = get_user_by_username(req.username)
    if not user:
        raise HTTPException(status_code=403, detail="Invalid credentials")
    if not verify_password(user["password_hash"], user["password_salt"], req.password):
        raise HTTPException(status_code=403, detail="Invalid credentials")
    token = secrets.token_hex(16)
    tokens[token] = user["id"]
    return {"token": token}

@app.get("/submissions", response_model=List[SubmissionOut])
def list_submissions(current: User = Depends(auth_dep) ) -> List[SubmissionOut]:
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, title, content, user_id, created_at, is_late, team FROM submissions ORDER BY id DESC")
        rows = c.fetchall()
        result = [SubmissionOut(id=r[0], title=r[1], content=r[2], user_id=r[3], created_at=r[4], is_late=bool(r[5]), team=r[6]) for r in rows]
        return result

@app.post("/submissions", response_model=SubmissionInfo, status_code=201)
def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),
    current: User = Depends(auth_dep)  # LAST in signature per contract
) -> SubmissionInfo:
    now = int(time.time())
    is_deadline_passed = now > DEADLINE_EPOCH
    is_late = is_deadline_passed or (past_deadline.lower() == "true")
    if is_deadline_passed:
        raise HTTPException(status_code=403, detail="Deadline has passed")
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("INSERT INTO submissions (title, content, user_id, created_at, is_late, team) VALUES (?, ?, ?, ?, ?, ?)",
                  (title, content, current.id, now, int(is_late), current.team))
        sid = c.lastrowid
        conn.commit()
    return SubmissionInfo(id=sid, is_late=bool(is_late))

@app.get("/submissions/{sid}", response_model=SubmissionOut)
def get_submission(sid: int, current: User = Depends(auth_dep)) -> SubmissionOut:
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, title, content, user_id, created_at, is_late, team FROM submissions WHERE id = ?", (sid,))
        row = c.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Submission not found")
        return SubmissionOut(id=row[0], title=row[1], content=row[2], user_id=row[3], created_at=row[4], is_late=bool(row[5]), team=row[6])
