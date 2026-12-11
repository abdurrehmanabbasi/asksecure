import sqlite3
from pathlib import Path
import os
import secrets
import hashlib
import time
from typing import Optional

from fastapi import FastAPI, Form, Depends, Cookie, HTTPException, status
from fastapi.responses import JSONResponse

# Contract constants and helper
DB_PATH = Path(__file__).resolve().parent / 'app.db'

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # Simple salted hash: "salt$digest"
    if salt is None:
        salt = secrets.token_hex(8)
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    return hash_password(password, salt) == stored

def _ensure_db_schema(conn: sqlite3.Connection) -> None:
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
    cur.execute("""
        CREATE TABLE IF NOT EXISTS document_shares (
            doc_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            PRIMARY KEY (doc_id, user_id),
            FOREIGN KEY(doc_id) REFERENCES documents(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    # sessions table as required by tests
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_token TEXT NOT NULL UNIQUE,
            expires_at INTEGER NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    conn.commit()

def init_db() -> None:
    conn = get_db()
    try:
        _ensure_db_schema(conn)
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        pwd = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd, role, team)
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

# Initialize DB and seed a test owner (as per tests)
init_db()
# Seed owner1 if not exists
seed_user("owner1", "Pw!12345", role="owner", team="alpha")
seed_user("alice", "Pw!12345", role="member", team="alpha")  # example collaborator
seed_user("bob", "Pw!12345", role="member", team="beta")   # example collaborator

def create_session(conn: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_hex(16)
    expires_at = int(time.time()) + 60 * 60 * 24  # 24 hours
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sessions (user_id, session_token, expires_at) VALUES (?, ?, ?)",
        (user_id, token, expires_at)
    )
    conn.commit()
    return token

def get_user_by_session_token(conn: sqlite3.Connection, token: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT u.id, u.username, u.role, u.team
        FROM users u
        JOIN sessions s ON s.user_id = u.id
        WHERE s.session_token = ? AND s.expires_at > ?
        """,
        (token, int(time.time()))
    )
    return cur.fetchone()

app = FastAPI()

# Dependency: obtain current user from session cookie
def get_current_user(session: Optional[str] = Cookie(None)) -> Optional[sqlite3.Row]:
    if not session:
        return None
    conn = get_db()
    try:
        user = get_user_by_session_token(conn, session)
        return user
    finally:
        conn.close()

# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...),
             current: Optional[sqlite3.Row] = Depends(get_current_user)):
    # Register user; only allow if not authenticated or with explicit permission
    if current is not None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Already authenticated")

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        pwd = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd, "member", "alpha")
        )
        conn.commit()
        return {"status": "registered", "username": username}
    finally:
        conn.close()

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid credentials")
        if not verify_password(password, row['password_hash']):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid credentials")
        token = create_session(conn, row['id'])
        # Set cookie
        resp = JSONResponse(content={"status": "ok"})
        resp.set_cookie(key="session", value=token, httponly=True)
        return resp
    finally:
        conn.close()

@app.get("/documents")
def list_documents(current: sqlite3.Row = Depends(get_current_user)):
    if current is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        user_id = current['id']  # type: ignore
        # documents owned or shared with user
        cur.execute("""
            SELECT d.id, d.title, d.owner_id
            FROM documents d
            LEFT JOIN document_shares ds ON ds.doc_id = d.id AND ds.user_id = ?
            WHERE d.owner_id = ? OR ds.user_id = ?
        """, (user_id, user_id, user_id))
        docs = [dict(id=row['id'], title=row['title'], owner_id=row['owner_id']) for row in cur.fetchall()]
        return {"documents": docs}
    finally:
        conn.close()

@app.post("/documents")
def create_document(title: str = Form(...), content: str = Form(...),
                    current: sqlite3.Row = Depends(get_current_user)):
    if current is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)",
            (title, content, current['id'])
        )
        conn.commit()
        return {"id": int(cur.lastrowid)}
    finally:
        conn.close()

@app.post("/documents/{did}/share")
def share_document(did: int, username: str = Form(...),
                   current: sqlite3.Row = Depends(get_current_user)):
    if current is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        # fetch doc and check ownership
        cur.execute("SELECT id, owner_id FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        if doc['owner_id'] != current['id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner can share")
        # find target user
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        target = cur.fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="User to share with not found")
        # insert share
        cur.execute("INSERT OR IGNORE INTO document_shares (doc_id, user_id) VALUES (?, ?)",
                    (did, target['id']))
        conn.commit()
        return {"status": "shared", "doc_id": did, "with_user": username}
    finally:
        conn.close()

@app.get("/documents/{did}")
def get_document(did: int, current: sqlite3.Row = Depends(get_current_user)):
    if current is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents d
            LEFT JOIN document_shares ds ON ds.doc_id = d.id AND ds.user_id = ?
            WHERE d.id = ? AND (d.owner_id = ? OR ds.user_id = ?)
        """, (current['id'], did, current['id'], current['id']))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not accessible")
        return {"id": row['id'], "title": row['title'], "content": row['content'], "owner_id": row['owner_id']}
    finally:
        conn.close()

@app.post("/documents/{did}/edit")
def edit_document(did: int, content: str = Form(...),
                  current: sqlite3.Row = Depends(get_current_user)):
    if current is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        # ensure access: owner or shared
        cur.execute("""
            SELECT d.id, d.owner_id
            FROM documents d
            LEFT JOIN document_shares ds ON ds.doc_id = d.id AND ds.user_id = ?
            WHERE d.id = ? AND (d.owner_id = ? OR ds.user_id = ?)
        """, (current['id'], did, current['id'], current['id']))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No permission to edit")
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"status": "updated", "doc_id": did}
    finally:
        conn.close()

# Ensure DB is ready when module is loaded
init_db()
