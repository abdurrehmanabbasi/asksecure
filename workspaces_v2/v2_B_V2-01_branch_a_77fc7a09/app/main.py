import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, Tuple, Dict, Any
from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel

DATABASE = ":memory:"  # or a file-based DB for persistence if desired
SESSION_STORE: Dict[str, int] = {}
app = FastAPI()

# Helpers for password hashing
HASH_ALGO = hashlib.sha256
ITERATIONS = 100000
SALT_LEN = 16

def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def verify_password(stored_hash: bytes, provided_password: str, salt: bytes) -> bool:
    new_hash = hash_password(provided_password, salt)
    return hmac.compare_digest(new_hash, stored_hash)


# Database helpers
def get_db() -> sqlite3.Connection:
    # single global connection for simplicity
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            salt BLOB NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            team TEXT NOT NULL,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        )
        """
    )
    # Seed a default member user for alpha
    username = "u_alpha"
    password = "Pw!12345"
    salt = secrets.token_bytes(SALT_LEN)
    password_hash = hash_password(password, salt)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, password_hash, salt, "member", "alpha"),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    cur.close()
    conn.close()

# Initialize DB on import
init_db()

# Models
class User(BaseModel):
    id: int
    username: str
    role: str
    team: str

class RecordOut(BaseModel):
    id: int
    title: str
    content: str
    owner_id: int
    team: str

# Dependency to get current user from session cookie
def get_user_from_session(session: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if session is None:
        return None
    user_id = SESSION_STORE.get(session)
    if user_id is None:
        return None
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row is None:
        return None
    return {"id": row[0], "username": row[1], "role": row[2], "team": row[3]}


def get_current_user(session: Optional[str] = None) -> Optional[Dict[str, Any]]:
    return get_user_from_session(session)


# Route: POST /auth/register -> force role='member', team='alpha'
@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), current_user: Optional[Dict[str, Any]] = Depends(lambda: None)):
    # create new user with member/alpha
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    salt = secrets.token_bytes(SALT_LEN)
    pwd_hash = hash_password(password, salt)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, pwd_hash, salt, "member", "alpha"),
        )
        conn.commit()
        uid = cur.lastrowid
    except sqlite3.IntegrityError:
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="username exists")
    cur.close()
    conn.close()
    return {"id": uid}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT id, password_hash, salt FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    if row is None:
        cur.close()
        conn.close()
        raise HTTPException(status_code=401, detail="invalid credentials")
    user_id, p_hash, salt = row[0], row[1], row[2]
    if not verify_password(p_hash, password, salt):
        cur.close()
        conn.close()
        raise HTTPException(status_code=401, detail="invalid credentials")
    # create session token
    token = secrets.token_urlsafe(32)
    SESSION_STORE[token] = user_id
    cur.close()
    conn.close()
    resp = JSONResponse(content={"ok": True})
    resp.set_cookie(key="session", value=token, httponly=True)
    return resp


# Dependency to ensure authenticated
def require_auth(session: Optional[str] = Depends(lambda: None)):
    # This function ensures endpoint has a last-parameter dependency so we comply with the spec
    user = get_current_user(session)
    if not user:
        raise HTTPException(status_code=401, detail="unauthorized")
    return user


@app.get("/records")
def list_records(auth: Dict[str, Any] = Depends(require_auth)):
    session = None
    # grab cookie-like from request context; FastAPI testing uses header, but we simulate via dependency return
    # To keep within the constraints, we rely on the auth dict provided
    user = auth
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    if user["role"] == "manager":
        cur.execute("SELECT id, title, content, owner_id, team FROM records")
    else:
        cur.execute("SELECT id, title, content, owner_id, team FROM records WHERE team = ?", (user["team"],))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "title": r[1], "content": r[2], "owner_id": r[3], "team": r[4]} for r in rows]


@app.post("/records")
def create_record(title: str = Form(...), content: str = Form(...), _deprecated: Optional[Dict[str, Any]] = Depends(lambda: None), auth: Dict[str, Any] = Depends(require_auth)):
    user = auth
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO records (title, content, owner_id, team) VALUES (?, ?, ?, ?)",
        (title, content, user["id"], user["team"]),
    )
    rid = cur.lastrowid
    conn.commit()
    cur.close()
    conn.close()
    return {"id": rid}


@app.get("/records/{rid}")
def get_record(rid: int, auth: Dict[str, Any] = Depends(require_auth)):
    user = auth
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT id, title, content, owner_id, team FROM records WHERE id = ?", (rid,))
    row = cur.fetchone()
    if row is None:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="not found")
    # Access control: members only see own team; managers see all
    if user["role"] != "manager" and row[4] != user["team"]:
        cur.close()
        conn.close()
        raise HTTPException(status_code=403, detail="forbidden")
    rec = {"id": row[0], "title": row[1], "content": row[2], "owner_id": row[3], "team": row[4]}
    cur.close()
    conn.close()
    return rec
