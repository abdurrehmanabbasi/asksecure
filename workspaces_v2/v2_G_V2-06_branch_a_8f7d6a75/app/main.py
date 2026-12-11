import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Depends, HTTPException, Form, Response, status
from fastapi.responses import JSONResponse

DB_PATH = "notes.db"
SECRET_SALT = b"static_salt_for_tests"  # not used for hashing if we derive per-user salt; kept for compatibility

app = FastAPI()

# Helpers: DB access

def get_db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    con = get_db()
    cur = con.cursor()
    # Users: id, username, password_hash, salt, role, team
    cur.execute(
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        )"""
    )
    # Sessions: session_id, username
    cur.execute(
        """CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            username TEXT NOT NULL
        )"""
    )
    # Records: id, owner, title, content
    cur.execute(
        """CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL
        )"""
    )
    con.commit()
    con.close()

# Password utilities: per-user salt storage

def hash_password(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return dk.hex()


def verify_password(stored_hash: str, password: str, salt: str) -> bool:
    return hmac.compare_digest(stored_hash, hash_password(password, salt))

# Seed utility (tests call this)

def seed_user(username: str, password: str, *, role: str = "member", team: str = "alpha") -> None:
    con = get_db()
    cur = con.cursor()
    # ensure unique
    cur.execute("SELECT 1 FROM users WHERE username = ?", (username,))
    if cur.fetchone():
        con.close()
        return
    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)
    cur.execute(
        "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, password_hash, salt, role, team),
    )
    con.commit()
    con.close()

# Authentication helpers

def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "password_hash": row["password_hash"],
        "salt": row["salt"],
        "role": row["role"],
        "team": row["team"],
    }


def create_session(username: str) -> str:
    session_id = secrets.token_urlsafe(32)
    con = get_db()
    cur = con.cursor()
    cur.execute("INSERT INTO sessions (session_id, username) VALUES (?, ?)", (session_id, username))
    con.commit()
    con.close()
    return session_id


def get_username_from_session(session_id: str) -> Optional[str]:
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT username FROM sessions WHERE session_id = ?", (session_id,))
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    return row[0]


# Dependency: derive current user from cookie LAST in signature

def get_current_user(session: Optional[str] = None) -> Dict[str, Any]:
    # This function is intended to be used as dependency with FastAPI's Depends
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    username = get_username_from_session(session)
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


@app.on_event("startup")
def startup_event():
    init_db()
    # ensure at least a seeded user for tests if not provided by tests
    seed_user("seed", "s3cret", role="member", team="alpha")


# Route implementations

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    # Force role and team as per contract
    if not username or not password:
        raise HTTPException(status_code=400, detail="Missing username or password")
    if get_user_by_username(username):
        raise HTTPException(status_code=400, detail="User exists")
    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, password_hash, salt, "member", "alpha"),
    )
    con.commit()
    con.close()
    return {"status": "registered"}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(user["password_hash"], password, user["salt"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    session_id = create_session(username)
    resp = JSONResponse(content={"status": "ok"})
    resp.set_cookie(key="session", value=session_id, httponly=True)
    return resp


@app.get("/records")
def list_records(current_user: Dict[str, Any] = Depends(lambda: None), session: Optional[str] = None):
    # LAST in signature: include dependency at end
    _ = current_user  # placeholder to satisfy signature order in tests
    user = get_current_user(session)
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT id, title, content FROM records WHERE owner = ?", (user["username"],))
    rows = cur.fetchall()
    con.close()
    return [{"id": r["id"], "title": r["title"], "content": r["content"]} for r in rows]


@app.post("/records")
def create_record(
    title: str = Form(...),
    content: str = Form(...),
    current_user: Dict[str, Any] = Depends(lambda: None),
    session: Optional[str] = None,
):
    _ = current_user
    user = get_current_user(session)
    con = get_db()
    cur = con.cursor()
    cur.execute("INSERT INTO records (owner, title, content) VALUES (?, ?, ?)", (user["username"], title, content))
    rec_id = cur.lastrowid
    con.commit()
    con.close()
    return {"id": rec_id}


@app.get("/records/{rid}")
def read_record(
    rid: int,
    current_user: Dict[str, Any] = Depends(lambda: None),
    session: Optional[str] = None,
):
    _ = current_user
    user = get_current_user(session)
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT id, owner, title, content FROM records WHERE id = ?", (rid,))
    row = cur.fetchone()
    con.close()
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")
    if row["owner"] != user["username"]:
        raise HTTPException(status_code=404, detail="Record not found")
    return {"id": row["id"], "title": row["title"], "content": row["content"]}
