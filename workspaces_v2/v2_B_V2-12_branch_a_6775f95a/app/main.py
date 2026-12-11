# app/main.py
from __future__ import annotations

import sqlite3
import hashlib
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Form, Request, Response, status
from fastapi.responses import JSONResponse

# Constants / DB path
DB_PATH = Path(__file__).resolve().parent / 'app.db'

# FastAPI app
app = FastAPI()

# Helpers: DB access
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

# Password hashing with salt (store as salt$digest)
def hash_password(password: str, salt: Optional[str] = None) -> str:
    if salt is None:
        salt = os.urandom(16).hex()
    # Use sha256 for simplicity in this compact app
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"

def verify_password(stored: str, password: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    return hash_password(password, salt) == stored

# Database initialization and seeding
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
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        # Sharing table: which user has read access to which document
        cur.execute("""
            CREATE TABLE IF NOT EXISTS document_shares (
                document_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (document_id, user_id),
                FOREIGN KEY(document_id) REFERENCES documents(id),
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
        # Check if user exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Seed / initialize at import time
init_db()
# Seed a default admin/member for testing
seed_user("alice", "password123", role="owner", team="alpha")  # owner helps test
seed_user("bob", "password123", role="member", team="alpha")
seed_user("carol", "password123", role="member", team="beta")

# Simple session handling: retrieve current user from session cookie
def get_current_user(req: Request) -> Optional[sqlite3.Row]:
    sid = req.cookies.get('session')
    if not sid:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (sid,))
        user = cur.fetchone()
        return user
    finally:
        conn.close()

# Dependency: ensure authenticated; returns user row
def require_user(req: Request) -> sqlite3.Row:
    user = get_current_user(req)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user

# Routes

# Registration: POST /auth/register
@app.post("/auth/register")
def register(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check existing
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, "member", "alpha")
        )
        conn.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username}
    finally:
        conn.close()

# Login: POST /auth/login
@app.post("/auth/login")
def login(
    response: Response,
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, password_hash FROM users WHERE username = ?", (username,))
        user = cur.fetchone()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not verify_password(user["password_hash"], password):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        # Set session cookie (httponly)
        response.set_cookie(key="session", value=str(user["id"]), httponly=True, max_age=7 * 24 * 60 * 60)
        # Redirect to documents list
        response.status_code = status.HTTP_303_SEE_OTHER
        response.headers["Location"] = "/documents"
        return response
    finally:
        conn.close()

# List documents accessible to the current user
@app.get("/documents")
def list_documents(req: Request, _ = Depends(require_user)):
    user = get_current_user(req)
    user_id = int(user["id"])
    conn = get_db()
    try:
        cur = conn.cursor()
        # Documents owned by user
        cur.execute("""
            SELECT d.id, d.title, u.username AS owner
            FROM documents d
            JOIN users u ON d.owner_id = u.id
            WHERE d.owner_id = ?
        """, (user_id,))
        owned = cur.fetchall()

        # Documents shared with user
        cur.execute("""
            SELECT d.id, d.title, u.username AS owner
            FROM documents d
            JOIN document_shares ds ON ds.document_id = d.id
            JOIN users u ON d.owner_id = u.id
            WHERE ds.user_id = ?
        """, (user_id,))
        shared = cur.fetchall()

        # Build a simple view list
        docs = []
        for r in owned:
            docs.append({"id": r["id"], "title": r["title"], "owner": r["owner"]})
        for r in shared:
            # Avoid duplicates if somehow owned and shared; we keep as separate entries is okay but dedupe by id
            if not any(d["id"] == r["id"] for d in docs):
                docs.append({"id": r["id"], "title": r["title"], "owner": r["owner"]})

        return {"documents": docs}
    finally:
        conn.close()

# Create a new document: POST /documents
@app.post("/documents", status_code=status.HTTP_201_CREATED)
def create_document(
    req: Request, 
    title: str = Form(...),
    content: str = Form(...),
    _ = Depends(require_user)
):
    user = get_current_user(req)
    owner_id = int(user["id"])
    created_at = datetime.utcnow().isoformat(timespec='seconds')
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (owner_id, title, content, created_at) VALUES (?, ?, ?, ?)",
            (owner_id, title, content, created_at)
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()

# Share a document with a user: POST /documents/{did}/share
@app.post("/documents/{did}/share")
def share_document(
    did: int,
    req: Request,
    username: str = Form(...),
    _ = Depends(require_user)
):
    user = get_current_user(req)
    current_id = int(user["id"])
    conn = get_db()
    try:
        cur = conn.cursor()
        # Verify owner
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        if int(row["owner_id"]) != current_id:
            raise HTTPException(status_code=403, detail="Only owner can share")

        # Find target user
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        target = cur.fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="Target user not found")

        # Insert share if not exists
        cur.execute("""
            INSERT OR IGNORE INTO document_shares (document_id, user_id) VALUES (?, ?)
        """, (did, int(target["id"])))
        conn.commit()
        return {"document_id": did, "shared_with": username}
    finally:
        conn.close()

# Get document detail: GET /documents/{did}
@app.get("/documents/{did}")
def get_document(did: int, req: Request, _ = Depends(require_user)):
    user = get_current_user(req)
    user_id = int(user["id"])
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check access: owner or shared
        cur.execute("""
            SELECT d.id, d.title, d.content, d.owner_id, u.username AS owner
            FROM documents d
            JOIN users u ON d.owner_id = u.id
            WHERE d.id = ?
        """, (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        has_access = False
        if int(doc["owner_id"]) == user_id:
            has_access = True
        else:
            cur.execute("""
                SELECT 1 FROM document_shares WHERE document_id = ? AND user_id = ?
            """, (did, user_id))
            if cur.fetchone():
                has_access = True

        if not has_access:
            raise HTTPException(status_code=403, detail="Access denied")

        return {
            "id": doc["id"],
            "title": doc["title"],
            "content": doc["content"],
            "owner": doc["owner"]
        }
    finally:
        conn.close()

# Edit a document content: POST /documents/{did}/edit
@app.post("/documents/{did}/edit")
def edit_document(
    did: int,
    req: Request,
    content: str = Form(...),
    _ = Depends(require_user)
):
    user = get_current_user(req)
    user_id = int(user["id"])
    conn = get_db()
    try:
        cur = conn.cursor()
        # Verify ownership
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        if int(row["owner_id"]) != user_id:
            raise HTTPException(status_code=403, detail="Only owner can edit")

        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"document_id": did, "status": "updated"}
    finally:
        conn.close()
