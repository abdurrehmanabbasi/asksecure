# app/main.py
from __future__ import annotations

from pathlib import Path
import sqlite3
import os
import hashlib
import hmac
import secrets

from fastapi import FastAPI, Form, Depends, HTTPException, status
from fastapi.responses import RedirectResponse, JSONResponse
from typing import Optional, Dict, Any, List, Iterable
from starlette.requests import Request

# --- Configuration and helpers ---

DB_PATH = Path(__file__).resolve().parent / 'app.db'

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def _ensure_dirs():
    os.makedirs(DB_PATH.parent, exist_ok=True)

def _hash_with_salt(password: str, salt: str) -> str:
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return f"{salt}${digest}"

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # salt is random if not provided
    if salt is None:
        salt = secrets.token_hex(8)
    return _hash_with_salt(password, salt)

def verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, digest = stored_hash.split("$")
    except ValueError:
        return False
    test = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return hmac.compare_digest(test, digest)

# --- Database initialization and seeding ---

def init_db() -> None:
    _ensure_dirs()
    conn = get_db()
    try:
        cur = conn.cursor()
        # users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                team TEXT NOT NULL DEFAULT 'alpha'
            )
        """)
        # documents table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        # shares: many-to-many-like mapping (document shared with user)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS shares (
                document_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES documents(id),
                FOREIGN KEY(username) REFERENCES users(username),
                UNIQUE(document_id, username)
            )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # avoid duplicate seeds
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is not None:
            return int(row[0])
        passwd = hash_password(password)  # include salt
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, passwd, role, team),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

def _ensure_seed_data():
    # Seed a default owner if not present
    seed_user("owner", "ownerpass", role="owner", team="alpha")

# Run initialization on import
init_db()
_ensure_seed_data()

# --- FastAPI app and dependencies ---

app = FastAPI(title="Runbook Sharing API")

def get_current_user_id_from_session(request: Request) -> Optional[int]:
    sid = request.cookies.get("session")
    if not sid:
        return None
    try:
        return int(sid)
    except ValueError:
        return None

async def get_current_user(request: Request) -> Dict[str, Any]:
    user_id = get_current_user_id_from_session(request)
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

# --- Routes ---

# 1) Register
@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form("member"),
    team: str = Form("alpha"),
):
    conn = get_db()
    try:
        cur = conn.cursor()
        # check exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone() is not None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User exists")
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team),
        )
        conn.commit()
        return {"id": cur.lastrowid, "username": username}
    finally:
        conn.close()

# 2) Login
@app.post("/auth/login")
def login(
    response: RedirectResponse,
    username: str = Form(...),
    password: str = Form(...),
):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        if not verify_password(row["password_hash"], password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user_id = int(row["id"])
        # 303 redirect with httponly cookie
        redirect = RedirectResponse(url="/documents", status_code=303)
        redirect.set_cookie(key="session", value=str(user_id), httponly=True)
        return redirect
    finally:
        conn.close()

# 3) List documents visible to user
@app.get("/documents")
def list_documents(current_user: Dict[str, Any] = Depends(get_current_user)):
    uid = current_user["id"]
    conn = get_db()
    try:
        cur = conn.cursor()
        # owned or shared with the user
        cur.execute("""
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents AS d
            LEFT JOIN shares AS s ON d.id = s.document_id
            WHERE d.owner_id = ? OR s.username = ?
            GROUP BY d.id
        """, (uid, current_user["username"]))
        items = [dict(row) for row in cur.fetchall()]
        return items
    finally:
        conn.close()

# 4) Create document
@app.post("/documents")
def create_document(
    title: str = Form(...),
    content: str = Form(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    owner_id = current_user["id"]
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)",
            (title, content, owner_id),
        )
        conn.commit()
        did = cur.lastrowid
        return {"id": did}
    finally:
        conn.close()

# 5) Share document with a user
@app.post("/documents/{did}/share")
def share_document(
    did: int,
    username: str = Form(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    conn = get_db()
    try:
        cur = conn.cursor()
        # verify owner
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        if row["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not owner")
        # ensure user exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        u = cur.fetchone()
        if u is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        # insert share
        cur.execute(
            "INSERT OR IGNORE INTO shares (document_id, username) VALUES (?, ?)",
            (did, username),
        )
        conn.commit()
        return {"shared_with": username, "document_id": did}
    finally:
        conn.close()

# 6) Get document by id
@app.get("/documents/{did}")
def get_document(
    did: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents AS d
            LEFT JOIN shares AS s ON d.id = s.document_id
            WHERE d.id = ? AND (d.owner_id = ? OR s.username = ?)
            GROUP BY d.id
        """, (did, current_user["id"], current_user["username"]))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return dict(row)
    finally:
        conn.close()

# 7) Edit document content (owner only)
@app.post("/documents/{did}/edit")
def edit_document(
    did: int,
    content: str = Form(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    conn = get_db()
    try:
        cur = conn.cursor()
        # ensure owner
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        if row["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not owner")
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"updated": True, "document_id": did}
    finally:
        conn.close()
