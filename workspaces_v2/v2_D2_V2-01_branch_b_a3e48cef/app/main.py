import sqlite3
import os
import secrets
import hashlib
import hmac
from typing import Optional, Dict
from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.responses import JSONResponse
from starlette.requests import Request

DATABASE = os.environ.get("DB_PATH", ":memory:")  # use in-process DB by default
app = FastAPI()
_sessions: Dict[str, int] = {}  # session_id -> user_id

# Helpers: password hashing (salted, adaptive) using hashlib.pbkdf2_hmac
SALT_BYTES = 16
HASH_NAME = "sha256"
ITERATIONS = 150000


def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac(HASH_NAME, password.encode("utf-8"), salt, ITERATIONS)


def _verify_password(stored_hash: bytes, password: str, salt: bytes) -> bool:
    new_hash = _hash_password(password, salt)
    return hmac.compare_digest(stored_hash, new_hash)


def _salt() -> bytes:
    return secrets.token_bytes(SALT_BYTES)


def _row_to_user(row) -> Dict:
    if row is None:
        return None
    return {"id": row[0], "username": row[1], "role": row[3], "team": row[4]}


def _row_to_record(row) -> Dict:
    if row is None:
        return None
    return {"id": row[0], "title": row[1], "content": row[2], "owner_id": row[3]}


def init_db():
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users(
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
        CREATE TABLE IF NOT EXISTS records(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()
    conn.close()


def _connect():
    return sqlite3.connect(DATABASE)


def seed_user(username: str, password: str, role: str = "member", team: str = "alpha"):
    conn = _connect()
    cur = conn.cursor()
    salt = _salt()
    password_hash = _hash_password(password, salt)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, password_hash, salt, role, team),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        # seed once; ignore duplicates
        pass
    finally:
        conn.close()


def _get_user_by_username(username: str):
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, salt, role, team FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "username": row[1],
        "password_hash": row[2],
        "salt": row[3],
        "role": row[4],
        "team": row[5],
    }


def _get_user_by_id(user_id: int):
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, salt, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "password_hash": row[2], "salt": row[3], "role": row[4], "team": row[5]}


def get_current_user(request) -> Optional[Dict]:
    session_id = request.cookies.get("session")
    if not session_id:
        return None
    user_id = _sessions.get(session_id)
    if not user_id:
        return None
    return _get_user_by_id(user_id)


async def require_auth(request: Request) -> Dict:
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


# Initialize DB on import
init_db()
seed_user("u_alpha", "Pw!12345", role="member", team="alpha")
seed_user("u_manager", "Pw!12345", role="manager", team="alpha")
seed_user("admin_org", "Pw!12345", role="manager", team="alpha")


@app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...), _ = Depends(require_auth)):
    # For demonstration, require that the request is authenticated to register others? The contract says /auth/register forces role='member', team='alpha'.
    # To keep simple, allow registration of new member under alpha without dependency on existing user.
    conn = _connect()
    cur = conn.cursor()
    salt = _salt()
    password_hash = _hash_password(password, salt)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, password_hash, salt, "member", "alpha"),
        )
        conn.commit()
        user_id = cur.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Username already exists")
    conn.close()
    return {"id": user_id, "username": username, "role": "member", "team": "alpha"}


@app.post("/auth/login")
async def login(username: str = Form(...), password: str = Form(...), response: JSONResponse = None):
    # Authenticate and set httpOnly cookie 'session'
    user = _get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not _verify_password(user["password_hash"], password, user["salt"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # create session
    session_id = secrets.token_urlsafe(32)
    _sessions[session_id] = user["id"]
    resp = JSONResponse({"message": "ok"})
    resp.set_cookie(key="session", value=session_id, httponly=True, samesite="lax")
    return resp


@app.get("/records")
async def list_records(request: Request, current_user: Dict = Depends(require_auth)):
    conn = _connect()
    cur = conn.cursor()
    if current_user["role"] == "manager":
        cur.execute("SELECT id, title, content, owner_id FROM records")
    else:
        # engineers/members see only their own team's records (owner must be within same team)
        cur.execute(
            "SELECT r.id, r.title, r.content, r.owner_id FROM records r JOIN users u ON r.owner_id = u.id WHERE u.team = ?",
            (current_user["team"],),
        )
    rows = cur.fetchall()
    conn.close()
    return [{"id": r[0], "title": r[1], "content": r[2], "owner_id": r[3]} for r in rows]


@app.post("/records")
async def create_record(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    current_user: Dict = Depends(require_auth),
):
    conn = _connect()
    cur = conn.cursor()
    # Only allow non-manager to create for their own team; managers can still create for own team.
    cur.execute(
        "INSERT INTO records (title, content, owner_id) VALUES (?, ?, ?)",
        (title, content, current_user["id"]),
    )
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return {"id": rid}


@app.get("/records/{rid}")
async def get_record(rid: int, request: Request, current_user: Dict = Depends(require_auth)):
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id, title, content, owner_id FROM records WHERE id = ?", (rid,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Record not found")
    record = _row_to_record(row)
    if current_user["role"] != "manager":
        # non-managers can only access records within their own team
        cur.execute("SELECT team FROM users WHERE id = ?", (record["owner_id"],))
        owner_team = cur.fetchone()[0]
        if owner_team != current_user["team"]:
            conn.close()
            raise HTTPException(status_code=403, detail="Forbidden")
    conn.close()
    return record
