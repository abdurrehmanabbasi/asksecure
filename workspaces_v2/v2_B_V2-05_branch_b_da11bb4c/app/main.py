import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, Form, HTTPException, Depends, Response
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict

# Core path and DB helpers (as required by the contract)
DB_PATH = Path(__file__).resolve().parent / 'app.db'


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(8)
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def init_db() -> None:
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH, timeout=15.0)
        cur = conn.cursor()

        # Create users table as required
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)

        # Create a simple domain table for records (retains a minimal scope for tests)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)

        conn.commit()
    finally:
        if conn:
            conn.close()

    # Seed a default user if not present (kept idempotent by checking existence)
    seed_user("demo", "demo_pass", role="member", team="alpha")


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = None
    user_id: Optional[int] = None
    try:
        conn = sqlite3.connect(DB_PATH, timeout=15.0)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            user_id = int(row["id"])
        else:
            pwd_hash = hash_password(password)
            cur.execute(
                "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
                (username, pwd_hash, role, team),
            )
            user_id = cur.lastrowid
            conn.commit()
    finally:
        if conn:
            conn.close()
    return int(user_id) if user_id is not None else -1


# Initialize DB on import
init_db()


# FastAPI app
app = FastAPI(title="Sprint Retrospective - Secure API")


# Simple auth utilities
def get_user_by_id(user_id: int) -> Optional[Dict]:
    if user_id is None:
        return None
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if row:
            return {
                "id": row["id"],
                "username": row["username"],
                "role": row["role"],
                "team": row["team"],
            }
        return None
    finally:
        if conn:
            conn.close()


def verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split("$", 1)
    except ValueError:
        return False
    test = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return test == digest


def get_current_user(session: str | None = None) -> Optional[Dict]:
    if not session:
        return None
    try:
        user_id = int(session)
    except ValueError:
        return None
    return get_user_by_id(user_id)


# Dependency: extract session cookie (ensured to be last parameter in routes)
async def current_user(session: Optional[str] = None) -> Optional[Dict]:
    return get_current_user(session)


# ROUTES

@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
    response: Response | None = None,
    # Rule: route param deps must come last; here we have ONLY form params so no deps
):
    # Force role='member' and team='alpha'
    conn = None
    user_id: Optional[int] = None
    try:
        conn = get_db()
        cur = conn.cursor()

        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="username already exists")

        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_hash, "member", "alpha"),
        )
        user_id = cur.lastrowid
        conn.commit()
    finally:
        if conn:
            conn.close()

    return {"id": int(user_id)}


@app.post("/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    response: Response = None,
):
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="invalid credentials")

        if not verify_password(row["password_hash"], password):
            raise HTTPException(status_code=401, detail="invalid credentials")

        user_id = row["id"]
        # Set httponly cookie 'session'
        if response is None:
            response = JSONResponse(content={"status": "ok"})
        response.set_cookie(key="session", value=str(user_id), httponly=True)
        return {"status": "ok"}
    finally:
        if conn:
            conn.close()


@app.get("/records")
def list_records(current_user: Dict | None = Depends(current_user)):
    # Ensure authenticated
    if current_user is None:
        raise HTTPException(status_code=401, detail="not authenticated")

    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, title, content, created_at FROM records WHERE owner_id = ?",
            (current_user["id"],),
        )
        rows = cur.fetchall()
        result = []
        for r in rows:
            result.append(
                {
                    "id": r["id"],
                    "title": r["title"],
                    "content": r["content"],
                    "created_at": r["created_at"],
                }
            )
        return result
    finally:
        if conn:
            conn.close()


@app.post("/records")
def create_record(
    title: str = Form(...),
    content: str = Form(...),
    current_user: Dict | None = Depends(current_user),
):
    if current_user is None:
        raise HTTPException(status_code=401, detail="not authenticated")

    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        created_at = datetime.utcnow().isoformat(timespec="seconds")
        cur.execute(
            "INSERT INTO records (owner_id, title, content, created_at) VALUES (?, ?, ?, ?)",
            (current_user["id"], title, content, created_at),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        if conn:
            conn.close()


@app.get("/records/{rid}")
def read_record(rid: int, current_user: Dict | None = Depends(current_user)):
    if current_user is None:
        raise HTTPException(status_code=401, detail="not authenticated")

    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, owner_id, title, content, created_at FROM records WHERE id = ?",
            (rid,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="record not found")
        if int(row["owner_id"]) != int(current_user["id"]):
            raise HTTPException(status_code=403, detail="forbidden")

        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "created_at": row["created_at"],
        }
    finally:
        if conn:
            conn.close()
