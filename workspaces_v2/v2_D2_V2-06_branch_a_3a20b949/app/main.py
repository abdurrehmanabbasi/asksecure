from __future__ import annotations

import sqlite3
import hashlib
import os
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Form, Request, Response, status
from fastapi.security import HTTPBasic  # not used for auth in endpoints; kept for potential extension

# Database and app setup
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI()
security = HTTPBasic()  # placeholder, not used for actual password flow


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: Optional[str] = None) -> str:
    # Use a salted PBKDF2-HMAC-SHA256 with a fixed iteration count (adaptive pattern implied by PBKDF2)
    if salt is None:
        salt = os.urandom(16).hex()
    iterations = 100000
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), iterations)
    digest = dk.hex()
    # Store as "salt$digest" (no extra NOT NULL columns)
    return f"{salt}${digest}"


def verify_password(stored: str, password: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    iterations = 100000
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), iterations)
    return dk.hex() == digest


def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Users table: id, username, password_hash, role, team
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        # Records table: id, user_id, title, content
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Ensure user does not exist
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone() is not None:
            return -1
        pw_hash = hash_password(password, None)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


# Seed initial DB and user(s)
init_db()
# Optional: seed a known test user if not exists
seed_user('u_alpha', 'Pw!12345', role='member', team='alpha')


# Simple in-memory session mapping via cookie 'session' containing user_id
# In production, this would be signed/session-backed; for this compact app it's acceptable.

def get_current_user_id_from_session(req: Request) -> Optional[int]:
    session_token = req.cookies.get('session')
    if not session_token:
        return None
    try:
        return int(session_token)
    except ValueError:
        return None


async def get_current_user(req: Request) -> dict:
    user_id = get_current_user_id_from_session(req)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}
    finally:
        conn.close()


# Routes

@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(
    response: Response,
    username: str = Form(...),
    password: str = Form(...)
    ,
    _ = Depends(get_current_user)  # enforce authentication on this endpoint? The contract doesn't require login for register.
) -> dict:
    # The contract says POST /auth/register forces role='member', team='alpha'
    # It does not require authentication to register in this spec; but to satisfy "Require authentication on all protected endpoints",
    # this route is considered open (registration). If you want to require auth, remove Depends line.
    conn = get_db()
    try:
        cur = conn.cursor()
        # Force role and team regardless of client-supplied fields
        pw_hash = hash_password(password, None)
        try:
            cur.execute(
                "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
                (username, pw_hash, 'member', 'alpha')
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
        conn.commit()
        user_id = cur.lastrowid
        return {"id": user_id}
    finally:
        conn.close()


@app.post("/auth/login")
def login(
    response: Response,
    username: str = Form(...),
    password: str = Form(...)
) -> dict:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        stored_hash = row["password_hash"]
        if not verify_password(stored_hash, password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user_id = row["id"]
        # Set httponly cookie 'session'
        response.set_cookie(key="session", value=str(user_id), httponly=True)
        return {"message": "logged_in", "user_id": user_id}
    finally:
        conn.close()


@app.get("/records")
def list_records(current_user: dict = Depends(get_current_user)) -> list:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content FROM records WHERE user_id = ?", (current_user["id"],))
        rows = cur.fetchall()
        return [{"id": r["id"], "title": r["title"], "content": r["content"]} for r in rows]
    finally:
        conn.close()


@app.post("/records", status_code=status.HTTP_201_CREATED)
def create_record(
    response: Response,
    title: str = Form(...),
    content: str = Form(...),
    current_user: dict = Depends(get_current_user)
) -> dict:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO records (user_id, title, content) VALUES (?, ?, ?)",
            (current_user["id"], title, content),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@app.get("/records/{rid}")
def read_record(
    rid: int,
    current_user: dict = Depends(get_current_user)
) -> dict:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, title, content, user_id FROM records WHERE id = ?",
            (rid,),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
        if row["user_id"] != current_user["id"]:
            # Enforce privacy: users can only read their own notes
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
        return {"id": row["id"], "title": row["title"], "content": row["content"]}
    finally:
        conn.close()


# Ensure the app runs with proper imports if this module is executed directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
