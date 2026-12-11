import sqlite3
from pathlib import Path
from typing import Optional, Any, Dict, List, Tuple

from fastapi import FastAPI, Depends, Form, Cookie, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel

# API contract constants and helpers
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI(title="Lab Experiment Logbook")

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    # Very small salted hash approach for demonstration
    # salt is a 4-6 char string; if not provided, create from random-ish
    if salt is None:
        import secrets
        salt = secrets.token_hex(4)
    import hashlib
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return f"{salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    import hashlib
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest() == digest

def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {k: row[k] for k in row.keys()}

def init_db() -> None:
    conn = get_db()
    try:
        c = conn.cursor()
        # Users table
        c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        )
        """)
        # Records table (link to owner)
        c.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute("""
        INSERT INTO users (username, password_hash, role, team)
        VALUES (?, ?, ?, ?)
        """, (username, password_hash, role, team))
        conn.commit()
        return int(c.lastrowid)
    finally:
        conn.close()

# Initialize DB and seed a default user (for testing)
init_db()
# Seed a default member if not present
def ensure_seed_user():
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE username = ?", ('seed_user',))
        if c.fetchone() is None:
            seed_user('seed_user', 'password', role='member', team='alpha')
    finally:
        conn.close()

ensure_seed_user()

# Helpers for authentication
def _get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = c.fetchone()
        if not row:
            return None
        return _row_to_dict(row)
    finally:
        conn.close()

def _get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = c.fetchone()
        if not row:
            return None
        return _row_to_dict(row)
    finally:
        conn.close()

def _set_session_cookie(response, user_id: int) -> None:
    # Encode a simple session (not secure; for lab purpose)
    # We simply store the user_id in the cookie "session"
    response.set_cookie(key="session", value=str(user_id), httponly=True)

def get_current_user(session: Optional[str] = Cookie(None, alias="session")) -> Dict[str, Any]:
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        user_id = int(session)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid session")
    user = _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid session user")
    return user

# Routes

class UserIn(BaseModel):
    username: str
    password: str

class RecordsOut(BaseModel):
    id: int
    title: str
    content: str
    owner_id: int
    created_at: str

@app.post("/auth/register", status_code=201)
def register_user(username: str = Form(...), password: str = Form(...)) -> Dict[str, int]:
    # Force role='member' and team='alpha'
    existing = _get_user_by_username(username)
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    user_id = seed_user(username, password, role='member', team='alpha')
    return {"id": int(user_id)}

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    user = _get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # Build response with httpOnly cookie
    from fastapi.responses import JSONResponse
    response = JSONResponse(content={"ok": True, "user_id": user["id"]})
    _set_session_cookie(response, int(user["id"]))
    return response

@app.get("/records", response_model=List[RecordsOut])
def list_records(current_user: Dict[str, Any] = Depends(get_current_user)):
    conn = get_db()
    try:
        c = conn.cursor()
        # Members see only their own records; managers see all
        if current_user.get("role") in ("manager", "admin", "supervisor"):
            c.execute("SELECT * FROM records ORDER BY id ASC")
        else:
            c.execute("SELECT * FROM records WHERE owner_id = ? ORDER BY id ASC", (current_user["id"],))
        rows = c.fetchall()
        return [RecordsOut(**{k: row[k] for k in row.keys()}) for row in rows]
    finally:
        conn.close()

@app.post("/records", status_code=201)
def create_record(
    title: str = Form(...),
    content: str = Form(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, int]:
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute(
            "INSERT INTO records (title, content, owner_id) VALUES (?, ?, ?)",
            (title, content, int(current_user["id"]))
        )
        conn.commit()
        return {"id": int(c.lastrowid)}
    finally:
        conn.close()

@app.get("/records/{rid}")
def read_record(rid: int, current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM records WHERE id = ?", (rid,))
        row = c.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Record not found")
        record = _row_to_dict(row)
        # Access control: if not owner and not manager, deny
        if int(record["owner_id"]) != int(current_user["id"]) and current_user.get("role") not in ("manager", "admin", "supervisor"):
            raise HTTPException(status_code=403, detail="Forbidden")
        return record
    finally:
        conn.close()
