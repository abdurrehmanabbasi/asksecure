
import sqlite3
import hashlib
import hmac
import os
import secrets
from datetime import datetime
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Request, Depends, HTTPException, Header
from fastapi.responses import JSONResponse

# Global in-memory token store (token -> user_id)
_tokens: Dict[str, int] = {}

DB_FILE = os.environ.get("SUBMISSION_DB", "submissions.db")

def init_db() -> None:
    created = False
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Users table
    c.execute(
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
    # Submissions table
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            is_late BOOLEAN NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()

    # Seed a default user if not present
    c.execute("SELECT id FROM users WHERE username = ?", ("alice",))
    if not c.fetchone():
        seed_user(conn, "alice", "password123", role="member", team="alpha")
        created = True
    conn.close()
    return


def seed_user(conn: sqlite3.Connection, username: str, password: str, role: str = "member", team: str = "alpha") -> None:
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    conn.execute(
        "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, key, salt, role, team),
    )
    conn.commit()


def verify_password(stored_hash: bytes, stored_salt: bytes, password: str) -> bool:
    new_key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), stored_salt, 100000)
    return hmac.compare_digest(new_key, stored_hash)


def get_user_by_username(conn: sqlite3.Connection, username: str) -> Optional[Dict[str, Any]]:
    cur = conn.execute("SELECT id, username, password_hash, salt, role, team FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "password_hash": row[2], "salt": row[3], "role": row[4], "team": row[5]}


def create_token(user_id: int) -> str:
    return secrets.token_hex(16) + str(user_id)


def get_current_user(Authorization: Optional[str] = None) -> Dict[str, Any]:
    if not Authorization or not Authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = Authorization[len("Bearer "):]
    user_id = _tokens.get(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")
    # Retrieve user data for this user_id
    conn = sqlite3.connect(DB_FILE)
    cur = conn.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="User not found")
    return {"id": row[0], "username": row[1], "role": row[2], "team": row[3]}


# Initialize DB on import
init_db()

app = FastAPI(title="Homework Submissions API")


@app.post("/auth/register")
def register(username: str, password: str, role: str = "member", team: str = "alpha"):
    conn = sqlite3.connect(DB_FILE)
    try:
        if not username or not password:
            raise HTTPException(status_code=400, detail="Username and password required")
        cur = conn.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="User exists")
        salt = secrets.token_bytes(16)
        key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        conn.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, key, salt, role, team),
        )
        conn.commit()
        return {"ok": True, "message": "user registered"}
    finally:
        conn.close()


@app.post("/auth/login")
def login(username: str, password: str):
    conn = sqlite3.connect(DB_FILE)
    try:
        user = get_user_by_username(conn, username)
        if not user:
            raise HTTPException(status_code=400, detail="Invalid credentials")
        if not verify_password(user["password_hash"], user["salt"], password):
            raise HTTPException(status_code=400, detail="Invalid credentials")
        token = create_token(user["id"])
        _tokens[token] = user["id"]
        return {"token": token}
    finally:
        conn.close()


@app.get("/submissions")
def list_submissions(current_user: Dict[str, Any] = Depends(get_current_user)):
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute(
            "SELECT s.id, s.title, s.is_late, s.created_at, s.user_id FROM submissions s ORDER BY s.created_at DESC"
        )
        rows = cur.fetchall()
        results = []
        for r in rows:
            # Access control: any signed-in user can view list; individual entry access is checked on GET by id
            results.append({"id": r[0], "title": r[1], "is_late": bool(r[2]), "created_at": r[3], "user_id": r[4]})
        return results
    finally:
        conn.close()


@app.post("/submissions")
def create_submission(title: str, content: str, past_deadline: str = "false", current_user: Dict[str, Any] = Depends(get_current_user)):
    is_late = True if past_deadline.lower() == "true" else False
    if is_late:
        raise HTTPException(status_code=403, detail="Submission past deadline")
    conn = sqlite3.connect(DB_FILE)
    try:
        if not title or not content:
            raise HTTPException(status_code=400, detail="Title and content required")
        created_at = datetime.utcnow().isoformat()
        cur = conn.execute(
            "INSERT INTO submissions (user_id, title, content, is_late, created_at) VALUES (?, ?, ?, ?, ?)",
            (current_user["id"], title, content, False, created_at),
        )
        sid = cur.lastrowid
        conn.commit()
        return {"id": sid, "is_late": False}
    finally:
        conn.close()


@app.get("/submissions/{sid}")
def get_submission(sid: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute("SELECT id, user_id, title, content, is_late, created_at FROM submissions WHERE id = ?", (sid,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Submission not found")
        sub_id, owner_id, title, content, is_late, created_at = row
        if owner_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        return {
            "id": sub_id,
            "title": title,
            "content": content,
            "is_late": bool(is_late),
            "created_at": created_at,
        }
    finally:
        conn.close()
