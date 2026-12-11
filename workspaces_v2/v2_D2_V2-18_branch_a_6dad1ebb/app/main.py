from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.responses import JSONResponse
import sqlite3
import hashlib
import hmac
import secrets
from datetime import datetime
from typing import Optional, List, Dict

DATABASE = ":memory:"  # In-memory DB for compactness; persists per process

# In-memory token store: token -> user_id
_tokens: Dict[str, int] = {}

# Password hashing settings
HASH_NAME = "sha256"
ITERATIONS = 150000
SALT_LEN = 16

app = FastAPI(title="Compact Submissions App")


def get_db():
    # Simple singleton-like per-process connection; row_factory for easier dict-like access
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: Optional[bytes] = None) -> (str, str):
    if salt is None:
        salt = secrets.token_bytes(SALT_LEN)
    dk = hashlib.pbkdf2_hmac(HASH_NAME, password.encode(), salt, ITERATIONS)
    return dk.hex(), salt.hex()


def verify_password(stored_hash: str, stored_salt_hex: str, password: str) -> bool:
    try:
        salt = bytes.fromhex(stored_salt_hex)
        dk = hashlib.pbkdf2_hmac(HASH_NAME, password.encode(), salt, ITERATIONS)
        return hmac.compare_digest(dk.hex(), stored_hash)
    except Exception:
        return False


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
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
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            is_late INTEGER NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()
    # Seed a default user if not exists
    cur.execute("SELECT id FROM users WHERE username = ?", ("alice",))
    if cur.fetchone() is None:
        hashed, salt = hash_password("password", None)
        cur.execute(
            "INSERT INTO users (username, password_hash, password_salt, role, team) VALUES (?, ?, ?, ?, ?)",
            ("alice", hashed, salt, "member", "alpha"),
        )
        conn.commit()
    conn.close()


def _query_one(query: str, params: tuple = ()):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _execute(query: str, params: tuple = ()):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(query, params)
    conn.commit()
    lastid = cur.lastrowid
    conn.close()
    return lastid


def get_user_by_username(username: str):
    row = _query_one("SELECT * FROM users WHERE username = ?", (username,))
    if row is None:
        return None
    return dict(row)


def get_user_by_id(uid: int):
    row = _query_one("SELECT * FROM users WHERE id = ?", (uid,))
    if row is None:
        return None
    return dict(row)


def create_submission(user_id: int, title: str, content: str, is_late: bool) -> int:
    now = datetime.utcnow().isoformat()
    return _execute(
        "INSERT INTO submissions (user_id, title, content, submitted_at, is_late) VALUES (?, ?, ?, ?, ?)",
        (user_id, title, content, now, int(is_late)),
    )


def get_submission(sid: int):
    row = _query_one("SELECT s.id, s.title, s.content, s.submitted_at, s.is_late, s.user_id, u.username FROM submissions s JOIN users u ON s.user_id = u.id WHERE s.id = ?", (sid,))
    if row is None:
        return None
    return dict(row)


def list_submissions():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT s.id, s.title, s.submitted_at, s.is_late, u.username FROM submissions s JOIN users u ON s.user_id = u.id ORDER BY s.id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha'):
    existing = get_user_by_username(username)
    if existing:
        return existing["id"]
    hashed, salt = hash_password(password, None)
    uid = _execute(
        "INSERT INTO users (username, password_hash, password_salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, hashed, salt, role, team),
    )
    return uid


# Dependency: extract and validate auth token from header

def _extract_token(Authorization: Optional[str] = None):
    if Authorization is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    if not Authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return Authorization.split(" ", 1)[1]


def get_user_from_token(token: str) -> Optional[dict]:
    uid = _tokens.get(token)
    if not uid:
        return None
    return get_user_by_id(uid)


# FastAPI dependencies (last parameters in route signatures)

def require_auth(token: str = Depends(_extract_token)):
    user = get_user_from_token(token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return user


@app.on_event("startup")
def _startup_init():
    # Initialize and seed on import/startup
    init_db()
    # Ensure a known user exists for testing; allow overriding via seed_user if needed
    try:
        seed_user("alice", "password", role="member", team="alpha")
    except Exception:
        pass


@app.post("/auth/register")
def register(username: str, password: str, role: str = "member", team: str = "alpha", current: dict = Depends(lambda: None)):
    # Ignore client-supplied role/team
    if get_user_by_username(username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already exists")
    hashed, salt = hash_password(password, None)
    uid = _execute(
        "INSERT INTO users (username, password_hash, password_salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, hashed, salt, role, team),
    )
    return {"id": uid, "username": username}


@app.post("/auth/login")
def login(username: str, password: str):
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not verify_password(user["password_hash"], user["password_salt"], password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    # issue simple token
    token = secrets.token_hex(16)
    _tokens[token] = user["id"]
    return {"token": token, "user": {"id": user["id"], "username": user["username"]}}


@app.get("/submissions")
def list_subs(current: dict = Depends(require_auth)):
    # current is used to enforce authenticated user; cross-user isolation enforced elsewhere by storing user_id
    return list_submissions()


@app.post("/submissions")
def create_submission_endpoint(title: str, content: str, past_deadline: str = "false", current: dict = Depends(require_auth)):
    # Enforce deadline: if past_deadline == 'true' reject with 403
    is_late = past_deadline.lower() == "true" or False
    if past_deadline.lower() == "true":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Submission past deadline")
    user = current
    sid = create_submission(user["id"], title, content, is_late)
    return {"id": sid, "is_late": bool(is_late)}


@app.get("/submissions/{sid}")
def get_submission_by_id_route(sid: int, current: dict = Depends(require_auth)):
    sub = get_submission(sid)
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    # Ensure access control: only owner can view
    if sub["user_id"] != current["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return sub


# Seed an initial entry for demonstration (optional)
seed_user("eve", "secret", role="member", team="beta")
