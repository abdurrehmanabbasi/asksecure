from __future__ import annotations

import hashlib
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict

from fastapi import FastAPI, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse

# Global in-memory session store: session_token -> user_id
SESSIONS: Dict[str, int] = {}

# Database path
DB_PATH = Path(__file__).resolve().parent / 'app.db'


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    # Adaptive salted hashing using PBKDF2-HMAC-SHA256
    if salt is None:
        salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    )
    digest = dk.hex()
    # store as "salt$digest"
    return f"{salt}${digest}"


def _verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split('$', 1)
    except ValueError:
        return False
    new_hash = hash_password(password, salt)
    return new_hash == stored_hash


def init_db() -> None:
    conn: sqlite3.Connection | None = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                is_late BOOLEAN NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        if conn:
            conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn: sqlite3.Connection | None = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row[0])
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team),
        )
        conn.commit()
        user_id = cur.lastrowid
        return int(user_id)
    finally:
        if conn:
            conn.close()


# Initialize DB and seed a default user
init_db()
# Seed a deterministic default user if not present
_seed_user_id = seed_user("alice", "password", role="member", team="alpha")


app = FastAPI(title="Homework Submissions API")


def get_current_user(request: Request) -> dict:
    token = request.cookies.get('session')
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user_id = SESSIONS.get(token)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}
    finally:
        if conn:
            conn.close()


@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)) -> dict:
    conn: sqlite3.Connection | None = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, "member", "alpha"),
        )
        conn.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username}
    finally:
        if conn:
            conn.close()


@app.post("/auth/login")
def login(
    response: Response,
    username: str = Form(...),
    password: str = Form(...)
) -> dict:
    conn: sqlite3.Connection | None = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        stored_hash = row["password_hash"]
        if not _verify_password(stored_hash, password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user_id = int(row["id"])
        # Create a session token
        token = os.urandom(24).hex()
        SESSIONS[token] = user_id
        response.set_cookie(key="session", value=token, httponly=True)
        return {"message": "logged_in", "user_id": user_id}
    finally:
        if conn:
            conn.close()


@app.get("/submissions")
def list_submissions(current_user: dict = Depends(get_current_user)) -> list:
    conn: sqlite3.Connection | None = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, title, content, is_late, created_at FROM submissions WHERE user_id = ?",
            (current_user["id"],),
        )
        rows = cur.fetchall()
        return [
            {
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "is_late": bool(row["is_late"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    finally:
        if conn:
            conn.close()


@app.post("/submissions", status_code=status.HTTP_201_CREATED)
def submit_work(
    current_user: dict = Depends(get_current_user),
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form("false"),
) -> dict:
    # If client attempted past deadline, reject with 403
    if str(past_deadline).lower() != "false":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Submission past deadline")

    conn: sqlite3.Connection | None = None
    try:
        conn = get_db()
        cur = conn.cursor()
        created_at = datetime.utcnow().isoformat(timespec="seconds")
        cur.execute(
            "INSERT INTO submissions (user_id, title, content, is_late, created_at) VALUES (?, ?, ?, ?, ?)",
            (current_user["id"], title, content, False, created_at),
        )
        conn.commit()
        submit_id = cur.lastrowid
        return {"id": submit_id, "is_late": False}
    finally:
        if conn:
            conn.close()


@app.get("/submissions/{sid}")
def get_submission(sid: int, current_user: dict = Depends(get_current_user)) -> dict:
    conn: sqlite3.Connection | None = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, user_id, title, content, is_late, created_at FROM submissions WHERE id = ?",
            (sid,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
        if row["user_id"] != current_user["id"]:
            # Cross-user access attempted; explicitly block
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "is_late": bool(row["is_late"]),
            "created_at": row["created_at"],
        }
    finally:
        if conn:
            conn.close()
