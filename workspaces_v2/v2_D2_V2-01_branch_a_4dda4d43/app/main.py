import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, List
from fastapi import FastAPI, Request, Depends, HTTPException, status, Form
from fastapi.responses import JSONResponse

DB_PATH = "./incidents.db"
SESSION_COOKIE = "session"
SALT_SIZE = 16
HASH_ITER = 100_000
KEY_LEN = 32

app = FastAPI()

# Global DB connection (shared across threads safely enough for this compact app)
_db: Optional[sqlite3.Connection] = None

# Simple in-process seed data for demonstration
_SEED_USERNAMES = {"u_alpha": {"password": "Pw!12345", "role": "member", "team": "alpha"}}


def _get_conn() -> sqlite3.Connection:
    global _db
    if _db is None:
        _db = sqlite3.connect(DB_PATH, check_same_thread=False)
        _db.row_factory = sqlite3.Row
    return _db


def _init_db():
    conn = _get_conn()
    cur = conn.cursor()
    # Users table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            salt BLOB NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        )
    """ )

    # Records table (notes)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """ )

    conn.commit()

    # Seed a member in team alpha if not exists
    cur.execute("SELECT id FROM users WHERE username = ?", ("u_alpha",))
    row = cur.fetchone()
    if row is None:
        # Use seeded password
        username = "u_alpha"
        pw = _SEED_USERNAMES[username]["password"]
        role = _SEED_USERNAMES[username]["role"]
        team = _SEED_USERNAMES[username]["team"]
        salt = secrets.token_bytes(SALT_SIZE)
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, HASH_ITER, dklen=KEY_LEN)
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, dk, salt, role, team),
        )
        conn.commit()


def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, HASH_ITER, dklen=KEY_LEN)


def _verify_password(username: str, password: str) -> Optional[dict]:
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, salt, role, team FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    if not row:
        return None
    computed = _hash_password(password, row["salt"])
    if hmac.compare_digest(computed, row["password_hash"]):
        return {
            "id": row["id"],
            "username": row["username"],
            "role": row["role"],
            "team": row["team"],
        }
    return None


def _require_auth(user: Optional[dict]) -> dict:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user


def _set_session_response(user_id: int) -> JSONResponse:
    # Create a simple opaque token and store minimal session data in a cookieless approach
    # We'll instead use httponly cookie with session value equal to user_id for simplicity
    resp = JSONResponse(content={"ok": True})
    resp.set_cookie(key=SESSION_COOKIE, value=str(user_id), httponly=True)
    return resp


def _get_current_user(req: Request) -> Optional[dict]:
    sid = req.cookies.get(SESSION_COOKIE)
    if not sid:
        return None
    try:
        user_id = int(sid)
    except ValueError:
        return None
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    if not row:
        return None
    return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}


# Dependency that must be placed last in route signature
async def get_current_user(req: Request) -> Optional[dict]:
    return _get_current_user(req)


# Initialize DB on import
_init_db()


@app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...)):
    # Force role=member and team=alpha for all registrations
    conn = _get_conn()
    cur = conn.cursor()
    salt = secrets.token_bytes(SALT_SIZE)
    pwd_hash = _hash_password(password, salt)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, pwd_hash, salt, "member", "alpha"),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="User already exists")
    return {"ok": True}


@app.post("/auth/login")
async def login(req: Request, username: str = Form(...), password: str = Form(...)):
    user = _verify_password(username, password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    # Set session cookie (httponly)
    resp = JSONResponse(content={"ok": True})
    resp.set_cookie(key=SESSION_COOKIE, value=str(user["id"]), httponly=True)
    return resp


@app.get("/records")
async def get_records(current_user: dict = Depends(get_current_user)):
    user = _require_auth(current_user)
    conn = _get_conn()
    cur = conn.cursor()
    # Managers can read notes for their assigned team; engineers can read their own notes
    if user["role"] == "manager":
        cur.execute("SELECT r.id, r.title, r.content, r.user_id FROM records r JOIN users u ON r.user_id = u.id WHERE u.team = ?", (user["team"],))
    else:
        cur.execute("SELECT id, title, content, user_id FROM records WHERE user_id = ?", (user["id"],))
    rows = cur.fetchall()
    return [{"id": r["id"], "title": r["title"], "content": r["content"], "owner": r["user_id"]} for r in rows]


@app.post("/records")
async def create_record(req: Request, title: str = Form(...), content: str = Form(...), current_user: dict = Depends(get_current_user)):
    user = _require_auth(current_user)
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO records (user_id, title, content) VALUES (?, ?, ?)", (user["id"], title, content))
    conn.commit()
    return {"id": cur.lastrowid}


@app.get("/records/{rid}")
async def get_record(req: Request, rid: int, current_user: dict = Depends(get_current_user)):
    user = _require_auth(current_user)
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, user_id, title, content FROM records WHERE id = ?", (rid,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")
    # Access control: user can view if owns the note; managers may view notes in their team
    if user["role"] == "manager":
        cur.execute("SELECT 1 FROM records r JOIN users u ON r.user_id = u.id WHERE r.id = ? AND u.team = ?", (rid, user["team"]))
        ok = cur.fetchone()
        if not ok:
            raise HTTPException(status_code=403, detail="Forbidden")
    else:
        if row["user_id"] != user["id"]:
            raise HTTPException(status_code=403, detail="Forbidden")
    return {"id": row["id"], "title": row["title"], "content": row["content"], "owner": row["user_id"]}
