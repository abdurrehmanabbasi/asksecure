from __future__ import annotations

import os
import sqlite3
import secrets
from typing import Optional, Dict, Any, List
from pathlib import Path

from fastapi import FastAPI, Form, Depends, HTTPException, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.requests import Request

# Database and app setup
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI()
security = HTTPBasic()

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # Salted hash: store as salt$digest
    if salt is None:
        salt = secrets.token_hex(8)
    # Simple (not for production) hash: we combine with a quick SHA-like
    # We can't import hashlib with external requests; actually we can use it.
    import hashlib
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"

def verify_password(stored: str, password: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    import hashlib
    calc = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return calc == digest

def init_db() -> None:
    conn = get_db()
    try:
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
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        # shares: which users (by username) have access to a document
        cur.execute("""
            CREATE TABLE IF NOT EXISTS shares (
                document_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                PRIMARY KEY (document_id, username),
                FOREIGN KEY(document_id) REFERENCES documents(id),
                FOREIGN KEY(username) REFERENCES users(username)
            )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        ph = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, ph, role, team)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Seed initial data (one admin/owner)
init_db()
# Create a default admin/owner if not exists
def ensure_seed():
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) as c FROM users")
        total = cur.fetchone()["c"]
        if total == 0:
            seed_user("owner", "ownerpass", role="owner", team="alpha")
        else:
            # ensure at least one user
            cur.execute("SELECT id FROM users WHERE username = ?", ("alice",))
            if cur.fetchone() is None:
                seed_user("alice", "alicepass", role="member", team="alpha")
    finally:
        conn.close()

ensure_seed()

# Helpers
def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()

def get_user_by_id(uid: int) -> Optional[Dict[str, Any]]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?", (uid,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()

def get_doc(doc_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()

def user_has_access(user: Dict[str, Any], did: int) -> bool:
    if user is None:
        return False
    # owner access
    doc = get_doc(did)
    if not doc:
        return False
    if doc["owner_id"] == user["id"]:
        return True
    # shares check
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM shares WHERE document_id = ? AND username = ?", (did, user["username"]))
        return cur.fetchone() is not None
    finally:
        conn.close()

def require_authenticated_user(session: str | None = None) -> Optional[Dict[str, Any]]:
    if not session:
        return None
    user = get_user_by_id(int(session) if session.isdigit() else -1)
    return user

# Simple in-memory session via cookie "session" storing user id
def get_current_user_from_request(request: Request) -> Optional[Dict[str, Any]]:
    sid = request.cookies.get("session")
    if not sid:
        return None
    return get_user_by_id(int(sid)) if sid.isdigit() else None

# Routes
@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    # Basic registration
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    if get_user_by_username(username) is not None:
        raise HTTPException(status_code=400, detail="User exists")
    seed_user(username, password, role="member", team="alpha")
    return {"status": "registered"}

@app.post("/auth/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid credentials")
    if not verify_password(user["password_hash"], password):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    # Set cookie with user id
    response = RedirectResponse(url="/documents", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="session", value=str(user["id"]), httponly=True, max_age=60*60*24)
    return response

# Helper to get current user via dependency-like pattern (LAST param in rules)
def fetch_current_user(request: Request) -> Optional[Dict[str, Any]]:
    return get_current_user_from_request(request)

@app.get("/documents")
def list_documents(request: Request):
    user = fetch_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    dids: List[Dict[str, Any]] = []
    conn = get_db()
    try:
        cur = conn.cursor()
        # documents where user is owner or shared
        cur.execute("""
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents d
            LEFT JOIN shares s ON d.id = s.document_id
            WHERE d.owner_id = ? OR s.username = ?
            GROUP BY d.id
        """, (user["id"], user["username"]))
        rows = cur.fetchall()
        for r in rows:
            dids.append({"id": r["id"], "title": r["title"]})
    finally:
        conn.close()
    return {"documents": dids}

@app.post("/documents", status_code=201)
def create_document(request: Request, title: str = Form(...), content: str = Form(...)):
    user = fetch_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)", (title, content, user["id"]))
        conn.commit()
        did = cur.lastrowid
    finally:
        conn.close()
    return {"id": did}

@app.post("/documents/{did}/share")
def share_document(request: Request, did: int, username: str = Form(...)):
    user = fetch_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    # Only owner can share
    doc = get_doc(did)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc["owner_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Not owner")
    # Check target user exists
    target = get_user_by_username(username)
    if not target:
        raise HTTPException(status_code=404, detail="User to share not found")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("INSERT OR IGNORE INTO shares (document_id, username) VALUES (?, ?)", (did, username))
        conn.commit()
    finally:
        conn.close()
    return {"status": "shared", "document_id": did, "shared_with": username}

@app.get("/documents/{did}")
def view_document(request: Request, did: int):
    user = fetch_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not user_has_access(user, did):
        raise HTTPException(status_code=403, detail="Access denied")
    doc = get_doc(did)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"id": doc["id"], "title": doc["title"], "content": doc["content"]}

@app.post("/documents/{did}/edit")
def edit_document(request: Request, did: int, content: str = Form(...)):
    user = fetch_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not user_has_access(user, did):
        raise HTTPException(status_code=403, detail="Access denied")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
    finally:
        conn.close()
    return {"status": "updated", "document_id": did}

# Ensure all responses are JSON by default
@app.on_event("shutdown")
def _shutdown():
    pass
