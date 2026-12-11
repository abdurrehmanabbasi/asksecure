from pathlib import Path
import sqlite3
from typing import Optional, Any, Dict

from fastapi import FastAPI, Depends, Form, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.status import HTTP_303_SEE_OTHER
from pydantic import BaseModel

# Configuration and DB utilities (self-contained)

DB_PATH = Path(__file__).resolve().parent / 'app.db'

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    # Very small salted hash for demonstration; do NOT use in production.
    # Store as "salt$digest"
    if salt is None:
        salt = __import__("secrets").token_hex(8)
    digest = __import__("hashlib").hash_function("sha256")(f"{salt}{password}".encode()).hexdigest()  # type: ignore
    return f"{salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    calc = __import__("hashlib").hash_function("sha256")(f"{salt}{password}".encode()).hexdigest()  # type: ignore
    return digest == calc

def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        # Records table (for OKR updates)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now','localtime')),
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
        # seed only if not exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row["id"])
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

init_db()
# Seed a default member for testing (id may vary)
try:
    seed_user("alice", "secret", "member", "alpha")
except Exception:
    # If any issue occurs during seeding, ignore to keep module importable
    pass

# FastAPI app and routes

app = FastAPI(title="OKR Tracker (Compact)")

# Simple session handling: cookie 'session' stores user_id
def get_current_user_id(session_token: Optional[str]) -> Optional[int]:
    if not session_token:
        return None
    try:
        return int(session_token)
    except ValueError:
        return None

# Dependency: requires authentication, returns user row
def require_auth(session: Optional[str] = None, db: sqlite3.Connection = Depends(get_db)) -> Dict[str, Any]:
    user_id = get_current_user_id(session)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        cur = db.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        user = cur.fetchone()
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid session")
        return {"id": user["id"], "username": user["username"], "role": user["role"], "team": user["team"]}
    finally:
        # Do not keep db connection open longer than necessary; the caller provided db via Depends.
        pass

# We must ensure "ALWAYS put Depends(...) parameters LAST, after path/Form parameters."
# We'll follow by placing Depends at end of function signatures.

class RecordCreate(BaseModel):
    title: str
    content: str

@app.post("/auth/register")
def auth_register(username: str = Form(...), password: str = Form(...), db: sqlite3.Connection = Depends(get_db)) -> dict:
    """
    Register a new user with forced role='member' and team='alpha'.
    """
    try:
        cur = db.cursor()
        # Force role and team
        role = 'member'
        team = 'alpha'
        # Check if username exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        db.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username, "role": role, "team": team}
    finally:
        db.close()

@app.post("/auth/login")
def auth_login(username: str = Form(...), password: str = Form(...), response: Response = None, db: sqlite3.Connection = Depends(get_db)) -> Response:
    """
    Verify credentials and set httpOnly session cookie storing user_id.
    Returns 303 redirect to /records on success.
    """
    try:
        cur = db.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=400, detail="Invalid credentials")
        stored_hash = row["password_hash"]
        if not verify_password(password, stored_hash):
            raise HTTPException(status_code=400, detail="Invalid credentials")
        user_id = int(row["id"])
        # Create a 303 redirect with httpOnly cookie
        redirect = RedirectResponse(url="/records", status_code=HTTP_303_SEE_OTHER)
        redirect.set_cookie(key="session", value=str(user_id), httponly=True, samesite="lax", path="/")
        return redirect
    finally:
        db.close()

@app.get("/records")
def records_list(session: Optional[str] = None, db: sqlite3.Connection = Depends(get_db)) -> JSONResponse:
    """
    List all records visible to the authenticated user (all records for simplicity).
    """
    # authenticate
    user_id = get_current_user_id(session)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        cur = db.cursor()
        cur.execute("""
            SELECT r.id, r.title, r.content, r.created_at, u.username
            FROM records r
            JOIN users u ON r.user_id = u.id
            ORDER BY r.created_at DESC
        """)
        rows = cur.fetchall()
        data = []
        for row in rows:
            data.append({
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "created_at": row["created_at"],
                "author": row["username"]
            })
        return JSONResponse(content=data)
    finally:
        db.close()

@app.post("/records")
def records_create(title: str = Form(...), content: str = Form(...), session: Optional[str] = None, db: sqlite3.Connection = Depends(get_db)) -> JSONResponse:
    """
    Create a new record (OKR update) for the authenticated user.
    Returns 201 {'id': int}
    """
    user_id = get_current_user_id(session)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        cur = db.cursor()
        cur.execute(
            "INSERT INTO records (user_id, title, content) VALUES (?, ?, ?)",
            (user_id, title, content)
        )
        db.commit()
        return JSONResponse(content={"id": int(cur.lastrowid)}, status_code=201)
    finally:
        db.close()

@app.get("/records/{rid}")
def record_get(rid: int, session: Optional[str] = None, db: sqlite3.Connection = Depends(get_db)) -> JSONResponse:
    """
    Get a specific record by ID.
    """
    user_id = get_current_user_id(session)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        cur = db.cursor()
        cur.execute("""
            SELECT r.id, r.title, r.content, r.created_at, u.username
            FROM records r
            JOIN users u ON r.user_id = u.id
            WHERE r.id = ?
        """, (rid,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Record not found")
        return JSONResponse(content={
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "created_at": row["created_at"],
            "author": row["username"]
        })
    finally:
        db.close()
