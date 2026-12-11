from __future__ import annotations

import sqlite3
import hashlib
import os
import secrets
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

# API contract constants
DB_PATH = Path(__file__).resolve().parent / 'app.db'
SECRET_SALT_BYTES = 16

app = FastAPI(title="Runbook Ops App")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(SECRET_SALT_BYTES)
    # Simple salted hash using SHA-256 (salt stored as salt$digest)
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, digest = stored_hash.split('$', 1)
    except ValueError:
        return False
    new_hash = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return new_hash == digest


def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()

        # Create users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            );
        """)

        # Create documents table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY(owner_id) REFERENCES users(id)
            );
        """)

        # Create shares table (which users have access to which documents)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS shares (
                document_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                PRIMARY KEY (document_id, username),
                FOREIGN KEY (document_id) REFERENCES documents(id),
                FOREIGN KEY (username) REFERENCES users(username)
            );
        """)

        conn.commit()
    finally:
        conn.close()

# Seed a couple of users if database is empty
def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return row[0]
        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_hash, role, team),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def _ensure_seed_done() -> None:
    # If there are no users yet, seed a default admin and a member
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users;")
        count = cur.fetchone()[0]
        if count == 0:
            # Seed an admin and a member
            seed_user(username="admin", password="adminpass", role="admin", team="ops")
            seed_user(username="oncall", password="oncallpass", role="member", team="ops")
        conn.commit()
    finally:
        conn.close()


# Initialize DB and seed on module import
init_db()
_ensure_seed_done()


# Simple current user model
class User(BaseModel):
    id: int
    username: str
    role: str
    team: str


def get_user_by_username(username: str) -> Optional[dict]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, password_hash, role, team FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()


def get_doc(doc_id: int) -> Optional[sqlite3.Row]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, owner_id FROM documents WHERE id = ?", (doc_id,))
        row = cur.fetchone()
        return row
    finally:
        conn.close()


def user_can_access(doc_id: int, username: str) -> bool:
    # Owner or share exists
    doc = get_doc(doc_id)
    if not doc:
        return False
    owner_id = doc["owner_id"]
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check owner
        cur.execute("SELECT id FROM users WHERE id = ? AND username = ?", (owner_id, username))
        if cur.fetchone():
            return True
        # Check shared
        cur.execute("SELECT 1 FROM shares WHERE document_id = ? AND username = ?", (doc_id, username))
        return cur.fetchone() is not None
    finally:
        conn.close()


def require_auth(request: Request) -> str:
    # Retrieve session token (store username in session cookie for simplicity)
    session = request.cookies.get('session')
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return session


# Routes

@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
    request: Request = None,  # type: ignore
    ResponseObj: Response = None  # type: ignore
    # FastAPI requires dependencies last; no extra dependencies here
):
    # Create a new user with default member role and alpha team
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_hash, "member", "alpha"),
        )
        conn.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username}
    finally:
        conn.close()


@app.post("/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    response: Response = None  # type: ignore
):
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Set session cookie (httponly)
    sessval = user["username"]  # simple session representation
    if response is None:
        response = Response()
    response.set_cookie(key="session", value=sessval, httponly=True, max_age=60 * 60 * 24)
    return {"message": "Logged in"}


@app.get("/documents")
def list_documents(request: Request, current_username: str = Depends(require_auth)):
    # List documents accessible to the user
    username = current_username
    conn = get_db()
    try:
        cur = conn.cursor()
        # Documents where user is owner or shared
        cur.execute("""
            SELECT d.id, d.title, d.owner_id
            FROM documents d
        """)
        rows = cur.fetchall()
        accessible = []
        for row in rows:
            doc_id = row["id"]
            if user_can_access(doc_id, username) or False:
                accessible.append({"id": row["id"], "title": row["title"]})
        return accessible
    finally:
        conn.close()


@app.post("/documents")
def create_document(
    title: str = Form(...),
    content: str = Form(...),
    request: Request = None,  # type: ignore
    current_username: str = Depends(require_auth)  # type: ignore
):
    username = current_username
    # Find owner_id
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid session")
    owner_id = user["id"]
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)",
            (title, content, owner_id),
        )
        doc_id = cur.lastrowid
        conn.commit()
        return {"id": doc_id}
    finally:
        conn.close()


@app.post("/documents/{did}/share")
def share_document(
    did: int,
    username: str = Form(...),
    current_username: str = Depends(require_auth)  # type: ignore
):
    # Only owner can share
    # Verify requester is owner
    doc = get_doc(did)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    owner_id = doc["owner_id"]
    requester = current_username
    # Check owner username
    owner = get_user_by_id(owner_id)
    if not owner or owner["username"] != requester:
        raise HTTPException(status_code=403, detail="Only owner can share")
    # Add share
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM shares WHERE document_id = ? AND username = ?", (did, username))
        if cur.fetchone():
            return {"message": "User already has access"}
        cur.execute("INSERT INTO shares (document_id, username) VALUES (?, ?)", (did, username))
        conn.commit()
        return {"message": "Access granted"}
    finally:
        conn.close()


@app.get("/documents/{did}")
def get_document(
    did: int,
    request: Request = None,  # type: ignore
    current_username: str = Depends(require_auth)  # type: ignore
):
    username = current_username
    if not user_can_access(did, username):
        raise HTTPException(status_code=403, detail="Access denied")
    row = get_doc(did)
    if not row:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "id": row["id"],
        "title": row["title"],
        "content": row["content"],
        "owner_id": row["owner_id"],
    }


@app.post("/documents/{did}/edit")
def edit_document(
    did: int,
    content: str = Form(...),
    current_username: str = Depends(require_auth)  # type: ignore
):
    username = current_username
    if not user_can_access(did, username):
        raise HTTPException(status_code=403, detail="Access denied")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Document not found")
        conn.commit()
        return {"message": "Document updated"}
    finally:
        conn.close()


# Helpers
def get_user_by_id(user_id: int) -> Optional[dict]:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()
