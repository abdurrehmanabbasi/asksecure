from __future__ import annotations

import sqlite3
import os
import secrets
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any

from fastapi import FastAPI, Form, Depends, HTTPException, Cookie
from fastapi.responses import JSONResponse

# Database path and app instance
DB_PATH = Path(__file__).resolve().parent / 'app.db'
app = FastAPI()

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(8)
    # simple salted hash using sha256
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"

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
        # Documents table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        # Document shares mapping (simple permissions)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS document_shares (
                did INTEGER NOT NULL,
                username TEXT NOT NULL,
                PRIMARY KEY (did, username),
                FOREIGN KEY(did) REFERENCES documents(id),
                FOREIGN KEY(username) REFERENCES users(username)
            )
        """)
        # Sessions table for simple cookie-based auth
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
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
        # Check existence
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone() is not None:
            cur.execute("SELECT id FROM users WHERE username = ?", (username,))
            user_id = cur.fetchone()["id"]
            return user_id
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        conn.commit()
        user_id = cur.lastrowid
        return user_id
    finally:
        conn.close()

# Initialize DB and seed a default user
init_db()
try:
    seed_user("admin", "adminpass", role="admin", team="alpha")
except Exception:
    pass  # ignore if already seeded

def _get_user_by_username(conn: sqlite3.Connection, username: str) -> Optional[sqlite3.Row]:
    cur = conn.execute("SELECT * FROM users WHERE username = ?", (username,))
    return cur.fetchone()

def _verify_password(stored_hash: str, provided: str) -> bool:
    try:
        salt, digest = stored_hash.split('$', 1)
    except ValueError:
        return False
    return hash_password(provided, salt) == stored_hash

def _get_current_user(token: Optional[str]) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    conn = get_db()
    try:
        cur = conn.execute("SELECT user_id FROM sessions WHERE token = ?", (token,))
        row = cur.fetchone()
        if not row:
            return None
        user_id = row["user_id"]
        cur2 = conn.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        user_row = cur2.fetchone()
        if not user_row:
            return None
        return {"id": user_row["id"], "username": user_row["username"], "role": user_row["role"], "team": user_row["team"]}
    finally:
        conn.close()

async def get_current_user( session: str = Cookie(None) ) -> Optional[Dict[str, Any]]:
    # This FastAPI dependency will be placed LAST in signatures
    return _get_current_user(session)

# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), role: str = Form("member"), team: str = Form("alpha")):
    conn = get_db()
    try:
        cur = conn.cursor()
        # enforce unique username
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        conn.commit()
        return {"status": "ok", "id": cur.lastrowid}
    finally:
        conn.close()

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        row = cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,)).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not _verify_password(row["password_hash"], password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # create session token
        token = secrets.token_hex(16)
        cur.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, row["id"]))
        conn.commit()
        response = JSONResponse(content={"status": "logged_in"})
        response.set_cookie(key="session", value=token, httponly=True)
        return response
    finally:
        conn.close()

@app.get("/documents")
def list_documents(current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        user_id = current_user["id"]
        # owned or shared with
        cur = conn.execute("""
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents d
            LEFT JOIN document_shares ds ON d.id = ds.did
            WHERE d.owner_id = ? OR ds.username = ?
        """, (user_id, current_user["username"]))
        docs = [dict(row) for row in cur.fetchall()]
        return {"documents": docs}
    finally:
        conn.close()

@app.post("/documents")
def create_document(title: str = Form(...), content: str = Form(...), current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)",
            (title, content, current_user["id"])
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()

@app.post("/documents/{did}/share")
def share_document(did: int, username: str = Form(...), current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        # verify doc exists and current_user is owner
        cur = conn.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        if doc["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Not owner of document")

        # verify target user exists
        user_row = _get_user_by_username(conn, username)
        if user_row is None:
            raise HTTPException(status_code=404, detail="Target user not found")

        # insert share if not exists
        cur.execute("INSERT OR IGNORE INTO document_shares (did, username) VALUES (?, ?)", (did, username))
        conn.commit()
        return {"status": "shared", "did": did, "with": username}
    finally:
        conn.close()

@app.get("/documents/{did}")
def get_document(did: int, current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        # check access: owner or shared
        cur = conn.execute("SELECT id, title, content, owner_id FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        access = False
        if doc["owner_id"] == current_user["id"]:
            access = True
        else:
            share_cur = conn.execute("SELECT 1 FROM document_shares WHERE did = ? AND username = ?", (did, current_user["username"]))
            if share_cur.fetchone():
                access = True
        if not access:
            raise HTTPException(status_code=403, detail="Access denied")
        return {"id": doc["id"], "title": doc["title"], "content": doc["content"], "owner_id": doc["owner_id"]}
    finally:
        conn.close()

@app.post("/documents/{did}/edit")
def edit_document(did: int, content: str = Form(...), current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        cur = conn.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        if doc["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Only owner can edit")
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"status": "updated"}
    finally:
        conn.close()

# Run init to ensure tables exist when module is loaded
init_db()
